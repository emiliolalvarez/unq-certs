# unq-cert-tools

**Unsigned Blockcerts v3 certificate generation** from JSON templates with `*|PLACEHOLDER|*` merge tags.

## Stack

- Python 3.11+, FastAPI, uvicorn (HTTPS)
- Pydantic v2 + pydantic-settings for models and config
- `aio-pika` for async RabbitMQ
- `jsonschema` for Blockcerts v3 schema validation
- `pyproject.toml` hatchling build, `src/` layout

## Port / Entrypoint

- **Port**: 8004
- **Entrypoint**: `src/unq_cert_tools/main.py` → `app:app`
- **CMD**: `uvicorn unq_cert_tools.main:app --host 0.0.0.0 --port 8004 --ssl-keyfile /certs/key.pem --ssl-certfile /certs/cert.pem`

## Key Files

| File | Purpose |
|------|---------|
| `src/unq_cert_tools/main.py` | App factory, loads templates on startup, connects RabbitMQ in lifespan |
| `src/unq_cert_tools/config.py` | `Settings` via pydantic-settings + YAML (`tools`, `rabbitmq` sections) |
| `src/unq_cert_tools/models.py` | Pydantic models for requests/responses |
| `src/unq_cert_tools/routes.py` | `POST /v1/certificates/unsigned`, `POST /v1/certificates/batch`, `GET /v1/templates`, `GET /health` |
| `src/unq_cert_tools/template_engine.py` | Loads templates from FS, parses `*|PLACEHOLDER|*` tags |
| `src/unq_cert_tools/builder.py` | Deep copy + recursive placeholder replacement. Generates CERTUID (uuid4), DATE (UTC ISO) |
| `src/unq_cert_tools/validator.py` | Validates against `schemas/blockcerts-v3.json` with `ignore_proof=True` support |

## Configuration

Reads from `config.yml` (via `UNQ_CONFIG_PATH`):
- `tools.issuer_id` — issuer DID
- `rabbitmq.url` — RabbitMQ connection
- `rabbitmq.certificates_queue` — queue name for batch (default: `unsigned_certificates`)

Env vars (prefix `UNQ_`):
- `UNQ_RABBITMQ_URL` — AMQP URL (contains credentials, not in YAML)
- `UNQ_TEMPLATES_DIR`, `UNQ_OUTPUT_DIR`, `UNQ_SCHEMA_PATH`, `UNQ_NONCE`, `UNQ_VALIDATE_CERTIFICATES` — bootstrapping defaults. See `config.py` for exact values

Precedence: init > env > YAML > .env > file_secret

## Architecture / Decisions

- **Two flows**: `POST .../unsigned` returns cert in response (sync); `POST .../batch` enqueues to RabbitMQ for `unq-cert-issuer` (async)
- **Placeholders `*|PLACEHOLDER|*`**: inherited from original cert-tools. Auto-generated system placeholders: `DATE`, `CERTUID`, `ISSUER_ID`; others come from recipient
- **Template carries final `@context`**: issuer does NOT modify it
- **Recipient keys**: case-insensitive via `k.upper()`

## Dependencies

- **Internal**: `unq-cert-rabbitmq` (queue), `unq-cert-issuer` (consumes batch)
- **External**: fastapi, uvicorn, pydantic, jsonschema, aio-pika, PyYAML

## Testing

```bash
docker run --rm -v "$PWD/unq-cert-tools:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

Tests in `tests/`: `test_api.py`, `test_builder.py`, `test_template_engine.py`, `test_validator.py`.
Fixtures: `tests/fixtures/sample_request.json`, `sample_template.json`.

## Docker

- `Dockerfile` — multi-stage (builder + runtime)
- Base: `python:3.11-slim-bookworm`
- Volumes: `config.yml:ro`, templates, `shared/certs:ro`

## Healthcheck

`GET /health` → `{"status": "ok"}`

## Non-obvious

- Template is sent as inline JSON in the request body, not a file name
- `GET /v1/templates` exists as a helper so the frontend can fetch template JSON
- The `ISSUER_ID` placeholder in templates is the issuer DID (e.g. `did:web:...`)
- FastAPI serves `/docs` and `/openapi.json` by default (not disabled)
- If RabbitMQ is unavailable, the service fails at startup (no lazy reconnect)
