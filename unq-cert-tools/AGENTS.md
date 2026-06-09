# unq-cert-tools

Generación de certificados Blockcerts v3 **unsigned** a partir de templates JSON con placeholders `*|PLACEHOLDER|*`.

## Stack

- Python 3.11+, FastAPI, uvicorn (HTTPS)
- Pydantic v2 + pydantic-settings para models y config
- `aio-pika` para RabbitMQ async
- `jsonschema` para validación contra schema Blockcerts v3
- `pyproject.toml` con hatchling build system, `src/` layout

## Puerto / Entrypoint

- **Port**: 8004
- **Entrypoint**: `src/unq_cert_tools/main.py` → `app:app`
- **CMD**: `uvicorn unq_cert_tools.main:app --host 0.0.0.0 --port 8004 --ssl-keyfile /certs/key.pem --ssl-certfile /certs/cert.pem`

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `src/unq_cert_tools/main.py` | App factory, carga templates en startup, conecta RabbitMQ en lifespan |
| `src/unq_cert_tools/config.py` | `Settings` vía pydantic-settings + YAML (`tools`, `rabbitmq` secciones) |
| `src/unq_cert_tools/models.py` | Pydantic models para requests/responses |
| `src/unq_cert_tools/routes.py` | `POST /v1/certificates/unsigned`, `POST /v1/certificates/batch`, `GET /v1/templates`, `GET /health` |
| `src/unq_cert_tools/template_engine.py` | Carga templates del FS, parsea placeholders `*|PLACEHOLDER|*` |
| `src/unq_cert_tools/builder.py` | Deep copy + remplazo recursivo de placeholders. Genera CERTUID (uuid4), DATE (UTC ISO) |
| `src/unq_cert_tools/validator.py` | Valida contra `schemas/blockcerts-v3.json`, con opción `ignore_proof=True` |

## Configuración

Lee de `config.yml` (vía `UNQ_CONFIG_PATH`):
- `tools.issuer_id` — DID del issuer
- `rabbitmq.url` — conexión RabbitMQ
- `rabbitmq.queue` — cola para batch (default: `unsigned_certificates`)

Env vars (prefijo `UNQ_`):
- `UNQ_RABBITMQ_URL` — URL AMQP (contiene credenciales, no va en YAML)
- `UNQ_TEMPLATES_DIR`, `UNQ_OUTPUT_DIR`, `UNQ_SCHEMA_PATH`, `UNQ_NONCE`, `UNQ_VALIDATE_CERTIFICATES` — defaults bootstrapping, ver `config.py` para defaults exactos

Precedencia: init > env > YAML > .env > file_secret

## Arquitectura / Decisiones

- **Dos flujos**: `POST .../unsigned` devuelve el cert en la response (sync); `POST .../batch` encola en RabbitMQ para `unq-cert-issuer` (async)
- **Placeholders `*|PLACEHOLDER|*`**: formato heredado de cert-tools. System placeholders auto-generados: `DATE`, `CERTUID`, `ISSUER_ID`; el resto vienen del recipient
- **Template tiene el `@context` final**: el issuer NO lo modifica
- **Recipient keys**: case-insensitive via `k.upper()`

## Dependencias

- **Internal**: `unq-cert-rabbitmq` (cola), `unq-cert-issuer` (consume batch)
- **External**: fastapi, uvicorn, pydantic, jsonschema, aio-pika, PyYAML

## Testing

```bash
docker run --rm -v "$PWD/unq-cert-tools:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

Tests en `tests/`: `test_api.py`, `test_builder.py`, `test_template_engine.py`, `test_validator.py`.
Fixtures: `tests/fixtures/sample_request.json`, `sample_template.json`.

## Docker

- `Dockerfile` — multi-stage (builder + runtime)
- Base: `python:3.11-slim-bookworm`
- Volúmenes: `config.yml:ro`, templates, `shared/certs:ro`

## Healthcheck

`GET /health` → `{"status": "ok"}`

## No-obvio

- El template se envía como JSON inline en el body, no como nombre de archivo
- `GET /v1/templates` existe como helper para que el frontend obtenga el JSON
- El placeholder `ISSUER_ID` del template es el DID del issuer (ej: `did:web:...`)
- FastAPI sirve `/docs` y `/openapi.json` por defecto (no deshabilitados)
- Si RabbitMQ no está disponible, el servicio falla al arrancar (no hay reconexión lazy)
