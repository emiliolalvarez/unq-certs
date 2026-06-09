# unq-did-resolver

Resolvedor `did:web` compatible con el formato **Universal Resolver API**. Convierte DIDs en URLs HTTPS, obtiene el DID document del host correspondiente, y soporta remapeo de hosts para entornos Docker.

## Stack

- Node.js 18+ · Express · js-yaml
- HTTPS nativo (certificados self-signed desde `shared/certs/`)
- Sin framework adicional. Todo en un archivo (~180 loc)

## Endpoints

| Ruta | Descripción |
|------|-------------|
| `GET /1.0/identifiers/:did` | Resuelve un `did:web:...` a su DID document |
| `GET /` | Healthcheck: "DID Web Resolver OK (HTTPS)" |

### Ejemplo

```bash
curl -k https://localhost:8003/1.0/identifiers/did:web:localhost%3A8007
```

Respuesta (formato Universal Resolver):

```json
{
  "@context": "https://w3id.org/did-resolution/v1",
  "didResolutionMetadata": { "contentType": "application/did+ld+json" },
  "didDocument": { ... },
  "didDocumentMetadata": {}
}
```

## Configuración

Lee de `config.yml` (vía `UNQ_CONFIG_PATH`):

```yaml
did_resolver:
  port: 8080
  cert_path: "/certs/cert.pem"
  key_path: "/certs/key.pem"
  allowed_domains:
    - "microcredenciales.unq.edu.ar"
  host_remap:
    - from: "localhost:8007"
      to: "unq-cert-microsite:8007"
  fetch_tls_reject_unauthorized: false
```

| Campo | Descripción |
|-------|-------------|
| `port` | Puerto interno (8080, mapeado a 8003 en compose) |
| `cert_path` / `key_path` | Certs TLS |
| `allowed_domains` | Dominios permitidos para resolver. Vacío = open resolver |
| `host_remap` | Mapeo host público → host Docker (esencial en entornos containerizados) |
| `fetch_tls_reject_unauthorized` | `false` para entornos con certs self-signed |

### Variables de entorno

- `UNQ_CONFIG_PATH` — ruta a config.yml (default: `/config/config.yml`)

## Host remap (Docker)

Dentro de Docker, `localhost:8007` dentro del contenedor apunta al contenedor mismo, no al microsite. El remap permite que el resolver alcance `unq-cert-microsite:8007` cuando recibe un DID como `did:web:localhost:8007`.

## Uso con Docker

```bash
docker compose build unq-did-resolver
docker compose up unq-did-resolver
```

- Puerto: 8080 (mapeado a 8003)
- Base: `node:18-alpine` (multi-stage)
- Volúmenes: `config.yml:ro`, `shared/certs:ro`

## Consumido por

- **`unq-cert-verifier`** — paso s08 de verificación (Resolve DID). El verifier obtiene el DID document del resolver para extraer la clave pública del emisor.

## Notas

- Los DIDs con puerto (ej: `did:web:localhost:8007`) requieren URL-encode del `:` como `%3A`
- El resolver NO valida que el DID document tenga `verificationMethod` — eso lo hace el verifier
- No hay rate limiting ni caché: cada request fetchea el did.json del host remoto
- CORS habilitado para todos los orígenes (`Access-Control-Allow-Origin: *`)
