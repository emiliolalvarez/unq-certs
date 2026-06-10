# Estructura del documento Blockcerts v3

> Documento de referencia sobre la estructura, versión y componentes de un certificado Blockcerts v3, incluyendo la metadata de validación (JSON Schema).

---

## Índice

- [Versión del documento](#versión-del-documento)
- [Estructura general](#estructura-general)
- [Componentes](#componentes)
  - [@context](#context)
  - [type](#type)
  - [id](#id)
  - [issuer](#issuer)
  - [issuanceDate / expirationDate / validFrom](#issuancedate--expirationdate--validfrom)
  - [credentialSubject](#credentialsubject)
  - [credentialStatus](#credentialstatus)
  - [proof](#proof)
  - [display](#display)
  - [metadata](#metadata)
  - [nonce](#nonce)
  - [name](#name)
- [JSON Schema de validación](#json-schema-de-validación)
  - [Definiciones principales](#definiciones-principales)
  - [Propiedades requeridas](#propiedades-requeridas)
  - [Validación de tipos](#validación-de-tipos)
  - [Ejemplo de validación fallida](#ejemplo-de-validación-fallida)
- [Flujo de transformación del documento](#flujo-de-transformación-del-documento)
- [Formato de la firma (proofValue)](#formato-de-la-firma-proofvalue)
  - [Estructura CBOR](#estructura-cbor)
  - [Campos del map CBOR](#campos-del-map-cbor)
  - [Secuencia de decode](#secuencia-de-decode)

---

## Versión del documento

El proyecto UNQ-Cert implementa **Blockcerts v3** según la especificación del [Blockcerts standard](https://www.blockcerts.org/guide/).

| Aspecto | Valor |
|---|---|
| Versión Blockcerts | `v3` (con extensión `v3.1` en @context) |
| @context Blockcerts | `https://w3id.org/blockcerts/v3` o `https://w3id.org/blockcerts/v3.1` |
| Estándar base | [W3C Verifiable Credentials Data Model v1.1](https://www.w3.org/TR/vc-data-model/) |
| Formato de prueba | `DataIntegrityProof` con cryptosuite `merkle-proof-2019` |
| JSON Schema | Draft-07, archivo local: `unq-cert-tools/schemas/blockcerts-v3.json` |

La diferencia entre `v3` y `v3.1` es menor: `v3.1` actualiza referencias de contexto JSON-LD. Ambos son válidos y el sistema soporta ambos.

---

## Estructura general

Un certificado Blockcerts v3 es un objeto JSON-LD con las siguientes secciones principales:

```
┌─────────────────────────────────────────┐
│  @context     ← JSON-LD context(s)      │  ← Define el vocabulario
├─────────────────────────────────────────┤
│  type         ← VerifiableCredential,   │  ← Tipo semántico
│                  BlockcertsCredential    │
├─────────────────────────────────────────┤
│  id           ← urn:uuid:...            │  ← Identificador único
├─────────────────────────────────────────┤
│  issuer       ← did:web:...             │  ← DID del emisor
├─────────────────────────────────────────┤
│  issuanceDate ← ISO 8601 timestamp      │  ← Fecha de emisión
├─────────────────────────────────────────┤
│  credentialSubject                       │  ← Datos del receptor
│  ├─ id         ← ecdsa-koblitz-pubkey:  │    ← Clave pública del receptor
│  ├─ name       ← nombre del receptor    │
│  ├─ ...        ← campos académicos      │    ← Campos variables según template
│  └─ ...                                  │
├─────────────────────────────────────────┤
│  credentialStatus (solo emitido)         │  ← Estado de revocación
├─────────────────────────────────────────┤
│  proof (solo emitido)                    │  ← Prueba criptográfica
│  ├─ type: DataIntegrityProof            │
│  ├─ cryptosuite: merkle-proof-2019      │
│  ├─ proofPurpose: assertionMethod       │
│  ├─ proofValue: z... (base58btc+CBOR)   │
│  └─ verificationMethod: did:...#key-1   │
├─────────────────────────────────────────┤
│  display      ← HTML + metadata         │  ← Representación visual
├─────────────────────────────────────────┤
│  nonce        ← sec:nonce               │  ← Protección contra replay
├─────────────────────────────────────────┤
│  name         ← nombre legible          │  ← Título del certificado
└─────────────────────────────────────────┘
```

---

## Componentes

### @context

Define el vocabulario JSON-LD del documento. Es un array de URLs y objetos inline que mapean términos cortos a URLs completas de schema.org, W3C y Blockcerts.

```json
"@context": [
  "https://www.w3.org/2018/credentials/v1",
  {
    "alumniOf": {"@id": "https://schema.org/alumniOf", "@type": "@id"},
    "finalGrade": "https://schema.org/gradeValue",
    "name": "https://schema.org/name",
    "educationalCredentialAwarded": "https://schema.org/educationalCredentialAwarded"
  },
  "https://w3id.org/security/data-integrity/v2",
  "https://w3id.org/blockcerts/v3.1"
]
```

**El template lleva el `@context` final** — el issuer NO lo modifica al firmar. Esto es importante porque la canonicalización (URDNA2015) depende del `@context` para expandir correctamente los términos JSON-LD antes de hashear.

| Contexto | Propósito |
|---|---|
| `https://www.w3.org/2018/credentials/v1` | Vocabulario base VC (`VerifiableCredential`, `credentialSubject`, `issuer`, `issuanceDate`) |
| `https://schema.org/alumniOf`, etc. | Mapeo de campos académicos a Schema.org |
| `https://w3id.org/security/data-integrity/v2` | Vocabulario para `DataIntegrityProof` |
| `https://w3id.org/blockcerts/v3.1` | Vocabulario Blockcerts (`BlockcertsCredential`, `display`, `nonce`) |

### type

Array de strings que declara los tipos semánticos del documento según JSON-LD.

```json
"type": ["VerifiableCredential", "BlockcertsCredential"]
```

- `VerifiableCredential` — tipo base del estándar W3C VC
- `BlockcertsCredential` — extensión Blockcerts (definido en `@context` de blockcerts)

### id

Identificador único del certificado. Sigue el formato `urn:uuid:` según el estándar.

```json
"id": "urn:uuid:d569298a-9dc9-4f71-8b05-ca84b5275953"
```

El UUID se genera automáticamente con `uuid4()` durante la construcción del certificado unsigned. Cada certificado tiene su propio UUID, incluso dentro de un batch.

**Validación en schema**: admite `urn:uuid:` (patrón regex) o formato URI.

### issuer

Identificador descentralizado del emisor. Siempre un DID `did:web`.

```json
"issuer": "did:web:emiliolalvarez.github.io"
```

En el template se usa el placeholder `*|ISSUER_ID|*` que el builder reemplaza con el valor de `config.yml → tools.issuer_id`.

### issuanceDate / expirationDate / validFrom

Fechas en formato ISO 8601 con indicador de zona horaria.

```json
"issuanceDate": "2026-04-05T03:02:31Z"
```

- **issuanceDate** (requerido): fecha de emisión
- **expirationDate** (opcional): fecha de expiración del certificado
- **validFrom** (opcional): fecha desde la cual el certificado es válido

El verifier valida:
- `issuanceDate`/`validFrom` no es una fecha futura (s14)
- `expirationDate` no ha pasado (s13)

### credentialSubject

Contiene las credenciales del receptor del certificado. Es un objeto JSON con al menos:

```json
"credentialSubject": {
  "id": "ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj",
  "alumniOf": {"id": "https://www.unq.edu.ar"},
  "finalGrade": "9.5",
  "educationalCredentialAwarded": "Licenciado en Informática",
  "name": "Juan Pérez"
}
```

| Campo | Descripción | Tipo |
|---|---|---|
| `id` | Clave pública del receptor en formato `ecdsa-koblitz-pubkey:<address>` | string (requerido) |
| `name` | Nombre completo del receptor | string |
| `alumniOf` | Institución de egreso | object con `@id` o string |
| `educationalCredentialAwarded` | Título otorgado | string |
| `finalGrade` | Nota final | string (numérico) |

Los campos académicos son **variables según el template**. El template define qué placeholders `*|CAMPO|*` se reemplazan. No hay un set fijo de campos — cada institución los define según su necesidad.

### credentialStatus

Aparece **solo en certificados emitidos** (no en templates). Indica el estado de revocación mediante el estándar W3C StatusList2021.

```json
"credentialStatus": {
  "id": "urn:uuid:550e8400-e29b-41d4-a716-446655440000",
  "type": "StatusList2021Entry",
  "statusPurpose": "revocation",
  "statusListIndex": "0",
  "statusListCredential": "did:web:localhost:8007?query=statuslist/1"
}
```

| Campo | Descripción |
|---|---|
| `id` | Identificador único de esta entry de status |
| `type` | `StatusList2021Entry` |
| `statusPurpose` | `revocation` (único propósito soportado) |
| `statusListIndex` | Índice del bit dentro del bitmap de revocación |
| `statusListCredential` | URL de la StatusList2021Credential firmada |

El issuer asigna `statusListIndex` mediante `SELECT FOR UPDATE` en MySQL para evitar condiciones de carrera. El verifier descarga la status list, valida su firma y lee el bit correspondiente.

### proof

Aparece **solo en certificados emitidos** (no en templates), agregado por el pipeline del issuer. Es la prueba criptográfica que vincula el certificado a la blockchain.

```json
"proof": {
  "id": "urn:uuid:5b892c71-2478-4b74-b131-4f6291f542a0",
  "type": "DataIntegrityProof",
  "cryptosuite": "merkle-proof-2019",
  "proofPurpose": "assertionMethod",
  "created": "2026-04-15T03:02:03Z",
  "proofValue": "z3KudW9Hog2a3UcsfjFbrZbWj49Us6Royrpitm5z1B84uShkT79qVG3NWCaVi37g3VMYjy5no61AT6bgXZRi4wHcy4WuK3SPAwQ4R5hBrnCPSjHcDZDfn6PPVzXVjsYgXc62qc7cpaceY92YxVnWv8CTviZUTYQ94GSbmL4PcuMMLCbVXveKtVs7rmYGpUY9YYyRF6JNRFVzrMV4BTK7pdNAATswSPWzAfAaYzN1bWVAec9dhzvNECkDrPoDLnvjwLf4FnDFxTDsz41TpYP4AnH3bHLjrzzkWBDEj7NpfwBgSGq27aBo7bLvL",
  "verificationMethod": "did:web:emiliolalvarez.github.io#key-1"
}
```

| Campo | Descripción |
|---|---|
| `id` | Identificador único del proof |
| `type` | `DataIntegrityProof` (reemplaza a `MerkleProof2019` en blockcerts v3.1) |
| `cryptosuite` | `merkle-proof-2019` — algoritmo de prueba Merkle |
| `proofPurpose` | `assertionMethod` — propósito de la prueba |
| `created` | Timestamp ISO 8601 de creación del proof |
| `proofValue` | Prueba codificada en base58btc multibase (`z...`) con CBOR |
| `verificationMethod` | DID + fragmento de la clave usada (`did:...#key-1`) |

Ver [Formato de la firma (proofValue)](#formato-de-la-firma-proofvalue) para detalle de la codificación interna.

### display

Representación visual del certificado. Contiene HTML inline para mostrar en el frontend del verifier y en el microsite.

```json
"display": {
  "contentMediaType": "text/html",
  "content": "<div style=\"...\"><h1>Universidad Nacional de Quilmes</h1>...</div>"
}
```

| Campo | Descripción |
|---|---|
| `contentMediaType` | Tipo MIME del contenido (siempre `text/html`) |
| `content` | String con el HTML de representación |
| `contentEncoding` | Opcional, encoding del contenido |

El contenido HTML se genera al crear el certificado y es parte del template. Es responsabilidad de quien emite que el HTML se vea correctamente.

### metadata

Campo opcional para metadata adicional. En el schema se define como string, pero al ser `additionalProperties: true`, puede contener cualquier estructura JSON. No se usa actualmente en el pipeline de UNQ-Cert.

### nonce

Dato único para evitar colisiones de hash y ataques de replay durante la canonicalización.

```json
"nonce": "sec:nonce"
```

El valor es fijo (`sec:nonce`) en todos los certificados. El estándar Blockcerts v3 usa el nonce como entrada de la canonicalización para garantizar que dos certificados con contenido idéntico produzcan distintos hashes.

### name

Nombre legible del certificado. Se usa como título en el frontend.

```json
"name": "Licenciado en Informática"
```

---

## JSON Schema de validación

El schema de validación se encuentra en `unq-cert-tools/schemas/blockcerts-v3.json` (formato JSON Schema Draft-07).

### Definiciones principales

El schema define 8 tipos reutilizables (definitions):

| Definición | Descripción | Validación |
|---|---|---|
| `JsonLdContext` | Contexto JSON-LD: string, array de strings, objetos o arrays anidados | `oneOf` con 3 variantes |
| `JsonLdType` | Tipo semántico: string o array de strings | `oneOf` con 2 variantes |
| `DateTime` | Fecha ISO 8601 con timezone | `type: string` |
| `Issuer` | DID del issuer: string URI u objeto con `id` | `oneOf` con 2 variantes |
| `CredentialSubject` | Sujeto del certificado | objeto con `id` requerido, tipo string, array opcional |
| `MerkleProof2019` | Prueba criptográfica | objeto con 7 propiedades, 6 requeridas |
| `Display` | Representación visual | objeto con `contentMediaType` y `content` requeridos |
| `Metadata` | Metadata extra | `type: string` |
| `Nonce` | Dato anti-replay | `type: string` |

### Propiedades requeridas

Según el schema, las siguientes propiedades son **requeridas** en un certificado Blockcerts v3:

```
id:          string (urn:uuid: o URI)
type:        JsonLdType
issuer:      Issuer (string DID u objeto)
issuanceDate: DateTime (ISO 8601)
credentialSubject: CredentialSubject
nonce:       string
proof:       MerkleProof2019
```

**Importante**: El schema valida **con `proof` requerido**, pero la validación en `unq-cert-tools` usa `validate_unsigned()` con `ignore_proof=True`, que quita la propiedad `proof` de los `required` del schema antes de validar. Esto permite validar certificados antes de que el issuer los firme.

El campo `additionalProperties: true` permite propiedades extra no definidas en el schema (como `name`, `display`, `credentialStatus`, `expirationDate`, `validFrom`).

### Validación de tipos

El schema valida tipos específicos:

**id**: Debe ser `urn:uuid:<UUID>` (patrón regex) o una URI válida (format: uri):
```json
{
  "anyOf": [
    {"type": "string", "pattern": "^urn:uuid:"},
    {"type": "string", "format": "uri"}
  ]
}
```

**proof.verificationMethod**: String URI (la referencia al DID + fragmento de clave):
```json
{"type": "string"}
```

**proof.proofValue**: String (base58btc con prefijo multibase `z`):
```json
{"type": "string"}
```

**proof.proofPurpose**: String (debe ser `assertionMethod`):
```json
{"type": "string"}
```

**proof.created**: String ISO 8601 (validación débil — solo verifica que es string):
```json
{"type": "string"}
```

### Ejemplo de validación fallida

```json
// INVÁLIDO: falta id, type, nonce y proof
{
  "@context": ["https://www.w3.org/2018/credentials/v1"],
  "issuer": "did:web:example.com",
  "issuanceDate": "no-es-una-fecha"
}
```

Errores que produciría:
```
- 'id' is a required property
- 'type' is a required property
- 'nonce' is a required property
- 'proof' is a required property
- 'issuanceDate' is not of type 'string' (cuando el valor no es string)
```

---

## Flujo de transformación del documento

```
Template (con placeholders *|...|*)
    │
    ▼
[ unq-cert-tools - builder.py ]
    │  - Deep copy del template
    │  - Reemplazo recursivo de placeholders
    │  - Generación de UUID, fecha, issuer DID
    │  - Validación contra schema (ignore_proof=True)
    ▼
Certificado unsigned (JSON sin proof, sin credentialStatus)
    │
    ▼
[ unq-cert-issuer - Pipeline ]
    │  1. Canonicalize (URDNA2015, sin proof)
    │  2. Hash (SHA-256)
    │  3. BuildMerkleTree (batch de certs)
    │  4. CreateTx + Broadcast (anchor en blockchain)
    │  5. GenerateProofs (Merkle proof → CBOR → base58btc)
    │  6. AttachProofs (inserta proof en certificado)
    │  7. PersistToDb (guarda en MySQL con statusListIndex)
    ▼
Certificado firmado (con proof + credentialStatus)
    │
    ▼
[ unq-cert-verifier ]
    │  - 15 pasos de verificación
    │  - Valida firma, DID, blockchain, revocación, fechas
    ▼
Resultado: PASS / FAIL por paso
```

---

## Formato de la firma (proofValue)

El `proofValue` es una estructura binaria codificada en **CBOR** (Concise Binary Object Representation), envuelta en **base58btc** con prefijo multibase `z`.

### Estructura CBOR

```
proofValue (string) → base58btc decode → bytes → CBOR decode → Map<Integer, Value>
                                                                      │
                                                              cada Value se
                                                              decodifica con
                                                              cbor2.loads()
```

### Campos del map CBOR

| Key | Nombre | Descripción | Tipo decodificado |
|---|---|---|---|
| `0` | `merkleRoot` | Raíz del árbol Merkle del batch | bytes (32 bytes, SHA-256) |
| `1` | `targetHash` | Hash del certificado individual | bytes (32 bytes, SHA-256) |
| `2` | `anchors` | Datos del anclaje on-chain | array de strings |
| `3` | `path` | Prueba Merkle: pares de hermanos | array de arrays `[left/right, hash]` |

**Anchors**: Array de strings con formato `<chain>:<txid>`:
```json
[
  "ethereum:0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
]
```

**Path**: Array de pares que reconstruyen el Merkle Root desde targetHash:
```json
[
  ["left", "0xabc123..."],
  ["right", "0xdef456..."],
  ["left", "0x789abc..."]
]
```

### Secuencia de decode

```
1. Verificar prefijo 'z' (multibase base58btc)
2. base58btc_decode(proofValue[1:]) → bytes CBOR
3. cbor2.loads(bytes) → Map<Integer, Value>
4. Por cada valor en el map:
   a. cbor2.loads(value) → valor decodificado
   b. Según key:
      - 0 (merkleRoot): bytes a hex
      - 1 (targetHash): bytes a hex
      - 2 (anchors): array de strings UTF-8
      - 3 (path): array de [string, bytes_a_hex]
```

El verifier implementa esta secuencia en `proof_decoder.py` y el issuer la genera en `actions/generate_proofs.py`. El Merkle Root es el mismo hash que se ancla en la transacción blockchain como `input` data (self-send 0 ETH).
