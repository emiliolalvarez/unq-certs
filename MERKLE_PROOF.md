# Merkle Proof 2019: Procedimiento de Verificación

## Contexto

`merkle-proof-2019` es un cryptosuite experimental definido por el [W3C Credentials Community Group](https://w3c-ccg.github.io/lds-merkle-proof-2019/) que permite anclar credenciales verificables en una blockchain pública (Ethereum, Bitcoin) usando árboles de Merkle.

A diferencia de los cryptosuites estándar de W3C VC v2.0 (`ecdsa-rdfc-2019`, `eddsa-rdfc-2022`, etc.), que verifican mediante firma digital offline, `merkle-proof-2019` requiere consultar la blockchain para completar la verificación. La prueba no es una firma — es una referencia criptográfica a un registro inmutable on-chain.

## Qué contiene el proof

Un certificado firmado con `merkle-proof-2019` tiene esta estructura en su campo `proof`:

```json
{
  "id": "urn:uuid:39107374-d686-4855-95a1-8bf64db9bbc2",
  "type": "DataIntegrityProof",
  "cryptosuite": "merkle-proof-2019",
  "proofPurpose": "assertionMethod",
  "created": "2026-04-05T03:13:17Z",
  "proofValue": "zTAfB64R8rnijzFktzcQ7KtK7Jdj...",
  "verificationMethod": "did:web:emiliolalvarez.github.io#key-1"
}
```

El `proofValue` es un string codificado en **multibase base58btc** (prefijo `z`) que contiene datos **CBOR** (Concise Binary Object Representation).

## Estructura del proofValue decodificado

Al decodificar el `proofValue` (strip `z` → base58 decode → CBOR decode), se obtiene:

```
[
  [3, path],           # Merkle proof path
  [0, merkleRoot],     # Raíz del árbol de Merkle
  [1, targetHash],     # Hash del certificado
  [2, anchors]         # Referencia a la transacción blockchain
]
```

### Claves CBOR (integer keys)

| Key | Nombre | Descripción |
|-----|--------|-------------|
| 0 | `merkleRoot` | Hash raíz del Merkle tree (hex string) |
| 1 | `targetHash` | Hash SHA-256 de este certificado específico (hex string) |
| 2 | `anchors` | Array de anclas blockchain |
| 3 | `path` | Camino de hashes desde targetHash hasta merkleRoot |

### Formato del path

```
path = [
  [direction, cbor(sibling_hash)],
  [direction, cbor(sibling_hash)],
  ...
]
```

Donde `direction`: 0 = left (hermano a la izquierda), 1 = right (hermano a la derecha).

### Formato del anchor

```
anchor = [
  [0, chain_type],       # 0=Bitcoin, 1=Ethereum
  [1, chain_id],         # 11155111 para Sepolia, 1 para mainnet
  [2, cbor(tx_hash)]     # Hash de la transacción
]
```

### Double CBOR encoding

Los valores de `merkleRoot`, `targetHash`, los siblings del path, y el `tx_hash` están **doblemente codificados en CBOR** — es decir, son strings codificados con `cbor.dumps()` dentro de la estructura CBOR principal. Al decodificar, se necesita aplicar `cbor.loads()` dos veces para obtener el string final.

## Emisión: cómo se construye el proof

### Paso 1: Hashear los certificados

Para cada certificado en el batch:

```
certificado JSON (sin proof)
    → Canonicalización JSON-LD (URDNA2015)
    → Representación en N-Quads (texto determinístico)
    → SHA-256
    → targetHash (32 bytes, hex string)
```

La canonicalización asegura que el mismo certificado siempre produce el mismo hash, independientemente del orden de las claves JSON o el formato.

> Como el hash queda anclado y no se puede recalcular, cambiar la versión de la biblioteca de canonicalización, el `@context` de la plantilla o la clave del emisor tiene efecto **retroactivo** sobre lo ya emitido. Ver [Qué cambios invalidan certificados ya emitidos](docs/cambios-y-certificados-emitidos.md).

### Paso 2: Construir el Merkle tree

Con los hashes de todos los certificados del batch, se construye un árbol binario:

```
                    Merkle Root (on-chain)
                   /                      \
            Hash(0,1)                    Hash(2,3)
           /         \                  /         \
      Hash(cert₀)  Hash(cert₁)    Hash(cert₂)  Hash(cert₃)
```

Cada nodo interno es `SHA-256(hijo_izquierdo || hijo_derecho)`.

Si el número de hojas es impar, la última hoja se promueve al nivel siguiente sin hashear.

El resultado es un **Merkle root**: un único hash de 32 bytes que representa todo el batch.

### Paso 3: Anclar en blockchain

Se crea una transacción Ethereum con:

```
from:  dirección del emisor (0x8f64f4...)
to:    dirección del emisor (self-send)
value: 0 ETH
data:  merkle_root (32 bytes)
```

La transacción se firma con la clave privada del emisor y se envía a la red. El hash de la transacción queda como referencia permanente.

**Costo**: una sola transacción para todo el batch (1 cert o 1000 certs, mismo costo de gas).

#### Costo de gas medido

Medición sobre BFA (20 corridas, 5 repeticiones por tamaño de lote):

| Lote | Transacciones | Gas | Gas por certificado |
|---:|---:|---:|---:|
| 1 | 1 | 23.176 | 23.176 |
| 10 | 1 | 23.176 | 2.318 |
| 50 | 1 | 23.176 | 464 |
| 100 | 1 | 23.176 | 232 |

El gas es constante porque lo único que viaja a la cadena son los 32 bytes de la raíz de Merkle, sin importar cuántos certificados la compongan. El costo por certificado decae de forma hiperbólica.

#### Diferencia de reglas EVM: BFA opera pre-Istanbul

El desglose del gas revela qué conjunto de reglas aplica la red:

```
23.176 = 21.000 (base) + 32 bytes × 68 gas/byte      ← BFA
21.512 = 21.000 (base) + 32 bytes × 16 gas/byte      ← Ethereum post-Istanbul
```

**EIP-2028** (Istanbul, diciembre de 2019) redujo el costo del calldata no nulo de 68 a 16 gas por byte. Los valores medidos en BFA ajustan exactamente a 68, de modo que **el nodo opera con un conjunto de reglas anterior a Istanbul**. Una corrida con un byte nulo en la raíz lo confirma: `23.112 = 21.000 + 31×68 + 1×4`, donde 4 es el costo del byte nulo, invariante entre ambas versiones.

#### El costo de anclaje revela el nivel de fork de cada red

Medir el gas de la misma transacción en dos redes expone qué reglas aplica cada una. La transacción es idéntica —*self-send* de valor cero con 32 bytes de calldata—, así que toda diferencia proviene del conjunto de reglas EVM vigente:

| Red | Gas | Regla de calldata | Fork |
|---|---:|---|---|
| **BFA** | 23.176 | 68 gas por byte no nulo | anterior a Istanbul (2019) |
| *Ethereum entre Istanbul y Pectra* | *21.512* | *16 gas por byte no nulo (EIP-2028)* | *Istanbul … Cancun* |
| **Sepolia** | 22.280 | piso de 10 gas por token (EIP-7623) | Pectra (2025) o posterior |

Verificación aritmética:

```
BFA      23.176 = 21.000 + 32 bytes × 68 gas          (pre-Istanbul)
mínimo   21.512 = 21.000 + 32 bytes × 16 gas          (EIP-2028)
Sepolia  22.280 = 21.000 + max(128×4, 128×10)         (EIP-7623)
                  tokens = 4 por byte no nulo = 128
                  estándar 128×4 = 512 | piso 128×10 = 1.280 → prevalece el piso
```

**EIP-7623** introdujo un costo mínimo por calldata para desalentar el uso de Ethereum como capa de disponibilidad de datos. Una transacción como esta —poca computación y calldata pura— cae justo en el caso que el EIP encarece: paga el piso, no el precio estándar.

El resultado es que las dos redes están en extremos opuestos de la línea de forks, y **ninguna de las dos cobra el precio "moderno" intermedio**. BFA consume un 7,7 % más que ese mínimo por ser anterior a Istanbul; Sepolia, un 3,6 % más por el piso de Pectra. Entre sí difieren apenas un 4,0 %.

Consecuencia práctica: el costo de gas del anclaje es esencialmente equivalente en ambas redes. Lo que las diferencia no es el precio sino **cómo se obtiene el gas** —BFA lo aprovisiona a las cuentas registradas; en una red pública hay que conseguirlo—. Debe tenerse en cuenta al dimensionar saldos y al comparar mediciones entre redes.

### Paso 4: Generar proof individual

Para cada certificado, se genera su Merkle path (camino de hashes hermanos desde la hoja hasta la raíz) y se codifica como CBOR + base58btc:

```python
proof_data = [
    [3, [[direction, cbor(sibling)], ...]],  # path
    [0, cbor(merkle_root)],                  # root
    [1, cbor(target_hash)],                  # hash del cert
    [2, [[[0, 1], [1, chain_id], [2, cbor(tx_hash)]]]],  # anchor
]
proofValue = "z" + base58btc(cbor(proof_data))
```

## Verificación: los 7 pasos criptográficos

### Paso 1: Extraer el proof

```
certificado firmado → extraer campo "proof" → separar cert_sin_proof
```

Verificar:
- `proof.type` == `DataIntegrityProof`
- `proof.cryptosuite` == `merkle-proof-2019`
- `proof.proofPurpose` == `assertionMethod`

### Paso 2: Decodificar proofValue

```
proofValue ("zTAfB64R...")
    → strip "z" (prefijo multibase base58btc)
    → base58 decode → bytes
    → CBOR decode → array de [key, value]
    → extraer: merkleRoot, targetHash, path, anchor (tx_hash, chain_id)
```

Recordar: los valores internos requieren un segundo `cbor.loads()` (double encoding).

### Paso 3: Verificar hash local (integridad)

```
cert_sin_proof
    → Canonicalizar (URDNA2015, JSON-LD → N-Quads)
    → SHA-256
    → computed_hash

¿computed_hash == targetHash?
```

**Si no coincide**: el certificado fue modificado después de ser firmado. Verificación falla.

### Paso 4: Verificar Merkle proof (inclusión en el batch)

Reconstruir el Merkle root desde el targetHash usando el path:

```
current = targetHash

para cada nodo en path:
    si nodo es "left":
        current = SHA-256(sibling || current)
    si nodo es "right":
        current = SHA-256(current || sibling)

¿current == merkleRoot?
```

**Si no coincide**: el proof path es inválido o fue manipulado.

**Caso especial**: si el batch tiene un solo certificado, el path es vacío y `merkleRoot == targetHash`.

### Paso 5: Verificar anclaje on-chain (inmutabilidad)

Consultar la blockchain por el `tx_hash` del anchor:

```
GET eth_getTransactionByHash(tx_hash)
    → tx.input = "0x" + hex_data
    → extraer merkle_root_onchain = tx.input[2:]

¿merkle_root_onchain == merkleRoot del proof?
```

**Si no coincide**: el proof referencia una transacción que no contiene el Merkle root esperado.

**Si la transacción no existe**: el cert no está anclado en blockchain.

### Paso 6: Verificar identidad del emisor

```
proof.verificationMethod = "did:web:emiliolalvarez.github.io#key-1"
    → resolver DID → obtener DID document
    → buscar verificationMethod con id matching "#key-1"
    → extraer publicKeyJwk (EC K-256)
    → derivar dirección Ethereum:
        x, y (base64url decode) → uncompressed public key (65 bytes)
        → keccak256(public_key[1:]) → últimos 20 bytes
        → dirección Ethereum

tx.from = dirección que firmó la transacción blockchain

¿dirección derivada == tx.from?
```

**Si no coincide**: la transacción fue firmada por alguien que no es el emisor declarado en el proof.

### Paso 7: Verificar estado

- **Revocación**: si el cert tiene `credentialStatus`, consultar la lista de revocación
- **Validez temporal**: `issuanceDate`/`validFrom` no debe ser futuro, `expirationDate` no debe haber pasado

## Diagrama completo

```
CERTIFICADO FIRMADO (JSON)
│
├─ PASO 1: Extraer proof
│   └─ cert_sin_proof + proof_object
│
├─ PASO 2: Decodificar proofValue
│   └─ z... → base58 → CBOR → {merkleRoot, targetHash, path, anchor}
│
├─ PASO 3: Verificar hash (¿el cert fue modificado?)
│   ├─ cert_sin_proof → URDNA2015 → SHA-256 → computed_hash
│   └─ ¿computed_hash == targetHash? ✓/✗
│
├─ PASO 4: Verificar Merkle proof (¿el cert pertenece al batch?)
│   ├─ Reconstruir root desde targetHash + path
│   └─ ¿reconstructed_root == merkleRoot? ✓/✗
│
├─ PASO 5: Verificar on-chain (¿el root está en la blockchain?)
│   ├─ Consultar tx por tx_hash → extraer tx.input
│   └─ ¿tx.input == merkleRoot? ✓/✗
│
├─ PASO 6: Verificar emisor (¿quién firmó la tx es el emisor?)
│   ├─ DID → DID document → publicKeyJwk → dirección ETH
│   ├─ tx.from → dirección que firmó la tx
│   └─ ¿dirección derivada == tx.from? ✓/✗
│
└─ PASO 7: Verificar estado
    ├─ ¿No revocado? ✓/✗
    ├─ ¿Ya válido (fecha de inicio)? ✓/✗
    └─ ¿No expirado? ✓/✗
```

## Qué garantiza cada paso

| Paso | Pregunta que responde | Sin blockchain? |
|------|----------------------|-----------------|
| 3. Hash | ¿El certificado fue alterado? | Sí (offline) |
| 4. Merkle | ¿El cert pertenece al batch original? | Sí (offline) |
| 5. On-chain | ¿El batch fue registrado públicamente? | **No** |
| 6. Emisor | ¿Lo firmó quien dice haberlo firmado? | **No** |
| 7. Estado | ¿Sigue vigente? | Depende |

Los pasos 3 y 4 son verificables offline. Los pasos 5 y 6 requieren acceso a la blockchain y al DID resolver. Esta es la diferencia fundamental con cryptosuites estándar como `ecdsa-rdfc-2019`, donde todo se verifica offline con la public key.

## Referencia de especificaciones

| Spec | Organización | Estado |
|------|-------------|--------|
| [Verifiable Credentials v1.1](https://www.w3.org/TR/vc-data-model/) | W3C | Recommendation |
| [Data Integrity v1.0](https://www.w3.org/TR/vc-data-integrity/) | W3C | Recommendation |
| [Merkle Proof 2019](https://w3c-ccg.github.io/lds-merkle-proof-2019/) | W3C CCG | Experimental |
| [RDF Dataset Canonicalization](https://www.w3.org/TR/rdf-canon/) | W3C | Recommendation |
| [CBOR (RFC 8949)](https://www.rfc-editor.org/rfc/rfc8949) | IETF | Standard |
| [Multibase](https://www.w3.org/TR/controller-document/#multibase) | W3C | Recommendation |
| [DID Core](https://www.w3.org/TR/did-core/) | W3C | Recommendation |
