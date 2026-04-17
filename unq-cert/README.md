# UNQ-Cert: Certificados Académicos en Blockchain

Sistema de emisión y verificación de certificados académicos digitales anclados en blockchain (Ethereum), desarrollado por la Universidad Nacional de Quilmes.

Implementación limpia del ecosistema [Blockcerts](https://www.blockcerts.org/) v3, compatible con [W3C Verifiable Credentials v1.1](https://www.w3.org/TR/vc-data-model/).

## Servicios

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| **unq-cert-tools** | 8004 (HTTPS) | Genera certificados unsigned a partir de templates con placeholders |
| **unq-cert-issuer** | 8005 (HTTPS) | Firma certificados y los ancla en Ethereum (Sepolia) |
| **unq-cert-verifier** | 8006 (HTTPS) | Verifica certificados con 15 pasos + UI con diploma |
| **unq-did-resolver** | 8003 (HTTPS) | Resuelve identidades DID:web |

## Arquitectura

```
                    ┌─────────────────┐
                    │  unq-cert-tools │ :8004
                    │  (templates +   │
                    │   placeholders) │
                    └────────┬────────┘
                             │ unsigned certs (JSON)
                             ▼
                    ┌─────────────────┐
                    │ unq-cert-issuer │ :8005
                    │  (pipeline de   │
                    │   12 acciones)  │
                    └────────┬────────┘
                             │ signed certs + tx en Ethereum
                             ▼
┌─────────────────┐ ┌─────────────────┐
│ unq-did-resolver│ │unq-cert-verifier│ :8006
│     :8003       │◄│  (pipeline de   │
│                 │ │   15 pasos)     │
└─────────────────┘ └─────────────────┘
```

## Requisitos

- Docker y Docker Compose
- Cuenta Ethereum con fondos en Sepolia (para firmar)
- Clave privada del emisor (archivo hex, sin `0x`)
- API key de Infura (Sepolia RPC)
- API key de Etherscan (para verificación)

## Configuración

```bash
cp .env.sample .env
# Editar .env con tus claves
```

Variables principales:

| Variable | Descripción |
|----------|-------------|
| `SEPOLIA_RPC_URL` | URL del nodo Ethereum (Infura) |
| `ISSUING_ADDRESS` | Dirección pública del emisor |
| `VERIFICATION_METHOD` | DID del emisor + key fragment |
| `PRIVATE_KEY_PATH` | Path al archivo con la clave privada hex |
| `BLOCKCHAIN_EXPLORER_API_KEY` | API key de Etherscan |
| `VERIFIER_BASE_URL` | URL del verificador (para QR en PDFs) |

## Generar certificado TLS (self-signed)

```bash
mkdir -p shared/certs
openssl req -x509 -newkey rsa:2048 \
  -keyout shared/certs/key.pem \
  -out shared/certs/cert.pem \
  -days 365 -nodes -subj "/CN=localhost"
```

## Levantar servicios

```bash
docker compose up -d
```

Verificar que estén corriendo:
```bash
curl -sk https://localhost:8004/health   # cert-tools
curl -sk https://localhost:8005/health   # cert-issuer
curl -sk https://localhost:8006/health   # cert-verifier
curl -sk https://localhost:8003/1.0/identifiers/did:web:emiliolalvarez.github.io  # did-resolver
```

## Ejemplo: flujo completo

### 1. Generar un certificado unsigned

```bash
curl -sk -X POST https://localhost:8004/v1/certificates/unsigned \
  -H "Content-Type: application/json" \
  -d '{
    "template": "academic-degree",
    "recipients": [{
      "recipient_name": "Juan Pérez",
      "pubkey": "msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj",
      "identity": "juan.perez@unq.edu.ar",
      "final_grade": "9.5",
      "alumni_of": "https://www.unq.edu.ar",
      "degree_name": "Licenciado en Informática",
      "display_content": "<div><h1>UNQ</h1><p>Certificado de título</p></div>"
    }]
  }' | python3 -m json.tool
```

Esto devuelve el certificado unsigned. Guardar el JSON del campo `certificate` en un archivo:

```bash
curl -sk -X POST https://localhost:8004/v1/certificates/unsigned?save=true \
  -H "Content-Type: application/json" \
  -d '{ ... }' > /dev/null

# El cert se guarda en shared/unsigned_certificates/<uuid>.json
```

### 2. Firmar y anclar en blockchain

```bash
# Tomar el JSON del unsigned cert y enviarlo al issuer
curl -sk -X POST https://localhost:8005/v1/certificates/sign \
  -H "Content-Type: application/json" \
  -d '{
    "certificates": [
      <pegar aquí el JSON del unsigned cert>
    ]
  }' | python3 -m json.tool
```

La respuesta incluye:
- `tx_hash`: hash de la transacción en Sepolia
- `merkle_root`: raíz del Merkle tree
- `certificates[].certificate`: el certificado firmado con proof

El cert firmado se guarda en `shared/blockchain_certificates/<uuid>.json`.

### 3. Verificar el certificado

**Opción A: Via UI web**

Abrir `https://localhost:8006` y arrastrar el archivo JSON del cert firmado.

**Opción B: Via API**

```bash
curl -sk -X POST https://localhost:8006/v1/verify \
  -H "Content-Type: application/json" \
  -d '{
    "certificate": <pegar aquí el JSON del signed cert>
  }' | python3 -m json.tool
```

**Opción C: Via QR (URL encoded)**

Los PDFs generados por el issuer contienen un QR que apunta a:
```
https://localhost:8006?cert=<base64_urlsafe_zlib_json>
```

## Templates

Los templates definen la estructura del certificado usando placeholders `*|CAMPO|*`:

```json
{
  "@context": ["https://www.w3.org/2018/credentials/v1", ...],
  "type": ["VerifiableCredential", "BlockcertsCredential"],
  "issuer": "did:web:emiliolalvarez.github.io",
  "issuanceDate": "*|DATE|*",
  "id": "urn:uuid:*|CERTUID|*",
  "credentialSubject": {
    "id": "ecdsa-koblitz-pubkey:*|PUBKEY|*",
    "name": "*|RECIPIENT_NAME|*",
    ...
  }
}
```

Los placeholders se reemplazan con los datos del recipient. `*|DATE|*` y `*|CERTUID|*` se generan automáticamente.

Ver `unq-cert-tools/templates/academic-degree.json` como ejemplo.

## Pipeline de verificación (15 pasos)

| # | Paso | Grupo |
|---|------|-------|
| 1 | Parse certificate + assert proof purpose | Proof |
| 2 | Decode proofValue (base58btc + CBOR) | Proof |
| 3 | Compute local hash (URDNA2015 + SHA-256) | Proof |
| 4 | Compare hashes | Proof |
| 5 | Verify Merkle proof | Proof |
| 6 | Fetch transaction (RPC + explorer fallback) | Proof |
| 7 | Verify on-chain anchor | Proof |
| 8 | Resolve DID + fetch issuer profile | Identity |
| 9 | Extract public key (JWK o koblitz) | Identity |
| 10 | Derive Ethereum address | Identity |
| 11 | Compare issuer address | Identity |
| 12 | Ensure verification method validity | Identity |
| 13 | Check revocation | Status |
| 14 | Verify validity start date | Status |
| 15 | Check expiration | Status |

## Tests

```bash
# unq-cert-tools (36 tests)
cd unq-cert-tools && pip install -e ".[dev]" && pytest tests/ -v

# unq-cert-issuer (22 tests)
cd unq-cert-issuer && pip install -e ".[dev]" && pytest tests/ -v

# unq-cert-verifier (42 tests)
cd unq-cert-verifier && pip install -e ".[dev]" && pytest tests/ -v
```

## Dependencias congeladas

Cada servicio tiene un `requirements.lock` con versiones exactas para builds reproducibles.

Para actualizar:
```bash
cd <servicio>
pip install -e ".[dev]"
pip freeze > requirements.lock
```

## Stack tecnológico

- **Python 3.11** + FastAPI + uvicorn
- **Pydantic** para modelos y configuración
- **pyld** para canonicalización JSON-LD (URDNA2015)
- **web3.py** para interacción con Ethereum (solo en issuer)
- **httpx** para HTTP async (verifier)
- **cbor2 + base58** para encoding/decoding de proofs
- **eth-keys** para derivación de direcciones Ethereum
- **Docker** multi-stage builds con python:3.11-slim-bookworm
