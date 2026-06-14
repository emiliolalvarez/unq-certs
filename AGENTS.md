# Project Rules — UNQ-Cert

## Overview

UNQ-Cert is a suite of 5 microservices for issuing, verifying, and emailing
Blockcerts v3 academic credentials on Ethereum. Each service is a Python
FastAPI app with uvicorn, running on HTTPS with self-signed certs.

## Project Structure

```
cert-tools-unq-docker/
├── docker-compose.yml         # All services
├── .env.sample                # Configuration template
├── shared/                    # Shared volumes (certs, blockchain_certificates, did)
├── unq-cert-tools/            # Port 8004 — unsigned cert generation
├── unq-cert-email/            # Port 8011 — SMTP account management + async email sending
├── unq-cert-issuer/           # Port 8005 — signing + blockchain anchoring
├── unq-cert-verifier/         # Port 8006 — verification (15 steps)
├── unq-cert-microsite/        # Port 8007 — nginx + React SPA
└── unq-did-resolver/          # Port 8003 — DID:web resolution
```

## Conventions

### Python
- Python 3.11+, type hints everywhere
- `pyproject.toml` with hatchling build system
- `src/` layout (`src/unq_cert_<service>/`)
- Pydantic for models and configuration
- `pydantic-settings` with env prefix (`UNQ_`, `UNQ_ISSUER_`, `UNQ_VERIFIER_`)
- Dependencies declared in `pyproject.toml`, frozen in `requirements.lock`

### Testing
- pytest with `tests/` directory in each service
- Async tests via `pytest-asyncio` (mode=auto)
- Fixtures in `tests/conftest.py`
- Golden reference certs in `tests/fixtures/`
- Run: `docker run --rm -v "$PWD/<service>:/app" -w /app python:3.11-slim bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"`

### Docker
- Multi-stage Dockerfile: builder (pip install) + runtime (slim)
- Base image: `python:3.11-slim-bookworm`
- HTTPS via uvicorn `--ssl-keyfile`/`--ssl-certfile` from `/certs/`
- Healthcheck with `ssl._create_unverified_context()` for self-signed
- `requirements.lock` installed first for reproducible builds

### Configuration
- YAML config file (`config.yaml`) with defaults
- Environment variables override (higher priority)
- Secrets (RPC URL, API keys, private key path) via env vars only
- Non-secrets in config.yaml

## Service Details

### unq-cert-tools (8004)
- Template-based certificate generation
- Templates use `*|PLACEHOLDER|*` merge tags (cert-tools original format)
- Builder does deep copy + recursive placeholder replacement
- Validates against vendored Blockcerts 3.0 JSON Schema

### unq-cert-email (8011)
- SMTP account CRUD with Fernet-encrypted passwords
- Async email sending via RabbitMQ consumer (3 retries, terminal failure to `email_send_failed`)
- Missing account reference on consumption → `SendingAccountUnavailable` → `email_send_failed`
- Default account fallback: first account serves as default when no explicit `is_default` set
- No SMTP defaults in config — all settings per-account in DB
- HTTP (no TLS) — nginx terminates TLS, proxies to internal port 8011

### unq-cert-issuer (8005)
- Pipeline of 12 actions with shared PipelineContext
- Actions: Canonicalize → Hash → MerkleTree → EnsureBalance → CreateTx → SignTx → Broadcast → WaitConfirm → GenerateProofs → AttachProofs → Save → PDF
- Custom MerkleTree implementation (no merkletools dependency)
- CBOR + base58btc proof encoding
- web3.py v7+ (no patches needed)
- `merkletools` replaced by inline implementation due to pysha3 incompatibility

### unq-cert-verifier (8006)
- 15 verification steps with dependency-aware runner
- Runner does NOT stop at first error — skips dependent steps
- Decodes proofValue (inverse of issuer's encoder)
- Supports both publicKeyJwk and ecdsa-koblitz-pubkey formats
- Fetches issuer profile from DID service endpoint for display
- HTML frontend with animated step display + diploma view
- No web3.py — uses httpx for blockchain queries

### unq-did-resolver (8003)
- Node.js Express service
- Resolves did:web to HTTPS URL, fetches DID document
- Self-signed TLS certs in `certs/`
- Universal Resolver API format: GET /1.0/identifiers/:did

## Key Design Decisions

- **Template format**: Certificate JSON with `*|PLACEHOLDER|*` tags, same as original cert-tools
- **@context**: Template has the final @context (issuer does NOT modify it)
- **Proof type**: `DataIntegrityProof` with `cryptosuite: merkle-proof-2019`
- **proofValue**: CBOR with integer keys (0=merkleRoot, 1=targetHash, 2=anchors, 3=path), double-encoded values, base58btc multibase prefix `z`
- **Merkle tree**: Inline implementation (~100 lines), SHA-256, based on Tierion/pymerkletools logic
- **Public key resolution**: From DID document verificationMethod (not issuer profile publicKey)
- **Blockchain config**: Configurable chain_id, rpc_url, and optional RPC headers

## Build & Deploy

```bash
# Build all
docker compose build --no-cache

# Build one service
docker compose build unq-cert-verifier --no-cache

# Run all
docker compose up -d

# Logs
docker compose logs <service> --tail 50

# Restart (template changes only — no rebuild needed)
docker compose restart unq-cert-verifier
```

## Verification Mapping

Correspondence between blockcerts-verifier checks and our steps:

| Blockcerts | UNQ Step |
|------------|----------|
| Asserting proof purpose | s01 Parse (proofPurpose check) |
| Getting transaction ID | s02 Decode proof |
| Computing local hash | s03 Compute local hash |
| Fetching remote hash | s06 Fetch transaction |
| Comparing hashes | s04 Compare hashes |
| Checking Merkle Root | s05 Verify Merkle proof |
| Checking Receipt | s05 Verify Merkle proof |
| Parsing issuer keys | s09 Extract public key |
| Checking Authenticity | s07 Verify on-chain anchor |
| Controlling Verification Method | s08 Resolve DID + s09 Extract key |
| Deriving Issuing Address | s10 Derive Ethereum address |
| Ensuring VM Validity | s15 Ensure VM validity |
| Comparing addresses | s11 Compare issuer address |
| Checking Revoked Status | s12 Check revocation |
| Verifying Validity Start Date | s14 Verify validity start |
| Checking Expiration Date | s13 Check expiration |
