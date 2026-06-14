# unq-cert-issuer

**Blockcerts v3 signing and on-chain anchoring pipeline.** Consumes unsigned certificates, builds a Merkle tree, anchors the root on Ethereum, attaches cryptographic proofs, persists to MySQL, and generates PDFs.

## Stack

- Python 3.11+, FastAPI, uvicorn (HTTPS)
- web3.py v7+ (Ethereum RPC, no patches needed)
- pyld (URDNA2015 canonicalization), cbor2 + base58 (proof encoding)
- aio-pika (async RabbitMQ), pymysql (MySQL), qrcode[pil] (PDFs)
- `src/` layout, pyproject.toml hatchling

## Port / Entrypoint

- **Port**: 8005
- **Entrypoint**: `unq_cert_issuer.main:app`
- **CMD**: `uvicorn unq_cert_issuer.main:app --host 0.0.0.0 --port 8005 --ssl-keyfile /certs/key.pem --ssl-certfile /certs/cert.pem`

## Key Files

| File | Purpose |
|------|---------|
| `main.py` | App factory, lifespan (Ethereum, MySQL, RabbitMQ consumer), routers |
| `config.py` | `IssuerSettings` via pydantic-settings + YAML. Resolves RPC headers from env |
| `routes.py` | `POST /v1/certificates/sign`, `POST /.../{id}/revoke`, `GET /health` |
| `consumer.py` | Async RabbitMQ consumer. Batches messages, runs pipeline in ThreadPoolExecutor. Publishes failures to `<queue>_failed` |
| `ethereum.py` | `EthereumConnector` — thin web3.py v7+ wrapper, POA middleware |
| `merkle.py` | `MerkleTree` inline (~100 loc, no merkletools dep), SHA-256, based on Tierion/pymerkletools |
| `pipeline/` | `Action` protocol, `PipelineContext`, `PipelineRunner` + `factory.py` (assembles 12+ actions) |
| `actions/` | 12+ individual actions: Canonicalize → Hash → BuildMerkleTree → EnsureBalance → CreateTx → SignTx → Broadcast → WaitConfirm → GenerateProofs → AttachProofs → PersistToDb → SaveCertificates → GeneratePdf |
| `db/` | MySQL connection, migrations, repositories (CertificateRepository, RevocationRepository) |
| `revocation_status_list.py` | Build and sign StatusList2021 credentials |
| `microsite_routes.py` | Frontend endpoints: list certs, download JSON/PDF, transaction detail, verify URL |

## Configuration

### config.yml:
- `blockchain`: rpc_url, chain, chain_id, issuing_address, verification_method, rpc_headers
- `issuer`: verifier_base_url, revocation_list_capacity, revocation_base_url
- `rabbitmq`: certificates_queue
- `mysql`: host, port, db, user

### Env (prefix `UNQ_ISSUER_`):
- `UNQ_ISSUER_RABBITMQ_URL` — AMQP URL with credentials
- `UNQ_ISSUER_MYSQL_PASSWORD` — MySQL password
- `UNQ_CONFIG_PATH` — path to config.yml

### Private key
Fixed container path: `/workspace/unq-cert-issuer/pk_issuer.txt` (hardcoded in `config.py`). Not in YAML or env. Docker compose mounts `${PRIVATE_KEY_HOST_PATH}` there.

## Architecture / Decisions

- **Pipeline of 12+ sequential actions**: share `PipelineContext`, stop on first error. Last two (SaveCertificates, GeneratePdf) are conditional
- **Merkle tree inline**: 100 loc, SHA-256. Avoids `merkletools`/`pysha3` dependency issues
- **Proof encoding**: `DataIntegrityProof` with cryptosuite `merkle-proof-2019`. proofValue is CBOR (integer keys 0-3) + base58btc multibase prefix `z`
- **Off-chain revocation**: each cert gets `credentialStatus` StatusList2021Entry. Slots reserved in MySQL via `SELECT FOR UPDATE`
- **Consumer**: async batch (default 10 msg / 30s timeout). Pipeline runs sync in ThreadPoolExecutor. Failures go to `<queue>_failed`
- **POA chains**: injects `ExtraDataToPOAMiddleware` for BFA, BSC, Polygon
- **RPC headers**: YAML list of `{name, env|value}` pairs. `env` resolves from environment variables

## Dependencies

- **Internal**: `unq-cert-tools` (produces queue messages), `unq-cert-verifier` (QR links), `unq-cert-microsite` (frontend)
- **External**: RabbitMQ, MySQL, Ethereum RPC (Sepolia/BFA)
- **PDF**: requires `wkhtmltopdf` (installed in Dockerfile)

## Testing

```bash
docker run --rm -v "$PWD/unq-cert-issuer:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

19 test files in `tests/`. Fixtures in `tests/fixtures/` and `tests/conftest.py`.

## Docker

- `Dockerfile` — multi-stage builder + runtime. Installs wkhtmltopdf
- Base: `python:3.11-slim-bookworm`
- Volumes: config.yml, blockchain_certificates, private key (ro), certs

## Healthcheck

`GET /health` → `{"status": "ok"|"degraded", "chain_connected": bool, "chain_id": int|null}`

Checks RPC connectivity. Returns `"degraded"` if RPC is unreachable (API still works).

## Non-obvious

- `UpdateContextAction` exists on disk but is NOT used in the pipeline (dead code). The template already has the final @context.
- Failed queue is auto-derived: `unsigned_certificates` → `unsigned_certificates_failed`
- Revocation uses `SELECT FOR UPDATE` with retry to prevent race conditions
- In-memory context cache (`_CONTEXT_CACHE` dict) + `contexts/` directory for JSON-LD
- `golden_signed_cert.json` and `sample_unsigned_cert.json` are NOT a matching pair for E2E tests
