# unq-cert-microsite

**Gateway web del sistema** — nginx como reverse proxy + SPA React. Es el punto de entrada único para los usuarios. Sirve la interfaz web, aplica autenticación y redirige a los servicios internos.

## Stack

- **nginx** como reverse proxy + servidor de archivos estáticos
- **React** SPA (build en `frontend/`, output en `dist/`)
- Autenticación via `auth_request` a `unq-cert-auth`
- HTTPS con certs self-signed desde `shared/certs/`

## Puerto

- **8007** (HTTPS) — único puerto expuesto al usuario final

## Arquitectura

```
Usuario → HTTPS :8007
    │
    nginx
    ├── /v1/auth/*              → proxy_pass a unq-cert-auth:8010
    ├── /v1/templates*          → proxy_pass a unq-cert-tools:8004
    ├── /v1/certificates/batch  → proxy_pass a unq-cert-tools:8004
    ├── /v1/certificates/issued* → proxy_pass a unq-cert-issuer:8005
    ├── /v1/transactions/*      → proxy_pass a unq-cert-issuer:8005
    ├── /verify*                → proxy_pass a unq-cert-verifier:8006
    ├── /v1/cert/*              → proxy_pass a unq-cert-verifier:8006
    ├── /v1/verify*             → proxy_pass a unq-cert-verifier:8006
    ├── /internal/auth/me       → auth_request → unq-cert-auth:8010
    └── /* (SPA fallback)       → sirve dist/index.html
```

- **nginx termina TLS**: certs desde `shared/certs/`
- **auth_request**: nginx valida la cookie JWT contra `unq-cert-auth` antes de servir rutas protegidas
- **SPA fallback**: cualquier ruta no coincidente sirve `dist/index.html` (para client-side routing de React)

## Endpoints públicos vs protegidos

| Ruta | Auth | Descripción |
|------|------|-------------|
| `/v1/auth/login` | No | Login |
| `/v1/auth/logout` | No | Logout |
| `/verify*` | No | Verificación pública (por QR) |
| `/v1/cert/*` | No | Obtención pública de certificados |
| `/v1/verify*` | No | API pública de verificación |
| `/v1/templates*` | Sí | Gestión de templates |
| `/v1/certificates/batch` | Sí | Emisión por lote |
| `/v1/certificates/issued*` | Sí | Gestión de certificados emitidos |
| `/v1/certificates/issued/by-uid/*` | No | Obtención pública de certificados por UID |
| `/v1/transactions/*` | No | Detalle público de transacciones |
| `/` (SPA) | Sí | Aplicación web (login si no autenticado) |

## Docker

```bash
docker compose build unq-cert-microsite
docker compose up unq-cert-microsite
```

- Base: `nginx:alpine` (multi-stage con build de React)
- Volúmenes: `shared/certs:/certs:ro`, `shared/did:/did-files:ro`
- Depende de: `unq-cert-tools`, `unq-cert-issuer`, `unq-cert-auth` (service_healthy)

## Seguridad

- En producción, exponer públicamente **solamente este servicio** (8007)
- Los endpoints de verificación pública (`/verify`, `/v1/cert/*`, `/v1/verify*`) quedan sin autenticación para permitir validación por QR
- Los servicios internos (8003-8006, 8010) no deben exponerse públicamente

## Notas

- No hay runtime de Node en producción — solo nginx sirviendo archivos estáticos
- El build de React se hace en el Dockerfile. Si cambiás el frontend, necesitás rebuild (`docker compose build unq-cert-microsite`)
- `nginx.conf` usa `resolver` para resolución DNS dinámica de upstreams
- `dist/` en el repo puede estar out of sync con `frontend/` — el Dockerfile rebuildea igual
