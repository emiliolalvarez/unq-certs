# unq-cert-microsite

**Frontend web application** for the stack. Serves a built React SPA, nginx reverse proxy with `auth_request` for authentication.

## Stack

- **nginx** as reverse proxy + static file server
- **React** SPA (pre-built in `frontend/`, output in `dist/`)
- Authentication via nginx `auth_request` to `unq-cert-auth`
- HTTPS with self-signed certs from `shared/certs/`

## Port / Entrypoint

- **Port**: 8007
- **Entrypoint**: nginx with `nginx.conf`
- **CMD**: `nginx -g 'daemon off;'`
- **No uvicorn or Node runtime** — just nginx serving static files + proxying

## Key Files

| File | Purpose |
|------|---------|
| `nginx.conf` | nginx configuration: HTTPS, reverse proxy to services, auth_request to auth |
| `Dockerfile` | Multi-stage: build frontend (node) + runtime (nginx) |
| `frontend/` | React source code (not deployed directly) |
| `dist/` | React build output, served by nginx as document root |
| `auth/` | Auth-related assets/helpers for the frontend |

## Architecture

```
Client HTTPS → nginx (8007)
  ├── /api/*              → proxy_pass to issuer/tools/verifier
  ├── /auth/*             → proxy_pass to unq-cert-auth
  ├── /internal/auth/me    → auth_request → unq-cert-auth (cookie validation)
  └── /* (SPA fallback)   → serves dist/index.html
```

- **nginx terminates TLS**: certs from `/certs/` (volume mount)
- **auth_request**: nginx validates JWT cookie against `unq-cert-auth` before serving protected routes
- **Proxy to services**: frontend React calls `/api/*`, nginx routes to internal services
- **SPA fallback**: any unmatched route serves `dist/index.html` (for client-side routing)

## Configuration

The microsite **does not read config.yml directly**. All configuration lives in `nginx.conf`:
- Upstream hosts for internal services (hardcoded to Docker names)
- Cert paths (hardcoded to `/certs/`)
- No env vars in docker-compose

### Compose volumes:
- `./shared/certs:/certs:ro` — TLS certs
- `./shared/did:/did-files:ro` — DID files for the resolver

## Dependencies

- **Depends on**: `unq-cert-tools`, `unq-cert-issuer`, `unq-cert-auth` (service_healthy)
- **Proxies to**: all Python services + auth

## Docker

- `Dockerfile` — multi-stage:
  - **Builder**: node image, npm install + build in `frontend/`
  - **Runtime**: nginx alpine, copies `dist/` and `nginx.conf`
- Base runtime: `nginx:alpine`
- EXPOSE: 8007

## Healthcheck

```bash
wget -q --no-check-certificate --spider https://127.0.0.1:8007/login
```

Interval: 30s, timeout 5s, start_period 10s, retries 3.

## Non-obvious

- No Node runtime in production — only nginx serving static files
- React build happens in the Dockerfile. Changing the frontend requires a rebuild
- `nginx.conf` uses a `resolver` directive for DNS resolution of upstreams (not hardcoded IPs)
- Certs are mounted from `shared/certs/` — same volume used by all other services
- `dist/` in the repo may be out of sync with `frontend/` — the Dockerfile rebuilds anyway
- API proxy routes use Docker service names (`unq-cert-issuer`, `unq-cert-tools`, etc.)
