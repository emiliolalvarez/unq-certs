# unq-cert-verifier

Servicio de **verificación de certificados Blockcerts v3 en 15 pasos** con UI web y API REST. Evalúa la prueba criptográfica (Merkle proof), el anclaje on-chain, la identidad del emisor (DID), el estado de revocación y las fechas de validez.

## Stack

- Python 3.11+ · FastAPI · uvicorn (HTTPS con certs self-signed)
- httpx (blockchain JSON-RPC, **sin web3.py**)
- pyld (canonicalización URDNA2015), cbor2 + base58 (decodificación de prueba)
- eth-keys + eth-hash[pycryptodome] (derivación de direcciones Ethereum)
- Jinja2 (template HTML), Pydantic v2 + pydantic-settings
- `src/` layout, `pyproject.toml` hatchling

## Los 15 pasos de verificación

El runner es **dependency-aware**: si un paso falla, salta los que dependen de él pero deja correr los independientes. No se detiene en el primer error.

| Paso | Qué valida | Depende de |
|------|-----------|-----------|
| s01 Parse | proofType, cryptosuite, proofPurpose | — |
| s02 Decode proof | Decodifica proofValue (CBOR doble encode) | s01 |
| s03 Compute local hash | Canonicaliza sin proof + SHA-256 | s01 |
| s04 Compare hashes | Hash local == targetHash | s02, s03 |
| s05 Verify Merkle proof | Reconstruye raíz desde proof path | s02, s04 |
| s06 Fetch transaction | `eth_getTransactionByHash` vía JSON-RPC | s02 |
| s07 Verify on-chain anchor | `tx.input` == merkleRoot | s05, s06 |
| s08 Resolve DID | Obtiene DID document del resolver | s01 |
| s09 Extract public key | Busca verificationMethod en DID doc | s08 |
| s10 Derive ETH address | Desde JWK (K-256) o ecdsa-koblitz-pubkey | s09 |
| s11 Compare issuer address | derived address == `tx.from` | s07, s10 |
| s12 Check revocation | StatusList2021 + firma ECDSA | s01, s08 |
| s13 Check expiration | expirationDate vs now | s01 |
| s14 Verify validity start | validFrom/issuanceDate no futuro | s01 |
| s15 Ensure VM validity | verificationMethod en assertionMethod | s09 |

## Endpoints

| Ruta | Descripción |
|------|-------------|
| `GET /` | UI web con drag-and-drop y timeline visual |
| `POST /v1/verify` | Verifica un certificado (envía JSON completo) |
| `POST /v1/verify-encoded` | Verifica un certificado encoded |
| `GET /v1/cert/{uid}` | Obtiene certificado por UID (proxy desde microsite) |
| `GET /health` | Healthcheck |

## Configuración

### config.yml:
- `verifier`: did_resolver_url, microsite_base_url, revocation_timeout_seconds, revocation_host_remap
- `blockchain`: rpc_url, chain, chain_id, rpc_headers

### Variables de entorno (prefijo `UNQ_VERIFIER_`):
- `UNQ_VERIFIER_RPC_URL`, `UNQ_VERIFIER_CHAIN`, `UNQ_VERIFIER_CHAIN_ID`
- `UNQ_VERIFIER_DID_RESOLVER_URL`, `UNQ_VERIFIER_MICROSITE_BASE_URL`
- `UNQ_VERIFIER_REVOCATION_TIMEOUT_SECONDS`
- `UNQ_CONFIG_PATH` — ruta a config.yml

## Tests

```bash
docker run --rm -v "$PWD/unq-cert-verifier:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

Tests en `tests/`. Fixture real: `tests/fixtures/signed_cert.json` con proofValue válido.

## Docker

```bash
docker compose build unq-cert-verifier
docker compose up unq-cert-verifier
```

- Puerto: 8006 (HTTPS)
- Base: `python:3.11-slim-bookworm` (multi-stage)
- Volúmenes: `config.yml`, templates, `shared/certs`
- Depende de: `unq-did-resolver` (no requiere MySQL ni RabbitMQ)

## Notas

- **No usa web3.py**: las consultas blockchain son JSON-RPC directo via httpx
- **Double-CBOR**: los valores dentro del proofValue están encodeados en CBOR dos veces (CBOR anidado)
- **Revocación obligatoria**: el paso s12 falla si el certificado no tiene `credentialStatus`
- **Host remap**: necesario en Docker para que el verifier alcance `unq-cert-issuer` (revocación) y `unq-did-resolver`
- **Canonicalización**: puede necesitar fetch de contextos JSON-LD remotos si no están cacheados
- **Sin dependencia de base de datos**: los certificados se obtienen del microsite por UID
