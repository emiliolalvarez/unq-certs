# UNQ-Cert: Certificados Académicos en Blockchain

Sistema de emisión y verificación de certificados académicos digitales anclados en blockchain (Ethereum), desarrollado por la Universidad Nacional de Quilmes.

Implementación limpia del ecosistema [Blockcerts](https://www.blockcerts.org/) v3, compatible con [W3C Verifiable Credentials v1.1](https://www.w3.org/TR/vc-data-model/).

## Servicios

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| **unq-cert-microsite** | 8007 (HTTPS) | SPA React: carga de CSV y listado de certificados emitidos |
| **unq-cert-tools** | 8004 (HTTPS) | Genera certificados unsigned a partir de templates con placeholders |
| **unq-cert-issuer** | 8005 (HTTPS) | Firma certificados y los ancla en Ethereum |
| **unq-cert-verifier** | 8006 (HTTPS) | Verifica certificados con 15 pasos + UI con diploma |
| **unq-did-resolver** | 8003 (HTTPS) | Resuelve identidades DID:web |
| **unq-cert-rabbitmq** | 5672 / 15672 | Cola de mensajes (cert-tools → cert-issuer) |
| **unq-cert-mysql** | 3306 | Persistencia de certificados emitidos |

## Arquitectura

```
Browser
  │
  ▼
┌──────────────────────┐
│  unq-cert-microsite  │ :8007  (nginx + React SPA)
│  /upload  /certs     │
└──────┬───────────────┘
       │  proxy /v1/templates, /v1/certificates/batch
       │  proxy /v1/microsite/*
       │
       ├──────────────────────────────────────────┐
       ▼                                          ▼
┌─────────────────┐  unsigned certs  ┌─────────────────┐
│ unq-cert-tools  │ ───(RabbitMQ)──► │ unq-cert-issuer │
│    :8004        │                  │     :8005       │
└─────────────────┘                  └────────┬────────┘
                                              │ signed certs + tx hash
                                              │
                                    ┌─────────▼─────────┐   ┌──────────────────┐
                                    │ unq-cert-verifier │   │ unq-did-resolver │
                                    │     :8006         │──►│     :8003        │
                                    └───────────────────┘   └──────────────────┘
```

El microsite actúa como proxy inverso: el browser habla con un solo origen (8007) y nunca necesita CORS.

## Requisitos

- Docker y Docker Compose
- Cuenta Ethereum con fondos en la red objetivo (para firmar transacciones)
- Clave privada del emisor (archivo hex, sin `0x`)
- API key del nodo RPC (p. ej. Infura)
- API key del explorador de blockchain (p. ej. Etherscan)

## Configuración

```bash
cp .env.sample .env
# Editar .env con tus claves
```

Variables requeridas:

| Variable | Descripción |
|----------|-------------|
| `SEPOLIA_RPC_URL` | URL del nodo Ethereum |
| `CHAIN_ID` | ID numérico de la red (p. ej. `11155111` para Sepolia) |
| `ISSUER_ID` | DID del emisor (p. ej. `did:web:example.com`) |
| `ISSUING_ADDRESS` | Dirección pública del emisor |
| `VERIFICATION_METHOD` | DID del emisor + key fragment |
| `PRIVATE_KEY_PATH` | Path al archivo con la clave privada hex |
| `CHAIN` | Identificador de red (p. ej. `ethereum_sepolia`) |
| `BLOCKCHAIN_EXPLORER_API_KEY` | API key del explorador |
| `BLOCKCHAIN_EXPLORER_BASE_URL` | URL base del explorador API |
| `BLOCKCHAIN_EXPLORER_TX_URL_TEMPLATE` | Template de URL de transacción (placeholder: `{tx_hash}`) |
| `VERIFIER_BASE_URL` | URL pública del verificador detrás del microsite (p. ej. `https://microcredenciales.unq.edu.ar/verify`) |
| `DID_WEB_ALLOWED_DOMAINS` | Dominios `did:web` permitidos, separados por coma. Si se omite, acepta cualquier dominio. |
| `DID_WEB_HOST_REMAP` | Reescritura de host para fetch interno del resolver (formato: `host:puerto=contenedor:puerto`). Necesario cuando el DID apunta a `localhost` y el resolver corre dentro de Docker. |
| `RABBITMQ_USER` / `RABBITMQ_PASSWORD` | Credenciales de RabbitMQ |
| `MYSQL_ROOT_PASSWORD` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` | Credenciales de MySQL |
| `PRIVATE_KEY_PATH` | Path absoluto al archivo con la clave privada hex |

## Identidad del emisor (DID:web)

El sistema usa `did:web` como mecanismo de identidad del emisor. Los archivos que materializan esa identidad se sirven directamente desde el microsite (nginx), sin depender de servicios externos.

### Archivos

| Archivo | Ruta en nginx | Descripción |
|---------|---------------|-------------|
| `shared/did/did.json` | `/.well-known/did.json` | Documento DID con clave pública (JWK) |
| `shared/did/issuer-profile.json` | `/issuer-profile.json` | Perfil del emisor (nombre, logo, etc.) |

Estos archivos se montan como volumen en el microsite (`shared/did:/did-files:ro`), por lo que se pueden actualizar sin rebuild.

### Configuración para desarrollo local

Con `did:web:localhost:8007` el resolver busca `https://localhost:8007/.well-known/did.json`. Dentro de Docker, el resolver no puede alcanzar `localhost:8007` (que es el microsite) porque `localhost` dentro de un contenedor es el contenedor mismo. Por eso se usa `DID_WEB_HOST_REMAP`:

```
DID_WEB_ALLOWED_DOMAINS="localhost:8007"
DID_WEB_HOST_REMAP="localhost:8007=unq-cert-microsite:8007"
ISSUER_ID="did:web:localhost:8007"
VERIFICATION_METHOD="did:web:localhost:8007#key-1"
```

### Configuración para producción

Cuando el microsite esté expuesto en un dominio real (p. ej. `microcredenciales.unq.edu.ar`):

1. Actualizar `shared/did/did.json` e `issuer-profile.json` con el dominio real.
2. Actualizar `.env`:
   ```
   DID_WEB_ALLOWED_DOMAINS="microcredenciales.unq.edu.ar"
   ISSUER_ID="did:web:microcredenciales.unq.edu.ar"
   VERIFICATION_METHOD="did:web:microcredenciales.unq.edu.ar#key-1"
   ```
3. Eliminar o dejar vacía la variable `DID_WEB_HOST_REMAP` (no es necesaria con un dominio real).

### Generar la clave publicKeyJwk

El `did.json` requiere la clave pública del emisor en formato JWK (EC K-256 / secp256k1). Se deriva directamente de la clave privada que ya se usa para firmar transacciones (`pk_issuer.txt`).

**Con Python** (usando `eth-keys`, ya incluida en el issuer):

```python
import base64, sys
from eth_keys import keys

# Leer clave privada (hex sin 0x)
hex_key = open("pk_issuer.txt").read().strip()
private_key = keys.PrivateKey(bytes.fromhex(hex_key))
pub = private_key.public_key._raw_key  # 64 bytes: x || y

def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

print(f'  "kty": "EC"')
print(f'  "crv": "K-256"')
print(f'  "x": "{b64url(pub[:32])}"')
print(f'  "y": "{b64url(pub[32:])}"')
```

Ejecutar desde el contenedor del issuer:

```bash
docker exec -it unq-cert-issuer python3 - < genkey.py
```

O bien generar una clave nueva desde cero (sin clave previa):

```bash
docker run --rm python:3.11-slim bash -c "
pip install eth-keys -q
python3 -c \"
import base64, os
from eth_keys import keys

pk = keys.PrivateKey(os.urandom(32))
pub = pk.public_key._raw_key
b64 = lambda b: __import__('base64').urlsafe_b64encode(b).rstrip(b'=').decode()
print('Private key (hex):', pk.to_hex())
print('Ethereum address: ', pk.public_key.to_checksum_address())
print('publicKeyJwk:')
print(' x:', b64(pub[:32]))
print(' y:', b64(pub[32:]))
\""
```

Copiar los valores `x` e `y` en `shared/did/did.json`, y la dirección Ethereum en `ISSUING_ADDRESS`.

## Generar certificado TLS (self-signed)

Todos los servicios usan HTTPS con un certificado compartido. Generarlo una sola vez:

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
curl -sk https://localhost:8007/          # microsite
curl -sk https://localhost:8004/health    # cert-tools
curl -sk https://localhost:8005/health    # cert-issuer
curl -sk https://localhost:8006/health    # cert-verifier
```

## Crear usuario inicial (admin) del microsite

Crear el primer usuario administrador del panel:

```bash
docker compose run --rm --build unq-cert-auth python -m unq_cert_auth.bootstrap_admin --username admin
```

Opcionalmente, se puede pasar password por argumento:

```bash
docker compose run --rm --build unq-cert-auth python -m unq_cert_auth.bootstrap_admin --username admin --password "tu-password-segura"
```

Notas:
- Si no se pasa `--password`, el script solicita password y confirmación por prompt seguro.
- Si el usuario ya existe, el script no lo sobreescribe y termina sin cambios.

## Ejemplo: flujo completo

### 1. Cargar destinatarios (UI)

Abrir `https://localhost:8007/upload`, seleccionar un template y cargar un CSV con los destinatarios.

### 2. Generar un certificado unsigned (API)

```bash
curl -sk -X POST https://localhost:8004/v1/certificates/batch \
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

### 3. Firmar y anclar en blockchain

El issuer consume automáticamente los certificados de la cola RabbitMQ y los procesa en lotes. También se puede firmar directamente vía API:

```bash
curl -sk -X POST https://localhost:8005/v1/certificates/sign \
  -H "Content-Type: application/json" \
  -d '{
    "certificates": [ <JSON del unsigned cert> ]
  }' | python3 -m json.tool
```

La respuesta incluye:
- `tx_hash`: hash de la transacción en blockchain
- `merkle_root`: raíz del Merkle tree
- `certificates[].certificate`: el certificado firmado con proof

El cert firmado se guarda en `shared/blockchain_certificates/<uuid>.json`.

### 4. Verificar el certificado

**Opción A: Via UI web**

Abrir `https://localhost:8006` y arrastrar el archivo JSON del cert firmado.

**Opción B: Via QR (generado en el PDF)**

Los PDFs contienen un QR que apunta a:
```
https://<dominio-microsite>/verify?uid=<uuid-del-certificado>
```

El verificador resuelve el UUID a través del microsite y lanza la verificación automáticamente.

**Opción C: Via API**

```bash
curl -sk -X POST https://localhost:8006/v1/verify \
  -H "Content-Type: application/json" \
  -d '{ "certificate": <JSON del signed cert> }' | python3 -m json.tool
```

### 5. Ver certificados emitidos

Abrir `https://localhost:8007/certificates`. Permite paginar, filtrar por nombre/fecha/merkle root, descargar JSON o PDF, y copiar el link de verificación.

## Templates

Los templates definen la estructura del certificado usando placeholders `*|CAMPO|*`:

```json
{
  "@context": ["https://www.w3.org/2018/credentials/v1", "..."],
  "type": ["VerifiableCredential", "BlockcertsCredential"],
  "issuer": "did:web:example.com",
  "issuanceDate": "*|DATE|*",
  "id": "urn:uuid:*|CERTUID|*",
  "credentialSubject": {
    "id": "ecdsa-koblitz-pubkey:*|PUBKEY|*",
    "name": "*|RECIPIENT_NAME|*"
  }
}
```

`*|DATE|*`, `*|CERTUID|*` e `*|ISSUER_ID|*` se generan automáticamente (el último desde la variable de entorno `ISSUER_ID`). Los demás se toman del CSV o del payload JSON.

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

Los servicios requieren Python 3.11. Si el entorno local tiene una versión anterior, correr los tests con un contenedor temporal:

```bash
# unq-cert-tools (36 tests)
docker run --rm -v "$PWD/unq-cert-tools:/app" -w /app python:3.11-slim \
  bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"

# unq-cert-issuer (56 tests)
docker run --rm -v "$PWD/unq-cert-issuer:/app" -w /app python:3.11-slim \
  bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"

# unq-cert-verifier (42 tests)
docker run --rm -v "$PWD/unq-cert-verifier:/app" -w /app python:3.11-slim \
  bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

> El test `test_health_connected` del issuer requiere MySQL corriendo y falla en entornos aislados — es esperado.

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
- **React + TypeScript + Vite** para el frontend del microsite
- **nginx** como reverse proxy en el microsite
- **RabbitMQ** para la cola cert-tools → cert-issuer
- **MySQL 8** para persistencia de certificados emitidos
- **Docker** multi-stage builds con python:3.11-slim-bookworm
