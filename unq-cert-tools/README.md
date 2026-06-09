# unq-cert-tools

Servicio de **generación de certificados Blockcerts v3 unsigned** a partir de templates JSON con placeholders `*|PLACEHOLDER|*`. Los certificados se devuelven en la response (flujo sync) o se encolan en RabbitMQ para que `unq-cert-issuer` los firme y ancle en blockchain (flujo batch).

## Stack

- Python 3.11+ · FastAPI · uvicorn (HTTPS con certs self-signed)
- Pydantic v2 + pydantic-settings para configuración
- `aio-pika` para RabbitMQ async
- `jsonschema` para validación contra schema Blockcerts v3
- `src/` layout, `pyproject.toml` hatchling

## Endpoints

### `POST /v1/certificates/unsigned`

Genera un certificado unsigned. El `template` se envía como objeto JSON completo en el body (no es un nombre de archivo).

```bash
curl -X POST https://localhost:8004/v1/certificates/unsigned \
  -H "Content-Type: application/json" \
  -d '{
    "template": {
      "@context": ["https://www.w3.org/2018/credentials/v1", "https://w3id.org/blockcerts/v3.1"],
      "type": ["VerifiableCredential", "BlockcertsCredential"],
      "issuer": "did:web:example.com",
      "issuanceDate": "*|DATE|*",
      "id": "urn:uuid:*|CERTUID|*",
      "credentialSubject": {
        "id": "ecdsa-koblitz-pubkey:*|PUBKEY|*",
        "name": "*|RECIPIENT_NAME|*"
      }
    },
    "recipients": [{
      "recipient_name": "Juan Pérez",
      "pubkey": "ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj",
      "identity": "juan@universidad.edu"
    }]
  }'
```

Parámetros query:
- `?save=true` — persiste el certificado como archivo JSON en el directorio de salida (modo debug)

### `POST /v1/certificates/batch`

Similar al anterior pero **encola** los certificados en RabbitMQ para que `unq-cert-issuer` los procese async. No guarda en disco.

### `GET /v1/templates`

Lista los templates disponibles en el servidor.

### `GET /v1/templates/{name}`

Obtiene el contenido JSON de un template específico, para luego enviarlo como `template` en los endpoints de generación.

### `GET /health`

Healthcheck del servicio.

## Placeholders

El template usa el formato `*|PLACEHOLDER|*` heredado de cert-tools. Los placeholders se reemplazan automáticamente:

| Placeholder | Fuente | Ejemplo |
|-------------|--------|---------|
| `DATE` | Generado por el servicio | `2026-06-09T12:00:00Z` |
| `CERTUID` | Generado por el servicio (uuid4) | `urn:uuid:a1b2c3d4-...` |
| `ISSUER_ID` | Del settings (`config.yml`) | `did:web:example.com` |
| `RECIPIENT_NAME`, `PUBKEY`, etc. | Del objeto `recipients` | Según datos enviados |

## Configuración

Lee de `config.yml` (vía `UNQ_CONFIG_PATH`):
- `tools.issuer_id` — DID del emisor
- `rabbitmq.url` — conexión RabbitMQ
- `rabbitmq.queue` — cola para batch (default: `unsigned_certificates`)

Variables de entorno (prefijo `UNQ_`):
- `UNQ_RABBITMQ_URL` — URL AMQP con credenciales (no va en YAML)
- `UNQ_TEMPLATES_DIR`, `UNQ_OUTPUT_DIR`, `UNQ_SCHEMA_PATH`, `UNQ_NONCE`, `UNQ_VALIDATE_CERTIFICATES`

Precedencia: init > env > YAML > .env > file_secret

## Tests

```bash
docker run --rm -v "$PWD/unq-cert-tools:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

## Docker

```bash
docker compose build unq-cert-tools
docker compose up unq-cert-tools
```

- Puerto: 8004 (HTTPS)
- Base: `python:3.11-slim-bookworm` (multi-stage)
- Volúmenes: `config.yml`, templates, `shared/certs`

## Notas

- El template lleva el `@context` final — el issuer NO lo modifica
- Dos flujos de salida: HTTP response (sync) o RabbitMQ (async batch)
- La validación contra schema Blockcerts v3 es configurable
- FastAPI sirve `/docs` (OpenAPI) por defecto
