# unq-cert-verifier

**Blockcerts v3 certificate verification in 15 validation steps** with web UI. Evaluates cryptographic proof, on-chain anchoring, DID resolution, revocation status, and date validity.

## Stack

- Python 3.11+, FastAPI, uvicorn (HTTPS)
- httpx (blockchain JSON-RPC, **no web3.py**)
- pyld (URDNA2015 canonicalization), cbor2 + base58 (proof decoding)
- eth-keys + eth-hash[pycryptodome] (Ethereum address derivation)
- Jinja2 (HTML templates), Pydantic v2 + pydantic-settings
- `src/` layout, pyproject.toml hatchling

## Port / Entrypoint

- **Port**: 8006
- **Entrypoint**: `unq_cert_verifier.main:app`
- **CMD**: `uvicorn unq_cert_verifier.main:app --host 0.0.0.0 --port 8006 --ssl-keyfile /certs/key.pem --ssl-certfile /certs/cert.pem`

## Key Files

| File | Purpose |
|------|---------|
| `main.py` | App factory, lifespan (httpx client, Jinja2), static files mount |
| `routes.py` | `GET /`, `POST /v1/verify`, `POST /v1/verify-encoded`, `GET /v1/cert/{uid}`, `GET /health` |
| `verifier.py` | `VerificationRunner` — dependency-aware pipeline, does NOT stop on first error (skips dependents) |
| `context.py` | `VerificationContext` — mutable dataclass shared across all steps |
| `models.py` | `VerifyRequest`, `VerifyResponse`, `StepResult`, `StepStatus` (PASS/FAIL/SKIP) |
| `proof_decoder.py` | `decode_proof_value()` — inverse of issuer encoder: base58btc → CBOR → double-CBOR decode |
| `merkle.py` | `MerkleTree` inline (~110 loc), SHA-256 binary tree, odd nodes promoted |
| `canonicalize.py` | `canonicalize_and_hash()` — URDNA2015 + SHA-256, with context cache |
| `blockchain.py` | `fetch_transaction_rpc()` — JSON-RPC via httpx |
| `did_resolver.py` | `resolve_did_document()` — fetches DID doc from `unq-did-resolver` |
| `pubkey.py` | `derive_eth_address()` — ETH address from JWK (secp256k1/K-256) or ecdsa-koblitz-pubkey |
| `steps/s01*` to `s15*` | 15 individual verification steps |

## Verification Steps

| Step | What it validates |
|------|------------------|
| s01 Parse | proofType, cryptosuite, proofPurpose |
| s02 Decode proof | Decodes proofValue (CBOR double-encoded) |
| s03 Compute local hash | Canonicalizes without proof + SHA-256 |
| s04 Compare hashes | Local hash == targetHash |
| s05 Verify Merkle proof | Reconstructs Merkle root from proof path |
| s06 Fetch transaction | eth_getTransactionByHash via JSON-RPC |
| s07 Verify on-chain anchor | tx.input == merkleRoot |
| s08 Resolve DID | Fetches DID document from resolver |
| s09 Extract public key | verificationMethod from DID doc |
| s10 Derive ETH address | From JWK or koblitz |
| s11 Compare issuer address | derived address == tx.from |
| s12 Check revocation | StatusList2021 bitmap + ECDSA signature |
| s13 Check expiration | expirationDate vs now |
| s14 Verify validity start | validFrom/issuanceDate not in future |
| s15 Ensure VM validity | verificationMethod in assertionMethod |

## Configuration

### config.yml:
- `verifier`: did_resolver_url, microsite_base_url, revocation_timeout_seconds, revocation_host_remap
- `blockchain`: rpc_url, chain, chain_id, rpc_headers

### Env (prefix `UNQ_VERIFIER_`):
- `UNQ_VERIFIER_RPC_URL`, `UNQ_VERIFIER_CHAIN`, `UNQ_VERIFIER_CHAIN_ID`
- `UNQ_VERIFIER_DID_RESOLVER_URL`, `UNQ_VERIFIER_MICROSITE_BASE_URL`
- `UNQ_VERIFIER_REVOCATION_TIMEOUT_SECONDS`
- `UNQ_CONFIG_PATH` — path to config.yml

## Architecture / Decisions

- **15 steps with dependencies**: each step declares `depends_on`. Runner skips dependents of failed steps but lets independent ones continue. No short-circuit
- **No web3.py**: blockchain queries are raw JSON-RPC via httpx
- **proofValue double-CBOR**: values inside the CBOR map are themselves CBOR-encoded. Chain: base58btc → CBOR → cbor2.loads() per field
- **Revocation is mandatory**: s12 fails if `credentialStatus` is absent. Verifies ECDSA signature (ethereum-personal-sign-2023)
- **Revocation host remap**: rewrites hosts in status list URLs for Docker container resolution
- **HTML frontend**: `index.html` Jinja2 (~520 loc) with drag-and-drop, vertical timeline, and diploma view
- **Certificate fetch by UID**: GET /v1/cert/{uid} proxied from microsite (no direct DB access)

## Dependencies

- **Internal**: `unq-did-resolver` (DID resolution), `unq-cert-microsite` (cert fetch)
- **External**: httpx, pyld, cbor2, base58, eth-keys, eth-hash, eth-utils, jinja2, PyYAML

## Testing

```bash
docker run --rm -v "$PWD/unq-cert-verifier:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

Tests in `tests/`: `test_steps.py`, `test_verifier.py`, `test_proof_decoder.py`, `test_config.py`.
Real fixture: `tests/fixtures/signed_cert.json` with valid proofValue.

## Docker

- `Dockerfile` — multi-stage builder + runtime
- Base: `python:3.11-slim-bookworm`
- Volumes: config.yml, templates, `shared/certs:ro`
- No MySQL or RabbitMQ dependency (only `unq-did-resolver`)

## Healthcheck

`GET /health` → `{"status": "ok"}`

## Non-obvious

- Canonicalization (s03) needs to fetch remote JSON-LD contexts if not cached. The `contexts/` directory starts empty.
- `httpx.AsyncClient(verify=False)` everywhere — self-signed certs in dev
- The runner does NOT short-circuit: steps with met dependencies run even if earlier steps failed
- No DB dependency — certs are fetched from the microsite by UID
- Revocation uses `eth_keys` for public key recovery from EIP-191 signatures (`\x19Ethereum Signed Message:\n`)
