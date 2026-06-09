# unq-cert-issuer

Pipeline de **firma y anclaje on-chain** de certificados Blockcerts v3. Consume certificados unsigned, construye Merkle tree, ancla la root en Ethereum, adjunta prueba criptográfica, persiste en MySQL y genera PDFs.

## Stack

- Python 3.11+, FastAPI, uvicorn (HTTPS)
- web3.py v7+ (Ethereum RPC, sin patches)
- pyld (canonicalización URDNA2015), cbor2 + base58 (proof encoding)
- aio-pika (RabbitMQ async), pymysql (MySQL), qrcode[pil] (PDFs)
- `src/` layout, pyproject.toml hatchling

## Puerto / Entrypoint

- **Port**: 8005
- **Entrypoint**: `unq_cert_issuer.main:app`
- **CMD**: `uvicorn unq_cert_issuer.main:app --host 0.0.0.0 --port 8005 --ssl-keyfile /certs/key.pem --ssl-certfile /certs/cert.pem`

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `main.py` | App factory, lifespan (Ethereum, MySQL, RabbitMQ consumer), routers |
| `config.py` | `IssuerSettings` vía pydantic-settings + YAML. Resuelve RPC headers desde env |
| `routes.py` | `POST /v1/certificates/sign`, `POST /.../{id}/revoke`, `GET /health` |
| `consumer.py` | RabbitMQ consumer async. Bachea mensajes, ejecuta pipeline en ThreadPoolExecutor. Publica fallos a `<queue>_failed` |
| `ethereum.py` | `EthereumConnector` — thin wrapper sobre web3.py v7+, POA middleware |
| `merkle.py` | `MerkleTree` inline (~100 loc, sin merkletools), SHA-256, basado en Tierion/pymerkletools |
| `pipeline/` | `Action` protocol, `PipelineContext`, `PipelineRunner` + `factory.py` (arma la secuencia de 12+ acciones) |
| `actions/` | 12+ acciones individuales: Canonicalize → Hash → BuildMerkleTree → EnsureBalance → CreateTx → SignTx → Broadcast → WaitConfirm → GenerateProofs → AttachProofs → PersistToDb → SaveCertificates → GeneratePdf |
| `db/` | MySQL connection, migrations, repositories (CertificateRepository, RevocationRepository) |
| `revocation_status_list.py` | Construcción y firma de StatusList2021Credential |
| `microsite_routes.py` | Endpoints para frontend: listar certs, descargar JSON/PDF, transaction detail, verify URL |

## Configuración

### config.yml:
- `blockchain`: rpc_url, chain, chain_id, issuing_address, verification_method, rpc_headers
- `issuer`: verifier_base_url, revocation_list_capacity, revocation_base_url
- `rabbitmq`: queue
- `mysql`: host, port, db, user

### Env (prefijo `UNQ_ISSUER_`):
- `UNQ_ISSUER_RABBITMQ_URL` — AMQP URL con credenciales
- `UNQ_ISSUER_MYSQL_PASSWORD` — password MySQL
- `UNQ_CONFIG_PATH` — ruta a config.yml

### Private key
Path fijo del contenedor: `/workspace/unq-cert-issuer/pk_issuer.txt` (hardcodeado en `config.py`). No está en YAML ni env. Docker compose monta `${PRIVATE_KEY_HOST_PATH}` ahí.

## Arquitectura / Decisiones

- **Pipeline de 12+ acciones secuenciales**: comparten `PipelineContext`, paran en el primer error. Las últimas dos (SaveCertificates, GeneratePdf) son condicionales
- **Merkle tree inline**: 100 loc, SHA-256. Evita dependencia `merkletools`/`pysha3`
- **Proof encoding**: `DataIntegrityProof` con cryptosuite `merkle-proof-2019`. proofValue es CBOR (integer keys 0-3) + base58btc multibase prefix `z`
- **Revocación off-chain**: cada cert tiene `credentialStatus` StatusList2021Entry. Slots reservados en MySQL con `SELECT FOR UPDATE`
- **Consumer**: batch async (default 10 msg / 30s timeout). Pipeline corre sync en ThreadPoolExecutor. Fallos van a `<queue>_failed`
- **POA chains**: inyecta `ExtraDataToPOAMiddleware` para BFA, BSC, Polygon
- **RPC headers**: lista YAML con pares `{name, env|value}`. `env` resuelve de variables de entorno

## Dependencias

- **Internal**: `unq-cert-tools` (produce mensajes en cola), `unq-cert-verifier` (QR links), `unq-cert-microsite` (frontend)
- **External**: RabbitMQ, MySQL, Ethereum RPC (Sepolia/BFA)
- **PDF**: requiere `wkhtmltopdf` (instalado en Dockerfile)

## Testing

```bash
docker run --rm -v "$PWD/unq-cert-issuer:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

19 archivos de test en `tests/`. Fixtures en `tests/fixtures/` y `tests/conftest.py`.

## Docker

- `Dockerfile` — multi-stage builder + runtime. Instala wkhtmltopdf
- Base: `python:3.11-slim-bookworm`
- Volúmenes: config.yml, blockchain_certificates, private key (ro), certs

## Healthcheck

`GET /health` → `{"status": "ok"|"degraded", "chain_connected": bool, "chain_id": int|null}`

Verifica conectividad RPC. `"degraded"` si RPC no responde (API sigue operativa).

## No-obvio

- `UpdateContextAction` existe en disco pero NO se usa en el pipeline (dead code). El template ya tiene el @context final.
- Failed queue se deriva automáticamente: `unsigned_certificates` → `unsigned_certificates_failed`
- Revocación usa `SELECT FOR UPDATE` con retry para evitar race conditions
- Context cache en memoria (`_CONTEXT_CACHE` dict) + directorio `contexts/` para JSON-LD
- `golden_signed_cert.json` y `sample_unsigned_cert.json` NO son un par correspondiente para E2E
