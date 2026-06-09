# unq-cert-verifier

Verificación de certificados Blockcerts v3 en **15 pasos de validación** con UI web. Evalúa prueba criptográfica, anclaje on-chain, DID, revocación y fechas.

## Stack

- Python 3.11+, FastAPI, uvicorn (HTTPS)
- httpx (blockchain JSON-RPC, **sin web3.py**)
- pyld (canonicalización URDNA2015), cbor2 + base58 (proof decoding)
- eth-keys + eth-hash[pycryptodome] (derivación de dirección Ethereum)
- Jinja2 (HTML template), Pydantic v2 + pydantic-settings
- `src/` layout, pyproject.toml hatchling

## Puerto / Entrypoint

- **Port**: 8006
- **Entrypoint**: `unq_cert_verifier.main:app`
- **CMD**: `uvicorn unq_cert_verifier.main:app --host 0.0.0.0 --port 8006 --ssl-keyfile /certs/key.pem --ssl-certfile /certs/cert.pem`

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `main.py` | App factory, lifespan (httpx client, Jinja2), static mount |
| `routes.py` | `GET /`, `POST /v1/verify`, `POST /v1/verify-encoded`, `GET /v1/cert/{uid}`, `GET /health` |
| `verifier.py` | `VerificationRunner` — pipeline dependency-aware, NO para en primer error (salta dependientes) |
| `context.py` | `VerificationContext` — dataclass mutable compartido por todos los steps |
| `models.py` | `VerifyRequest`, `VerifyResponse`, `StepResult`, `StepStatus` (PASS/FAIL/SKIP) |
| `proof_decoder.py` | `decode_proof_value()` — inversa del issuer: base58btc → CBOR → double-CBOR decode |
| `merkle.py` | `MerkleTree` inline (~110 loc), SHA-256 binary tree, odd nodes promoted |
| `canonicalize.py` | `canonicalize_and_hash()` — URDNA2015 + SHA-256, con context cache |
| `blockchain.py` | `fetch_transaction_rpc()` — JSON-RPC via httpx |
| `did_resolver.py` | `resolve_did_document()` — fetch DID doc desde `unq-did-resolver` |
| `pubkey.py` | `derive_eth_address()` — dirección ETH desde JWK (secp256k1/K-256) o ecdsa-koblitz-pubkey |
| `steps/s01*` a `s15*` | 15 steps individuales de validación |

## Steps de verificación

| Step | Qué valida |
|------|-----------|
| s01 Parse | proofType, cryptosuite, proofPurpose |
| s02 Decode proof | Decodifica proofValue (CBOR doble encode) |
| s03 Compute local hash | Canonicaliza sin proof + SHA-256 |
| s04 Compare hashes | Hash local == targetHash |
| s05 Verify Merkle proof | Reconstruye Merkle root desde proof path |
| s06 Fetch transaction | eth_getTransactionByHash via JSON-RPC |
| s07 Verify on-chain anchor | tx.input == merkleRoot |
| s08 Resolve DID | Fetch DID document del resolver |
| s09 Extract public key | verificationMethod del DID doc |
| s10 Derive ETH address | De JWK o koblitz |
| s11 Compare issuer address | derived address == tx.from |
| s12 Check revocation | StatusList2021 bitmap + firma ECDSA |
| s13 Check expiration | expirationDate vs now |
| s14 Verify validity start | validFrom/issuanceDate no futuro |
| s15 Ensure VM validity | verificationMethod en assertionMethod |

## Configuración

### config.yml:
- `verifier`: did_resolver_url, microsite_base_url, revocation_timeout_seconds, revocation_host_remap
- `blockchain`: rpc_url, chain, chain_id, rpc_headers

### Env (prefijo `UNQ_VERIFIER_`):
- `UNQ_VERIFIER_RPC_URL`, `UNQ_VERIFIER_CHAIN`, `UNQ_VERIFIER_CHAIN_ID`
- `UNQ_VERIFIER_DID_RESOLVER_URL`, `UNQ_VERIFIER_MICROSITE_BASE_URL`
- `UNQ_VERIFIER_REVOCATION_TIMEOUT_SECONDS`
- `UNQ_CONFIG_PATH` — ruta a config.yml

## Arquitectura / Decisiones

- **15 steps con dependencias**: cada step declara `depends_on`. Runner salta dependientes de steps fallidos pero deja correr los independientes. No short-circuit
- **Sin web3.py**: blockchain queries son raw JSON-RPC via httpx
- **proofValue double-CBOR**: los valores dentro del mapa CBOR están ellos mismos encodeados en CBOR. Cadena: base58btc → CBOR → cbor2.loads() por campo
- **Revocación obligatoria**: s12 falla si no hay `credentialStatus`. Verifica firma ECDSA (ethereum-personal-sign-2023)
- **Revocation host remap**: reescribe hosts en status list URLs para resolución entre contenedores Docker
- **HTML frontend**: `index.html` Jinja2 (~520 loc) con drag-and-drop, timeline vertical y diploma view
- **Certificate fetch por UID**: GET /v1/cert/{uid} proxy desde microsite (sin DB directa)

## Dependencias

- **Internal**: `unq-did-resolver` (DID resolution), `unq-cert-microsite` (cert fetch)
- **External**: httpx, pyld, cbor2, base58, eth-keys, eth-hash, eth-utils, jinja2, PyYAML

## Testing

```bash
docker run --rm -v "$PWD/unq-cert-verifier:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

Tests en `tests/`: `test_steps.py`, `test_verifier.py`, `test_proof_decoder.py`, `test_config.py`.
Fixture real: `tests/fixtures/signed_cert.json` con proofValue válido.

## Docker

- `Dockerfile` — multi-stage builder + runtime
- Base: `python:3.11-slim-bookworm`
- Volúmenes: config.yml, templates, `shared/certs:ro`
- No depende de MySQL ni RabbitMQ (solo de `unq-did-resolver`)

## Healthcheck

`GET /health` → `{"status": "ok"}`

## No-obvio

- La canonicalización (s03) necesita fetch de contextos JSON-LD remotos si no están cacheados. El directorio `contexts/` arranca vacío.
- `httpx.AsyncClient(verify=False)` en todas partes — certs self-signed en dev
- El runner no short-circuit: steps con dependencias cumplidas corren incluso si pasos anteriores fallaron
- No tiene DB dependency — los certs se obtienen del microsite por UID
- La revocación usa `eth_keys` para recover de public key desde firma EIP-191 (`\x19Ethereum Signed Message:\n`)
