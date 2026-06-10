# StatusList2021 — Bitmap de revocación

> El estándar W3C StatusList2021 permite revocar credenciales verificables de forma eficiente usando un bitmap (mapa de bits). En lugar de almacenar una lista de IDs revocados, cada certificado reference un slot en una lista binaria comprimida.

---

## Índice

- [¿Qué es StatusList2021?](#qué-es-statuslist2021)
- [Relación con Blockcerts](#relación-con-blockcerts)
- [Arquitectura en UNQ-Cert](#arquitectura-en-unq-cert)
- [Flujo completo](#flujo-completo)
  - [1. Asignación de slot en emisión](#1-asignación-de-slot-en-emisión)
  - [2. Revocación](#2-revocación)
  - [3. Publicación de la StatusList2021Credential](#3-publicación-de-la-statuslist2021credential)
  - [4. Verificación](#4-verificación)
- [Estructura de la StatusList2021Credential](#estructura-de-la-statuslist2021credential)
  - [Credential sin proof](#credential-sin-proof)
  - [Credential firmada](#credential-firmada)
- [Formato del bitmap](#formato-del-bitmap)
  - [Asignación de bits](#asignación-de-bits)
  - [Compresión y encoding](#compresión-y-encoding)
- [Firma ECDSA (ethereum-personal-sign-2023)](#firma-ecdsa-ethereum-personal-sign-2023)

---

## ¿Qué es StatusList2021?

**StatusList2021** es un mecanismo definido por el [W3C Verifiable Credentials Working Group](https://www.w3.org/TR/vc-status-list/) para gestionar el estado (revocado / no revocado) de credenciales verificables de manera **eficiente, privada y descentralizada**.

En lugar de:

- Consultar una API por cada certificado (costoso, centralizado, trazable)
- Publicar una lista de IDs revocados (poco privado, revela identidades)
- Almacenar estado en blockchain por cada certificado (extremadamente costoso)

StatusList2021 usa un **bitmap** donde cada certificado tiene un slot (un bit). Si el bit está en `1`, el certificado está revocado. Si está en `0`, está vigente.

**Ventajas**:

| Aspecto | Beneficio |
|---|---|
| Eficiencia | Una sola credencial puede representar el estado de miles o millones de certificados |
| Privacidad | No se revela qué certificados están revocados — solo se puede consultar un slot si se conoce su índice |
| Descentralización | La StatusList2021Credential puede servirse desde cualquier URL y está firmada criptográficamente |
| Bajo costo | No requiere transacciones blockchain por cada revocación |

---

## Relación con Blockcerts

En Blockcerts v3, cada certificado emitido incluye un campo `credentialStatus` que referencia su slot en una StatusList2021:

```
Certificado Blockcerts v3
│
├─ credentialStatus
│   ├─ type: "StatusList2021Entry"
│   ├─ statusPurpose: "revocation"
│   ├─ statusListIndex: "42"          ← slot del certificado
│   └─ statusListCredential: "did:...?query=statuslist/1"  ← URL de la lista
│
├─ proof  ← prueba Merkle + anclaje blockchain (inmutable)
└─ ...
```

La **inmutabilidad** viene del proof blockchain. La **revocación** se gestiona off-chain mediante StatusList2021. Esto es intencional: lo que se ancla en blockchain es la existencia del certificado, no su estado vigente. Una institución puede revocar un certificado sin pagar gas fees simplemente marcando un bit.

---

## Arquitectura en UNQ-Cert

```
┌──────────────────────────────────────────────────────────┐
│                     unq-cert-issuer                      │
│                                                          │
│  Emisión:                                                 │
│    Al firmar un certificado, el issuer:                   │
│    1. Asigna statusListIndex vía SELECT FOR UPDATE       │
│       (reserva el slot atómicamente en MySQL)            │
│    2. Incluye credentialStatus en el certificado         │
│                                                          │
│  Revocación:                                             │
│    POST /v1/certificates/{id}/revoke                     │
│    1. Busca certificado en MySQL                         │
│    2. Marca el bit en la tabla status_lists              │
│    3. Retorna 204                                        │
│                                                          │
│  Publicación:                                            │
│    GET /status/revocation/{list_number}                  │
│    1. Lee todos los bits desde MySQL                     │
│    2. Construye StatusList2021Credential sin proof        │
│    3. Firma con ethereum-personal-sign-2023              │
│    4. Retorna credential firmada                         │
└──────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────┐
│                     unq-cert-verifier                    │
│                                                          │
│  s12 - Check revocation:                                 │
│    1. Obtiene statusListCredential URL del certificado    │
│    2. Fetch de la StatusList2021Credential               │
│    3. Valida firma DI (ethereum-personal-sign-2023)      │
│       a. Canonicaliza el credential sin proof            │
│       b. Recupera public key desde firma ECDSA           │
│       c. Compara contra verificationMethod del issuer    │
│    4. Decodifica encodedList (base64url → zlib → bitmap) │
│    5. Lee el bit en statusListIndex                      │
│    6. Si bit=1 → REVOKED | Si bit=0 → NOT_REVOKED      │
└──────────────────────────────────────────────────────────┘
```

---

## Flujo completo

### 1. Asignación de slot en emisión

Cuando el pipeline del issuer procesa un certificado:

```python
# Simplified from db/repositories/revocation_repository.py
def assign_slot(self, certificate_id: int) -> int:
    with self.conn.cursor() as cur:
        # SELECT FOR UPDATE para evitar race conditions
        cur.execute("SELECT list_number, next_index FROM status_lists WHERE ... FOR UPDATE")
        list_number, next_index = cur.fetchone()
        
        # Asigna el próximo slot disponible
        cur.execute("UPDATE status_lists SET next_index = next_index + 1 WHERE ...")
        cur.execute("INSERT INTO status_list_entries (cert_id, list_number, list_index) VALUES (...)")
        
        self.conn.commit()
        return list_number, next_index
```

El `statusListIndex` se asigna secuencialmente dentro de cada lista. La capacidad de cada lista se configura en `config.yml` como `revocation_list_capacity`.

### 2. Revocación

```http
POST /v1/certificates/{certificate_id}/revoke
Content-Type: application/json
Cookie: unq_session=<admin_token>
```

El issuer:
1. Busca el certificado por ID en MySQL
2. Obtiene `list_number` y `list_index` de la entry de revocación
3. Marca el bit: `UPDATE status_lists SET bits = SET_BIT(bits, <index>) WHERE list_number = <n>`
4. Retorna `204 No Content`

No se necesita interacción con blockchain. La revocación es off-chain.

### 3. Publicación de la StatusList2021Credential

```http
GET /status/revocation/{list_number}
```

El issuer construye la StatusList2021Credential bajo demanda:

1. Lee el bitset desde MySQL
2. Comprime con zlib (nivel 9)
3. Codifica en base64url (sin padding)
4. Construye el credential JSON-LD
5. Firma con ECDSA usando la private key del issuer
6. Retorna el credential firmado

La lista se regenera en cada request — no hay caché, siempre refleja el estado actual. Esto es intencional para garantizar que una revocación se refleje inmediatamente.

### 4. Verificación

El paso `s12` del verifier:

1. Extrae `credentialStatus.statusListCredential` del certificado
2. Si el host es interno, aplica `revocation_host_remap` (config.yml)
3. Descarga la StatusList2021Credential via HTTP
4. Extrae la firma (`proof`) y el credential sin proof
5. Canonicaliza el credential (JSON sort_keys)
6. Recupera la public key del issuer desde la firma ECDSA (ecrecover)
7. Compara contra la `verificationMethod` del DID document
8. Decodifica `encodedList`: base64url → zlib decompress → bytearray
9. Lee el bit: `(bytes[statusListIndex // 8] >> (statusListIndex % 8)) & 1`
10. Si bit=1 → certificado revocado

---

## Estructura de la StatusList2021Credential

### Credential sin proof

```json
{
  "@context": [
    "https://www.w3.org/2018/credentials/v1",
    "https://w3id.org/vc/status-list/2021/v1"
  ],
  "id": "did:web:localhost:8007?query=statuslist/1",
  "type": ["VerifiableCredential", "StatusList2021Credential"],
  "issuer": "did:web:localhost:8007",
  "issuanceDate": "2026-04-15T03:02:03Z",
  "name": "UNQ revocation status list #1",
  "credentialSubject": {
    "id": "did:web:localhost:8007?query=statuslist/1#list",
    "type": "StatusList2021",
    "statusPurpose": "revocation",
    "encodedList": "eJztzrENwCAQBMBNKP-__o8sY..."
  }
}
```

### Credential firmada

```json
{
  "@context": [...],
  "id": "did:web:localhost:8007?query=statuslist/1",
  "type": ["VerifiableCredential", "StatusList2021Credential"],
  "issuer": "did:web:localhost:8007",
  "issuanceDate": "2026-04-15T03:02:03Z",
  "name": "UNQ revocation status list #1",
  "credentialSubject": {
    "id": "did:web:localhost:8007?query=statuslist/1#list",
    "type": "StatusList2021",
    "statusPurpose": "revocation",
    "encodedList": "eJztzrENwCAQBMBNKP-__o8sY..."
  },
  "proof": {
    "type": "DataIntegrityProof",
    "cryptosuite": "ethereum-personal-sign-2023",
    "proofPurpose": "assertionMethod",
    "created": "2026-04-15T03:02:03Z",
    "verificationMethod": "did:web:localhost:8007#key-1",
    "proofValue": "0xabc123def456..."
  }
}
```

---

## Formato del bitmap

### Asignación de bits

```
Byte 0      Byte 1      Byte 2      ...
┌───┬───┬───┬───┬───┐ ┌───┬───┬───┬───┐ ┌───┬───┐
│ 7 │ 6 │ 5 │ 4 │...│ │15 │14 │11 │10 │...│   ...
└───┴───┴───┴───┴───┘ └───┴───┴───┴───┘ └───┴───┘
  ↑                       ↑
  bit 0                   bit 8
  (slot 0)                (slot 8)
```

Cada byte almacena 8 slots. El slot `N` está en el byte `N // 8`, bit `N % 8`.

```
statusListIndex = 42
byte_index = 42 // 8 = 5 (byte 5)
bit_offset = 42 % 8 = 2 (bit 2 del byte 5)

bit = (bytes[5] >> 2) & 1
```

### Compresión y encoding

```
bits (bytearray)
    │
    ▼
zlib.compress(level=9)  →  bytes comprimidos
    │
    ▼
base64.urlsafe_b64encode()  →  string sin padding '='
    │
    ▼
encodedList (string)
```

El verifier invierte el proceso:

```
encodedList (string)
    │
    ▼
base64.urlsafe_b64decode()  →  bytes comprimidos
    │
    ▼
zlib.decompress()  →  bytearray original
    │
    ▼
Lectura del bit en statusListIndex
```

---

## Firma ECDSA (ethereum-personal-sign-2023)

La StatusList2021Credential se firma con el cryptosuite `ethereum-personal-sign-2023`, que usa firma ECDSA sobre secp256k1 (la misma curva de Ethereum).

**Proceso de firma** (issuer):

```python
# 1. Canonicalizar el credential sin proof
payload = json.dumps(credential, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

# 2. Crear mensaje EIP-191
message = encode_defunct(text=payload)

# 3. Firmar con private key del issuer
signed = Account.sign_message(message, private_key=private_key)

# 4. Agregar proof al credential
proof = {
    "type": "DataIntegrityProof",
    "cryptosuite": "ethereum-personal-sign-2023",
    "proofPurpose": "assertionMethod",
    "verificationMethod": "did:web:... #key-1",
    "proofValue": signed.signature.hex(),
}
```

**Proceso de verificación** (verifier, paso s12):

```python
# 1. Extraer credential sin proof y proof
# 2. Canonicalizar credential sin proof (mismo algoritmo)
# 3. Recuperar public key desde firma ECDSA
from eth_keys import keys
signature = keys.Signature(bytes.fromhex(proof["proofValue"]))
message_hash = encode_defunct(text=canonical_payload)
public_key = signature.recover_public_key_from_msg(message_hash)

# 4. Derivar dirección Ethereum desde public key recuperada
recovered_address = public_key.to_checksum_address()

# 5. Comparar contra verificationMethod del issuer
assert recovered_address == expected_issuer_address
```

> **Nota**: La StatusList2021Credential usa `ethereum-personal-sign-2023` como cryptosuite, **no** `merkle-proof-2019`. Esto es porque la status list NO se ancla en blockchain. Usar la firma ECDSA directa evita el costo y la complejidad de una transacción por cada actualización de la lista. La lista puede regenerarse y refirmarse sin costo cada vez que se consulta.
