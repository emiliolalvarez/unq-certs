# unq-did-resolver

**`did:web` resolver** compatible with Universal Resolver API. Converts DIDs to HTTPS URLs, fetches the DID document, with host remapping for Docker networking.

## Stack

- Node.js 18+, Express
- js-yaml (config.yml parsing)
- Native HTTPS (no reverse proxy)
- No additional framework

## Port / Entrypoint

- **Port**: 8080 (mapped to 8003 in docker-compose)
- **Entrypoint**: `src/index.js`
- **CMD**: `node src/index.js`

## Key Files

| File | Purpose |
|------|---------|
| `src/index.js` | Express server, routes, config. Single file (~180 loc) |
| `package.json` | Dependencies: express, js-yaml |
| `Dockerfile.did-resolver` | Multi-stage: npm install --omit=dev, copy src |

## Configuration

### config.yml `did_resolver` section:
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

### Env vars (only those still needed):
- `UNQ_CONFIG_PATH` — path to config.yml

## Endpoints

| Route | Description |
|-------|-------------|
| `GET /1.0/identifiers/:did` | Universal Resolver API. Resolves `did:web:...` to DID document |
| `GET /` | Simple healthcheck: "DID Web Resolver OK (HTTPS)" |

## Architecture / Decisions

- **YAML-first**: `readStackConfig()` from `UNQ_CONFIG_PATH` or `/config/config.yml`. No legacy env var fallbacks
- **Host remap**: `host_remap` as a `{from, to}` list to resolve public hosts to Docker names. E.g. `localhost:8007` → `unq-cert-microsite:8007`
- **Domain allowlist**: `allowed_domains` list. If empty, the resolver accepts any `did:web` (open resolver)
- **TLS**: `fetch_tls_reject_unauthorized: false` sets `NODE_TLS_REJECT_UNAUTHORIZED=0` for self-signed certs
- **Port detection**: Express decodes `%3A` → `:`. Code detects port if the first segment after the host is all digits (`localhost:8007`)
- **CORS**: enabled for all origins (`Access-Control-Allow-Origin: *`)

## Dependencies

- **Consumed by**: `unq-cert-verifier` (step s08 for DID resolution)
- **External**: express, js-yaml

## Testing

No formal tests. Manual validation:
```bash
node --check src/index.js
curl -k https://localhost:8003/1.0/identifiers/did:web:localhost%3A8007
```

## Docker

- `Dockerfile.did-resolver` — multi-stage (npm install + runtime)
- Base: `node:18-alpine`
- EXPOSE: 8080
- Volumes: `config.yml:ro`, `shared/certs:ro`

## Healthcheck

`GET /` → "DID Web Resolver OK (HTTPS)"

(No formal healthcheck in compose — container is lightweight and starts fast)

## Non-obvious

- `did:web:localhost:8007` with a port requires URL-encoding `:` as `%3A` in the request. Express decodes it automatically
- Host remap is essential for Docker: `localhost:8007` inside the container is the container itself, not the microsite
- The resolver does NOT validate that the DID document has `verificationMethod` — that's the verifier's responsibility (steps s09/s15)
- Response follows Universal Resolver format: `{@context, didResolutionMetadata, didDocument, didDocumentMetadata}`
- No rate limiting or caching — each request fetches did.json from the remote host
