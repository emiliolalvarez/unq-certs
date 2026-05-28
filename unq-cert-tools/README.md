# unq-cert-tools

Servicio API para generar certificados unsigned Blockcerts v3 (W3C Verifiable Credentials v1.1).

En el flujo operativo del proyecto, los certificados unsigned se encolan en RabbitMQ para que `unq-cert-issuer` los procese; no se persisten como archivos físicos intermedios.

## Uso rápido

### Con Docker Compose (desde la raíz del proyecto)

```bash
docker compose up unq-cert-tools
```

El servicio estará disponible en `http://localhost:8004`.

### Desarrollo local

```bash
cd unq-cert-tools
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
UNQ_ISSUER_ID="did:web:emiliolalvarez.github.io" uvicorn unq_cert_tools.main:app --reload
```

## API

### POST /v1/certificates/unsigned

Genera certificados unsigned a partir de un template JSON y una lista de recipients.

`template` debe ser un objeto JSON completo. No acepta nombre de archivo/string.

```bash
curl -X POST http://localhost:8004/v1/certificates/unsigned \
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
    "recipients": [
      {
        "recipient_name": "Juan Pérez",
        "pubkey": "ecdsa-koblitz-pubkey:msBCHdwaQ7N2ypBYupkp6uNxtr9Pg76imj",
        "identity": "juan.perez@universidad.edu",
        "final_grade": "9.5",
        "alumni_of": "https://www.unq.edu.ar",
        "degree_name": "Licenciado en Informática",
        "display_content": "<div>...</div>"
      }
    ]
  }'
```

Parámetros query:
- `?save=true` — escribe cada certificado como archivo JSON en el directorio de salida (modo de soporte/debug; no es el flujo operativo por defecto)

### GET /v1/templates

Lista los templates disponibles. Flujo recomendado:

1. `GET /v1/templates` para obtener nombres.
2. `GET /v1/templates/{name}` para recuperar el JSON del template elegido.
3. `POST /v1/certificates/unsigned` enviando ese JSON en `template`.

### GET /v1/templates/{name}

Obtiene un template específico.

### GET /health

Health check.

## Configuración

La configuración se carga desde `config.yaml` y puede ser sobreescrita con variables de entorno con prefijo `UNQ_`:

| Variable | Descripción | Default |
|----------|-------------|---------|
| `UNQ_ISSUER_ID` | DID del emisor | (requerido) |
| `UNQ_TEMPLATES_DIR` | Directorio de templates | `templates` |
| `UNQ_OUTPUT_DIR` | Directorio de salida para `?save=true` | `/workspace/unsigned_certificates` |
| `UNQ_NONCE` | Valor de nonce | `sec:nonce` |
| `UNQ_VALIDATE_CERTIFICATES` | Validar contra schema Blockcerts 3.0 | `true` |

## Templates

Los templates definen la estructura de los certificados. Ver `templates/academic-degree.json` como ejemplo.

## Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```
