# unq-cert-microsite

Frontend web del stack. Sirve una SPA React buildeda, proxy reverso nginx con `auth_request` para autenticación.

## Stack

- **nginx** como reverse proxy + static file server
- **React** SPA (build previo en `frontend/`, output en `dist/`)
- Autenticación via nginx `auth_request` a `unq-cert-auth`
- HTTPS con certs self-signed desde `shared/certs/`

## Puerto / Entrypoint

- **Port**: 8007
- **Entrypoint**: nginx con `nginx.conf`
- **CMD**: `nginx -g 'daemon off;'`
- **Sin uvicorn ni Node runtime** — solo nginx sirviendo archivos estáticos + proxy

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `nginx.conf` | Configuración nginx: HTTPS, reverse proxy a servicios, auth_request a auth |
| `Dockerfile` | Docker multi-stage: build frontend (node) + runtime (nginx) |
| `frontend/` | Código fuente React (no se deploya directamente) |
| `dist/` | Build output de React, servido por nginx como raíz |
| `auth/` | Posibles assets/helpers de auth para el frontend |

## Arquitectura

```
Cliente HTTPS → nginx (8007)
  ├── /api/*              → proxy_pass a issuer/tools/verifier
  ├── /auth/*             → proxy_pass a unq-cert-auth
  ├── /internal/auth/me    → auth_request → unq-cert-auth (valida cookie)
  └── /* (SPA fallback)   → sirve dist/index.html
```

- **nginx termina TLS**: certs desde `/certs/` (montados como volumen)
- **auth_request**: nginx verifica la cookie JWT contra `unq-cert-auth` antes de servir rutas protegidas
- **Proxy a servicios**: el frontend React llama a `/api/*`, nginx redirige a los servicios internos
- **SPA fallback**: cualquier ruta no encontrada sirve `dist/index.html` (para client-side routing)

## Configuración

El microsite **no lee config.yml directamente**. Toda la configuración está en `nginx.conf`:
- Hosts de upstream a servicios internos (hardcodeados a nombres Docker)
- Paths de certs (hardcodeados a `/certs/`)
- No tiene env vars en compose

### Volúmenes en compose:
- `./shared/certs:/certs:ro` — certs TLS
- `./shared/did:/did-files:ro` — archivos DID para el resolver

## Dependencias

- **Depende de**: `unq-cert-tools`, `unq-cert-issuer`, `unq-cert-auth` (service_healthy)
- **Proxy hacia**: todos los servicios Python + auth

## Docker

- `Dockerfile` — multi-stage:
  - **Builder**: node image, npm install + build en `frontend/`
  - **Runtime**: nginx alpine, copia `dist/` y `nginx.conf`
- Base runtime: `nginx:alpine`
- EXPOSE: 8007

## Healthcheck

```bash
wget -q --no-check-certificate --spider https://127.0.0.1:8007/login
```

Interval: 30s, timeout 5s, start_period 10s, retries 3.

## No-obvio

- No hay runtime de Node en producción — solo nginx sirviendo static files
- El build de React se hace en el Dockerfile. Si cambiás el frontend, necesitás rebuild
- `nginx.conf` usa `resolver` para resolución DNS de upstreams (no IPs hardcodeadas)
- Los certs se montan desde `shared/certs/` — mismo volumen que usan los otros servicios
- `dist/` en el repo puede estar out of sync con `frontend/` — el Dockerfile rebuild de todas formas
- Las rutas de API proxy hacia los servicios usan nombres Docker (`unq-cert-issuer`, `unq-cert-tools`, etc.)
