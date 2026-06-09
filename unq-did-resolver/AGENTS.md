# unq-did-resolver

Resolvedor `did:web` compatible con formato Universal Resolver API. Convierte DIDs en URLs HTTPS, fetchea el DID document, con remap de host para Docker.

## Stack

- Node.js 18+, Express
- js-yaml (config.yml parsing)
- HTTPS nativo (sin reverse proxy)
- Sin framework adicional

## Puerto / Entrypoint

- **Port**: 8080 (mapeado a 8003 en docker-compose)
- **Entrypoint**: `src/index.js`
- **CMD**: `node src/index.js`

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `src/index.js` | Server Express, rutas, configuración. Todo en un archivo (~180 loc) |
| `package.json` | Dependencias: express, js-yaml |
| `Dockerfile.did-resolver` | Docker multi-stage: npm install --omit=dev, copia src |

## Configuración

### config.yml sección `did_resolver`:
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

### Env vars (solo las que siguen siendo necesarias):
- `UNQ_CONFIG_PATH` — ruta a config.yml

## Endpoints

| Ruta | Descripción |
|------|-------------|
| `GET /1.0/identifiers/:did` | Universal Resolver API. Resuelve `did:web:...` a DID document |
| `GET /` | Healthcheck simple: "DID Web Resolver OK (HTTPS)" |

## Arquitectura / Decisiones

- **YAML-first**: `readStackConfig()` desde `UNQ_CONFIG_PATH` o `/config/config.yml`. Sin fallbacks de env vars legacy
- **Host remap**: `host_remap` como lista `{from, to}` para resolver hosts públicos a nombres Docker. Ej: `localhost:8007` → `unq-cert-microsite:8007`
- **Domain allowlist**: `allowed_domains` lista. Si vacía, el resolver acepta cualquier `did:web` (open resolver)
- **TLS**: `fetch_tls_reject_unauthorized: false` setea `NODE_TLS_REJECT_UNAUTHORIZED=0` para self-signed certs
- **Port detection**: Express decodifica `%3A` → `:`. El código detecta puerto si el primer segmento tras el host son dígitos (`localhost:8007`)
- **CORS**: habilitado para cualquier origen (`Access-Control-Allow-Origin: *`)

## Dependencias

- **Consumido por**: `unq-cert-verifier` (step s08 para resolver DID)
- **External**: express, js-yaml

## Testing

No hay tests formales. Validación manual:
```bash
node --check src/index.js
curl -k https://localhost:8003/1.0/identifiers/did:web:localhost%3A8007
```

## Docker

- `Dockerfile.did-resolver` — multi-stage (npm install + runtime)
- Base: `node:18-alpine`
- EXPOSE: 8080
- Volúmenes: `config.yml:ro`, `shared/certs:ro`

## Healthcheck

`GET /` → "DID Web Resolver OK (HTTPS)"

(No hay healthcheck formal en compose — el container es liviano y arranca rápido)

## No-obvio

- `did:web:localhost:8007` con puerto requiere URL-encode del `:` → `%3A` en el request. Express lo decodifica automáticamente
- El remap de host es esencial para Docker: `localhost:8007` dentro del contenedor es el contenedor mismo, no el microsite
- El resolver NO verifica que el DID document tenga `verificationMethod` — eso es responsabilidad del verifier (step s09/s15)
- Respuesta sigue formato Universal Resolver: `{@context, didResolutionMetadata, didDocument, didDocumentMetadata}`
- Sin límite de rate ni cache — cada request fetchea el did.json del host remoto
