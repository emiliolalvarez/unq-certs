# unq-cert-auth

Autenticación y autorización para el panel del microsite. Login, JWT en cookie, CRUD de usuarios, bootstrap de admin.

## Stack

- Python 3.11+, FastAPI, uvicorn (**HTTP, sin TLS**)
- PyJWT (HS256), passlib[bcrypt] + bcrypt
- pymysql (MySQL)
- Pydantic v2 + pydantic-settings
- `src/` layout, pyproject.toml hatchling

## Puerto / Entrypoint

- **Port**: 8010 (HTTP — servicio interno, no expuesto)
- **Entrypoint**: `unq_cert_auth.main:app`
- **CMD**: `uvicorn unq_cert_auth.main:app --host 0.0.0.0 --port 8010`
- **Sin HTTPS**: nginx termina TLS y habla con auth por red interna Docker

## Archivos clave

| Archivo | Propósito |
|---------|-----------|
| `src/unq_cert_auth/main.py` | App FastAPI con todas las rutas (`/v1/auth/*`, `/health`). JWT issue/decode, cookie management. DI via `request.app.state` |
| `src/unq_cert_auth/config.py` | `AuthSettings` vía pydantic-settings + YAML (secciones `auth` y `mysql`) |
| `src/unq_cert_auth/db.py` | MySQL connection factory + `init_db()`. Crea tabla `users` via `CREATE TABLE IF NOT EXISTS` |
| `src/unq_cert_auth/repository.py` | `UserRepository`: find_by_username, find_by_id, list_all, create, delete, update_password |
| `src/unq_cert_auth/bootstrap_admin.py` | CLI script para crear admin inicial: `python -m unq_cert_auth.bootstrap_admin --username admin` |

## Configuración

### config.yml:
- `auth`: host, port
- `mysql`: host, port, db, user (password via env — secreto)

### Env (prefijo `UNQ_MICROSITE_AUTH_`):
- `UNQ_MICROSITE_AUTH_MYSQL_PASSWORD` — mapeado desde `${MYSQL_PASSWORD}` en compose
- `UNQ_MICROSITE_AUTH_AUTH_SECRET` — mapeado desde `${UNQ_AUTH_SECRET}`
- `UNQ_CONFIG_PATH` — ruta a config.yml

## Arquitectura / Decisiones

- **HTTP-only**: intencional. nginx `auth_request` habla con auth por red interna
- **JWT en cookie httponly** (`unq_session`): `secure=True, samesite=lax`, TTL 12h. Payload: sub, username, is_admin
- **Consumido por nginx `auth_request`**: microsite nginx proxy `/internal/auth/me` → `http://unq-cert-auth:8010/v1/auth/me`
- **First-user-is-admin**: si no hay usuarios, el primer signup es admin sin auth. Después se exige admin
- **Self-or-admin password**: admins cambian cualquier password; no-admins solo el propio
- **Sin multi-stage Docker**: single-stage `pip install .` (difier de los otros servicios)
- **Sin `requirements.lock`**: dependencias se resuelven frescas en build

## Dependencias

- **Consumido por**: `unq-cert-microsite` (nginx auth_request)
- **External**: fastapi, uvicorn, pydantic, pymysql, cryptography, passlib[bcrypt], bcrypt, PyJWT, PyYAML

## Testing

⚠️ **No hay tests.** Este es el único servicio sin directorio `tests/`.

## Docker

- `Dockerfile` — single-stage (no multi-stage)
- Base: `python:3.11-slim-bookworm`
- Volúmenes: `config.yml:ro`
- Sin port mapping externo en compose (solo red interna)

## Healthcheck

`GET /health` → `{"status": "ok"}`

```bash
python -c "import urllib.request; urllib.request.urlopen('http://localhost:8010/health')"
```

## No-obvio

- Prefijo env es `UNQ_MICROSITE_AUTH_`, no `UNQ_AUTH_`. La var `UNQ_AUTH_SECRET` se mapea via compose
- Bootstrap admin CLI: `docker compose run --rm --build unq-cert-auth python -m unq_cert_auth.bootstrap_admin --username admin`. Pide password segura si se omite
- DELETE /v1/auth/users/{id} rechaza self-deletion (400)
- La tabla `users` se auto-crea en startup. No hay migrations
- Sin tests — si se agregan, seguir convención del proyecto: pytest-asyncio, conftest.py
