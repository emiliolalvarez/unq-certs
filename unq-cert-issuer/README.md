# unq-cert-issuer

Servicio de **emisión, firma y anclaje blockchain** de certificados Blockcerts v3. Consume certificados unsigned desde RabbitMQ, ejecuta un pipeline de 12+ acciones, ancla la raíz del Merkle tree en Ethereum, adjunta la prueba criptográfica, persiste en MySQL y genera PDFs.

## Stack

- Python 3.11+ · FastAPI · uvicorn (HTTPS con certs self-signed)
- web3.py v7+ (Ethereum RPC), pyld (canonicalización URDNA2015)
- cbor2 + base58 (encoding de pruebas), aio-pika (RabbitMQ async)
- pymysql (MySQL), qrcode[pil] + wkhtmltopdf (PDFs)
- `src/` layout, `pyproject.toml` hatchling

## Pipeline de emisión

El pipeline ejecuta **12+ acciones secuenciales** que comparten un `PipelineContext`. Si una falla, el pipeline se detiene:

1. **PrepareRevocationStatus** — reserva slot de revocación en MySQL
2. **Canonicalize** — normalización JSON-LD (URDNA2015)
3. **Hash** — SHA-256 de la forma canónica
4. **BuildMerkleTree** — árbol de Merkle (inline, ~100 loc)
5. **EnsureBalance** — verifica saldo mínimo en la cuenta emisora
6. **CreateTransaction** — construye transacción Ethereum
7. **SignTransaction** — firma con clave privada (desde archivo)
8. **BroadcastTransaction** — envía a la red con reintentos
9. **WaitConfirmation** — espera confirmación en blockchain
10. **GenerateProofs** — genera `DataIntegrityProof` con proofValue en CBOR+base58btc
11. **AttachProofs** — adjunta el proof al certificado
12. **PersistToDb** — guarda en MySQL
13. **SaveCertificates** (condicional) — guarda JSON firmado a disco
14. **GeneratePdf** (condicional) — genera PDF con QR de verificación

## Endpoints

| Ruta | Descripción |
|------|-------------|
| `POST /v1/certificates/sign` | Firma un batch de certificados |
| `POST /v1/certificates/{id}/revoke` | Revoca un certificado (off-chain) |
| `GET /status/revocation/{list_number}` | Obtiene StatusList2021Credential |
| `GET /v1/certificates/issued` | Lista certificados emitidos |
| `GET /v1/certificates/issued/by-uid/{uid}` | Obtiene certificado por UID |
| `GET /v1/certificates/issued/{id}/json` | Descarga JSON firmado |
| `GET /v1/certificates/issued/{id}/pdf` | Descarga PDF con QR |
| `GET /v1/certificates/issued/{id}/verify-url` | URL de verificación |
| `POST /v1/certificates/issued/{id}/send-email` | Envía certificado por email |
| `GET /v1/transactions/{tx_hash}` | Detalle de transacción |
| `GET /health` | Healthcheck |

## Revocación (off-chain)

Cada certificado recibe un `credentialStatus` StatusList2021Entry con:
- `statusListCredential`: URL de la lista de revocación
- `statusListIndex`: índice asignado (slot en la lista)

El estado inicial es `active`. Al revocar, pasa a `revoked` sin modificar el anclaje on-chain. Los slots se asignan con `SELECT FOR UPDATE` para evitar race conditions.

## Cola de fallos (quarantine)

Cuando falla el pipeline de un batch, el issuer publica cada mensaje en la cola `<queue>_failed` (ej: `unsigned_certificates_failed`) con metadatos de error, timestamp y batch size. Luego confirma (ack) los mensajes originales para que no se reintenten. Mensajes con JSON malformado se descartan sin cuarentena.

## Configuración

### config.yml:
- `blockchain`: rpc_url, chain, chain_id, issuing_address, verification_method, rpc_headers
- `issuer`: verifier_base_url, revocation_list_capacity, revocation_base_url
- `rabbitmq`: certificates_queue
- `mysql`: host, port, db, user

### Variables de entorno (prefijo `UNQ_ISSUER_`):
- `UNQ_ISSUER_RABBITMQ_URL` — URL AMQP con credenciales
- `UNQ_ISSUER_MYSQL_PASSWORD` — password MySQL
- `UNQ_CONFIG_PATH` — ruta a config.yml

### Clave privada

La clave privada NO está en `config.yml` ni en `.env`. Docker Compose monta el archivo local definido por `PRIVATE_KEY_HOST_PATH` en la ruta fija del contenedor:
`/workspace/unq-cert-issuer/pk_issuer.txt`

## Tests

```bash
docker run --rm -v "$PWD/unq-cert-issuer:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

19 archivos de test. Fixtures en `tests/fixtures/` y `tests/conftest.py`.

## Docker

```bash
docker compose build unq-cert-issuer
docker compose up unq-cert-issuer
```

- Puerto: 8005 (HTTPS)
- Base: `python:3.11-slim-bookworm` (multi-stage con wkhtmltopdf)
- Volúmenes: `config.yml`, `shared/blockchain_certificates`, private key, `shared/certs`
- Healthcheck: `GET /health` — verifica conectividad RPC

## Dependencias de infraestructura

- **RabbitMQ**: cola `unsigned_certificates` + cola `unsigned_certificates_failed`
- **MySQL**: base de datos compartida con `unq-cert-auth`
- **RPC Ethereum**: Sepolia, BFA u otra red compatible
