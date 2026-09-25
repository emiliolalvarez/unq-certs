# StatusList2021 — Bitmap de revocación

> El estándar W3C StatusList2021 permite revocar credenciales verificables de forma eficiente usando un bitmap (mapa de bits). En lugar de almacenar una lista de IDs revocados, cada certificado referencia un slot en una lista binaria comprimida.
>
> **Nota sobre la implementación en UNQ-Cert**: el bitmap es el formato de *publicación*, no el de *almacenamiento*. El estado se persiste de forma relacional en `certificate_status_entries` y el bitmap se materializa bajo demanda al servir la lista. No existe ninguna columna `bits`.

---

## Índice

- [¿Qué es StatusList2021?](#qué-es-statuslist2021)
- [Relación con Blockcerts](#relación-con-blockcerts)
- [Arquitectura en UNQ-Cert](#arquitectura-en-unq-cert)
- [**Requisitos de interoperabilidad**](#requisitos-de-interoperabilidad)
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
- [Firma (EcdsaSecp256k1Signature2019)](#firma-ecdsasecp256k1signature2019)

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
├─ credentialStatus                    ← escrito ANTES de canonicalizar/firmar
│   ├─ id: ".../status/revocation/1#42"
│   ├─ type: "StatusList2021Entry"
│   ├─ statusPurpose: "revocation"
│   ├─ statusListIndex: "42"           ← slot del certificado
│   └─ statusListCredential: ".../status/revocation/1"  ← URL de la lista
│
├─ proof  ← prueba Merkle + anclaje blockchain (inmutable)
└─ ...
```

La URL identifica **únicamente a la lista** (`{revocation_base_url}/{list_number}`): no lleva el índice como parámetro ni el id del certificado. El índice viaja como campo propio, `statusListIndex`.

Esto importa por el orden del pipeline: `PrepareRevocationStatusAction` es la **primera** acción, anterior a `CanonicalizeAction` y `HashAction` (ver `pipeline/factory.py`). Por lo tanto el bloque `credentialStatus` entra en la canonicalización URDNA2015, en el hash, en el árbol de Merkle y termina anclado on-chain. El par **(URL de la lista, posición en la lista)** queda tan inmutable como el certificado mismo y no puede alterarlo ni el emisor.

> **Requisito para que eso se cumpla.** El `@context` del certificado **debe declarar** `https://w3id.org/vc/status-list/2021/v1`. JSON-LD descarta los términos no mapeados durante la canonicalización, así que sin ese contexto `credentialStatus` **no entra en el hash** y el vínculo deja de estar protegido: un certificado revocado podría reapuntarse a una lista ajena conservando una prueba de Merkle válida.
>
> Los certificados emitidos antes del 2026-09-25 **no lo declaran** y tienen ese defecto. No es reparable —su hash está anclado—; requiere reemisión. La plantilla `unq-cert-tools/templates/academic-degree.json` ya fue corregida, y `unq-cert-issuer/tests/test_credential_status_is_hashed.py` fija la garantía.
>
> Peculiaridad que lo mantuvo oculto: `pyld` descarta los términos no mapeados **en silencio**, mientras que `jsonld.js` aborta. Como emisor y verificador propios los descartaban igual, los hashes coincidían y nada parecía anómalo. Solo se reveló al verificar con `cert-verifier-js`.

La **inmutabilidad** viene del proof blockchain. La **revocación** se gestiona off-chain mediante StatusList2021. Esto es intencional: lo que se ancla en blockchain es la existencia del certificado y su casilla de estado, no el estado vigente en sí. Lo único mutable es esa casilla, en la base de datos del issuer. Una institución puede revocar un certificado sin pagar gas fees.

---

## Arquitectura en UNQ-Cert

```
┌──────────────────────────────────────────────────────────┐
│                     unq-cert-issuer                      │
│                                                          │
│  Emisión (antes de canonicalizar y firmar):              │
│    1. Reserva slot: SELECT ... FOR UPDATE sobre          │
│       status_lists + INSERT en                           │
│       certificate_status_entries (status_id = 0)         │
│    2. Escribe credentialStatus en el certificado         │
│       (statusListCredential + statusListIndex)           │
│    → queda dentro del hash y del anclaje on-chain        │
│                                                          │
│  Revocación (off-chain):                                 │
│    POST /v1/certificates/{id}/revoke                     │
│    1. SELECT ... FOR UPDATE de la entry del cert         │
│    2. UPDATE certificate_status_entries                  │
│       SET status_id = 1, revoked_at, revoked_reason      │
│    3. UPDATE status_lists SET version = version + 1      │
│    4. Retorna 200 {"status":"ok","revoked":true}         │
│                                                          │
│  Publicación (bajo demanda, sin caché):                  │
│    GET /status/revocation/{list_number}                  │
│    1. Lee los status_index con status_id = 1             │
│    2. Materializa el bitmap en memoria                   │
│    3. Construye StatusList2021Credential sin proof       │
│    4. Firma con EcdsaSecp256k1Signature2019              │
│    5. Retorna la credential firmada                      │
└──────────────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────┐
│                     unq-cert-verifier                    │
│                                                          │
│  s12 - Check revocation:                                 │
│    0. Si el certificado no declara credentialStatus,     │
│       devuelve SKIP: la credencial no es revocable        │
│       (el campo es opcional en el modelo W3C VC). Los     │
│       pasos siguientes corren igual                       │
│    1. Lee statusListCredential y statusListIndex del     │
│       propio certificado firmado (no consulta la DB)     │
│    2. Fetch de la StatusList2021Credential               │
│    3. Valida firma DI (EcdsaSecp256k1Signature2019)      │
│       a. Canonicaliza el credential sin proof            │
│       b. Recupera public key desde firma ECDSA           │
│       c. Compara contra verificationMethod del issuer    │
│    4. Decodifica encodedList (base64url → zlib → bitmap) │
│    5. Lee el bit en statusListIndex                      │
│    6. Si bit=1 → REVOKED | Si bit=0 → NOT_REVOKED        │
└──────────────────────────────────────────────────────────┘
```

---

## Requisitos de interoperabilidad

Declarar revocación tiene una consecuencia que conviene tener presente: **la sola presencia de `credentialStatus` en un certificado hace que las herramientas Blockcerts disparen una cadena de verificación completa sobre la lista de estado**. `cert-verifier-js` la descarga, la instancia como credencial verificable y le corre `verify()` entera antes de leer un solo bit.

Por eso dos archivos de configuración deben cumplir requisitos que **nuestro propio verificador no necesita**, y cuya ausencia no produce ningún síntoma local.

### 1. La plantilla del certificado debe declarar el vocabulario de status list

En `unq-cert-tools/templates/academic-degree.json`, el `@context` **debe incluir**:

```json
"@context": [
  "https://www.w3.org/2018/credentials/v1",
  { "…campos propios de la UNQ…" },
  "https://w3id.org/security/data-integrity/v2",
  "https://w3id.org/vc/status-list/2021/v1",     ← obligatorio
  "https://w3id.org/blockcerts/v3.1"
]
```

Ese contexto define `StatusList2021Entry`, `statusListCredential`, `statusListIndex` y `statusPurpose`. Sin él, JSON-LD los trata como términos no mapeados.

**Las consecuencias son dos, y la segunda es de seguridad:**

- `jsonld.js` se niega a canonicalizar un documento con campos no mapeados y aborta con *"Found unmapped fields during JSON-LD normalization"*. El certificado es rechazado por toda herramienta Blockcerts.
- `pyld` los descarta **en silencio**, de modo que `credentialStatus` **no entra en el hash anclado**. El vínculo entre el certificado y su casilla de estado queda sin protección criptográfica: un certificado revocado puede reapuntarse a una lista controlada por un atacante conservando una prueba de Merkle válida.

Como emisor y verificador propios descartan los mismos términos, los hashes coinciden y **nada parece anómalo desde adentro**. Corregir la plantilla arregla los certificados futuros pero no los ya emitidos: ver [Qué cambios invalidan certificados ya emitidos](cambios-y-certificados-emitidos.md). `unq-cert-issuer/tests/test_credential_status_is_hashed.py` fija la garantía.

### 2. El issuer profile debe declarar `publicKey`

En `shared/did/issuer-profile.json.template`:

```json
"publicKey": [
  { "id": "ecdsa-koblitz-pubkey:{{ISSUING_ADDRESS}}" }
]
```

La información es **redundante** para nosotros: `unq-cert-verifier` obtiene la clave resolviendo el documento DID, y nunca consulta este campo. Pero `parseIssuerKeys` de `cert-verifier-js` lee `publicKey` o `publicKeys` del perfil y falla con *"Unable to parse JSON out of issuer identification data"* si no está, porque intenta recorrer un array indefinido.

> No agregar un campo `created` con un placeholder: el wizard no sustituye `{{ISSUER_KEY_CREATED}}` y quedaría literal en el archivo generado. `created` es opcional; si se quiere incluir, debe escribirse con una fecha real.

### 3. La lista debe ser alcanzable desde otro origen

`unq-cert-microsite/nginx.conf` debe enviar CORS en la ruta de la lista, igual que ya lo hace para `did.json` y el issuer profile:

```nginx
location /status/revocation/ {
    auth_request off;
    add_header Access-Control-Allow-Origin * always;
    ...
}
```

Un verificador de terceros corre **en el navegador del usuario**, en un origen distinto. Sin esa cabecera el navegador bloquea la lectura y el verificador informa *"no status list could be found"* aunque el endpoint devuelva 200. Es invisible a `curl`, a la biblioteca ejecutada desde Node y a toda la suite de tests.

### 4. La lista debe superar la longitud mínima

`revocation_list_capacity` debe ser **≥ 131.072**. Es el mínimo que fija la especificación W3C por privacidad de rebaño, y `cert-verifier-js` lo hace cumplir: rechaza listas más cortas sin siquiera leerlas.

---

## Flujo completo

### 0. Capacidad de una lista: se puede agrandar, no achicar

La capacidad se fija al **crear** la lista, en la columna `capacity` de `status_lists`, tomando el valor de `revocation_list_capacity`. Al servir la lista se usa el valor **de la fila**, no el de configuración: cambiar `config.yml` no afecta a listas ya creadas.

**Agrandar una lista existente es seguro.** Las posiciones de los bits son absolutas —`bits[index // 8] |= 1 << (index % 8)`—, de modo que el índice 671 es el bit 671 con cualquier capacidad; ampliar solo añade ceros al final. Además la capacidad **no viaja en el certificado** (solo la URL y el índice), y la lista se refirma en cada consulta, así que no quedan firmas desincronizadas. Basta con:

```sql
UPDATE status_lists SET capacity = 131072 WHERE purpose='revocation' AND capacity < 131072;
```

Verificado: tras ampliar de 100.000 a 131.072 con 3.563 slots asignados, un certificado activo siguió verificando 15/15 y uno revocado siguió detectándose como revocado.

**Achicarla no es seguro**: los índices por encima de la nueva capacidad quedarían fuera de rango. `encode_revocation_bits` lanza `ValueError` en ese caso, que es la salvaguarda correcta.

### 1. Asignación de slot en emisión

Cuando el pipeline del issuer procesa un certificado:

```python
# Simplified from db/repositories/revocation_repository.py — RevocationRepository
def reserve_slot(self, capacity: int) -> AllocatedStatusSlot:
    with self._conn_factory() as conn:
        with conn.cursor() as cur:
            # SELECT FOR UPDATE para evitar race conditions
            cur.execute("""
                SELECT id, list_number, capacity, next_index FROM status_lists
                WHERE purpose = 'revocation' AND is_active = 1
                ORDER BY list_number DESC LIMIT 1 FOR UPDATE
            """)
            active = cur.fetchone()

            # Si no hay lista activa, o la activa se llenó, se crea la siguiente
            # (la anterior se marca is_active = 0)

            cur.execute("UPDATE status_lists SET next_index = %s WHERE id = %s",
                        (next_index + 1, status_list_id))
            cur.execute("""
                INSERT INTO certificate_status_entries
                (certificate_id, status_list_id, status_index, status_id)
                VALUES (NULL, %s, %s, 0)
            """, (status_list_id, next_index))
            entry_id = int(cur.lastrowid)
        conn.commit()
    return AllocatedStatusSlot(entry_id, list_number, next_index)
```

La operación reintenta hasta 3 veces ante deadlock o entrada duplicada (códigos MySQL 1062, 1205, 1213).

#### Por qué el slot se reserva con `certificate_id = NULL`

El `INSERT` usa `NULL` literal: **no** se toma un lock sobre la tabla de certificados ni se infiere el próximo id. Es una consecuencia forzada del orden del pipeline — `PrepareRevocationStatusAction` es la acción **1**, `PersistToDbAction` es la **12**:

| | Momento | Restricción |
|---|---|---|
| `statusListIndex` | Antes de canonicalizar (acción 1) | Debe estar **dentro** del documento, porque forma parte de lo que se hashea y se ancla |
| `certificate_id` | Después del anclaje (acción 12) | La fila solo puede insertarse cuando ya existen `merkle_root` y `tx_hash` |

Los dos identificadores nacen necesariamente en extremos opuestos del pipeline. Inferir el próximo `certificate_id` en la acción 1 exigiría sostener un lock sobre la tabla de certificados durante todo el anclaje (`EnsureBalance → CreateTx → SignTx → Broadcast → WaitConfirm`), que puede tardar minutos esperando confirmación on-chain, serializando todos los lotes concurrentes. El esquema de dos fases evita ese lock largo: lo único serializado es el `SELECT ... FOR UPDATE` sobre `status_lists`, que dura milisegundos.

El ciclo completo del slot:

```
reserve_slot(capacity)          → INSERT ... VALUES (NULL, ...)  [acción 1]
        │
        ├─ éxito  → bind_revocation_slot(entry_id, cert_id)      [acción 12]
        │              UPDATE certificate_status_entries
        │              SET certificate_id = %s WHERE id = %s
        │
        └─ fallo  → release_revocation_slot(entry_id)            [acción 12, except]
                       DELETE FROM certificate_status_entries
                       WHERE id = %s AND certificate_id IS NULL
```

El `DELETE` incluye `AND certificate_id IS NULL` como salvaguarda: nunca puede borrar un slot ya asociado a un certificado emitido.

> **Limitación conocida.** Si el proceso muere entre el `INSERT` del slot y el `bind`, sobrevive una fila huérfana con `certificate_id = NULL`: un índice quemado en la lista. Es inofensivo para la verificación —ese bit queda en `0` permanentemente— pero consume capacidad y no existe hoy un proceso de limpieza. `release_slot()` solo cubre el fallo controlado por excepción, no la caída abrupta del proceso.

El `statusListIndex` se asigna secuencialmente dentro de cada lista. Cuando `next_index` alcanza la capacidad, la lista se desactiva y se crea la siguiente con `list_number + 1`. La capacidad se configura en `config.yml` como `revocation_list_capacity`.

### 2. Revocación

```http
POST /v1/certificates/{certificate_id}/revoke
Content-Type: application/json
Cookie: unq_session=<admin_token>
```

El issuer:
1. `SELECT status_id, status_list_id FROM certificate_status_entries WHERE certificate_id = %s FOR UPDATE`
2. Si no hay entry → `404 Certificate not found`. Si `status_id` ya es `1` → idempotente, retorna OK sin escribir
3. `UPDATE certificate_status_entries SET status_id = 1, revoked_at = NOW(), revoked_reason = %s WHERE certificate_id = %s`
4. `UPDATE status_lists SET version = version + 1 WHERE id = %s`
5. Retorna `200 OK` con `{"status": "ok", "certificate_id": <id>, "revoked": true}`

> **No existe una columna `bits`.** El estado de revocación se persiste de forma relacional: una fila por certificado en `certificate_status_entries`, con `status_id` como bandera (`0` = activo, `1` = revocado). El bitmap no se almacena — es estado derivado que se materializa recién al servir la lista (paso 3).

No se necesita interacción con blockchain. La revocación es off-chain.

### 3. Publicación de la StatusList2021Credential

```http
GET /status/revocation/{list_number}
```

El issuer construye la StatusList2021Credential bajo demanda:

1. Lee los `status_index` con `status_id = 1` de la lista (`get_list_summary` → `revoked_indices`)
2. Materializa el bitmap en memoria: `bytearray` del tamaño de la capacidad, con esos índices en 1
3. Comprime con zlib (nivel 9)
4. Codifica en base64url (sin padding)
5. Construye el credential JSON-LD
6. Firma con ECDSA usando la private key del issuer
7. Retorna el credential firmado

La lista se regenera en cada request — no hay caché, siempre refleja el estado actual. Esto es intencional para garantizar que una revocación se refleje inmediatamente.

### 4. Verificación

El paso `s12` del verifier:

1. Extrae `credentialStatus.statusListCredential` y `credentialStatus.statusListIndex` del propio certificado firmado — ambos están cubiertos por el hash y el anclaje on-chain, y no requieren consultar la base de datos del issuer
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
  "id": "https://localhost:8007/status/revocation/1",
  "type": ["VerifiableCredential", "StatusList2021Credential"],
  "issuer": "did:web:localhost:8007",
  "issuanceDate": "2026-04-15T03:02:03Z",
  "name": "UNQ revocation status list #1",
  "credentialSubject": {
    "id": "https://localhost:8007/status/revocation/1#list",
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
  "id": "https://localhost:8007/status/revocation/1",
  "type": ["VerifiableCredential", "StatusList2021Credential"],
  "issuer": "did:web:localhost:8007",
  "issuanceDate": "2026-04-15T03:02:03Z",
  "name": "UNQ revocation status list #1",
  "credentialSubject": {
    "id": "https://localhost:8007/status/revocation/1#list",
    "type": "StatusList2021",
    "statusPurpose": "revocation",
    "encodedList": "eJztzrENwCAQBMBNKP-__o8sY..."
  },
  "proof": {
    "type": "EcdsaSecp256k1Signature2019",
    "created": "2026-04-15T03:02:03Z",
    "verificationMethod": "did:web:localhost:8007#key-1",
    "proofPurpose": "assertionMethod",
    "jws": "eyJhbGciOiJFUzI1NksiLCJiNjQiOmZhbHNlLCJjcml0IjpbImI2NCJdfQ..VYcJ0PCS4aMU..."
  }
}
```

---

## Formato del bitmap

### Asignación de bits

Cada byte almacena 8 slots, en orden **little-endian a nivel de bit**: el slot `N` ocupa el byte `N // 8`, en el bit `N % 8` contado desde el bit menos significativo.

```
        Byte 0                    Byte 1                 ...
  MSB ←──────────→ LSB      MSB ←──────────→ LSB
┌───┬───┬───┬───┬───┬───┬───┬───┐┌───┬───┬───┬───┬───┬───┬───┬───┐
│ 7 │ 6 │ 5 │ 4 │ 3 │ 2 │ 1 │ 0 ││15 │14 │13 │12 │11 │10 │ 9 │ 8 │
└───┴───┴───┴───┴───┴───┴───┴───┘└───┴───┴───┴───┴───┴───┴───┴───┘
                              ↑                                ↑
                        slot 0 │                        slot 8 │
```

Escritura (issuer): `bits[N // 8] |= 1 << (N % 8)`
Lectura (verifier): `(bits[N // 8] >> (N % 8)) & 1`

El bytearray se dimensiona como `(capacity + 7) // 8`, de modo que una lista de capacidad 100 000 ocupa 12 500 bytes sin comprimir — y muchísimo menos tras zlib, dado que la enorme mayoría de los bits son cero.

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

## Firma (EcdsaSecp256k1Signature2019)

La StatusList2021Credential se firma con **EcdsaSecp256k1Signature2019**: ECDSA sobre secp256k1 —la misma curva y la misma clave que usa el issuer para firmar transacciones on-chain—. Es uno de los siete cryptosuites que `cert-verifier-js` reconoce, lo que permite que un verificador de terceros valide la lista.

A diferencia de `merkle-proof-2019`, aquí no hay anclaje en blockchain: la lista cambia con cada revocación, y anclarla costaría una transacción por cada cambio. La firma ECDSA directa lo evita, y la lista se regenera y refirma en cada consulta.

Nótese que el suite **es** el tipo de la prueba: no hay envoltorio `DataIntegrityProof` con un campo `cryptosuite`, y la firma viaja en `jws`, no en `proofValue`.

### Qué se firma

Se sigue el esquema de LD-Signatures: el documento se parte en dos, cada mitad se canonicaliza con URDNA2015 y se hashea por separado.

```python
# A — opciones de la prueba, sin `jws`, tomando prestado el @context del documento
options = {k: v for k, v in proof_options.items() if k != "jws"}
options["@context"] = credential["@context"]

# B — el documento, sin el bloque `proof`
document = {k: v for k, v in credential.items() if k != "proof"}

verify_data = sha256(canonicalize(options)) + sha256(canonicalize(document))   # 64 bytes
```

Incluir A es lo que impide reutilizar una firma válida en un bloque `proof` con otra fecha, otro `verificationMethod` u otro `proofPurpose`. Se excluye `jws` porque es el valor que se está calculando.

### Construcción del JWS

```python
header = {"alg": "ES256K", "b64": False, "crit": ["b64"]}
encoded_header = b64url(json.dumps(header, separators=(",", ":")).encode())

digest = sha256(f"{encoded_header}.".encode() + verify_data)
signature = PrivateKey(clave).sign_msg_hash(digest).to_bytes()[:64]   # r‖s compacto

proof = {
    "type": "EcdsaSecp256k1Signature2019",
    "created": "2026-09-25T02:24:10Z",
    "verificationMethod": "did:web:...#key-1",
    "proofPurpose": "assertionMethod",
    "jws": f"{encoded_header}..{b64url(signature)}",
}
```

`b64: false` indica que el payload se firma crudo. Los **dos puntos seguidos** marcan un JWS *separado*: el payload no viaja dentro, porque quien verifica lo reconstruye desde el documento que descargó.

Se descarta el byte de recuperación que devuelve `eth_keys` (65 → 64 bytes): el formato JOSE no lo contempla y no hace falta, porque el verificador ya sabe qué clave esperar.

### Verificación (paso s12)

```python
encoded_header, encoded_signature = jws.split("..")
verify_data = build_verify_data(credential=payload, proof_options=proof_sin_jws)
digest = sha256(f"{encoded_header}.".encode() + verify_data)

# El suite firma sin byte de recuperación: se prueban ambas paridades y se
# compara contra la clave que publica el documento DID.
for parity in (0, 1):
    if Signature(signature + bytes([parity])).recover_public_key_from_msg_hash(digest) == vk:
        return True
```

Cualquier alteración del `encodedList` cambia el hash de B y la firma deja de validar. `unq-cert-verifier/tests/test_status_list_signature.py` lo comprueba.

### Por qué no `ethereum-personal-sign-2023`

Era el suite anterior: canonicalización por `json.dumps(sort_keys=True)`, mensaje con el prefijo EIP-191 y firma hexadecimal en `proofValue`. Funcionaba entre nuestros propios servicios, pero **no está entre los que reconoce `cert-verifier-js`**, de modo que todo certificado nuestro que declarara `credentialStatus` era rechazado por herramientas Blockcerts — con independencia de que el certificado en sí fuera correcto.

La decisión original se había justificado frente a `merkle-proof-2019`, correctamente, pero sin evaluar el suite estándar de firma directa que cumplía el mismo requisito y además era interoperable.
