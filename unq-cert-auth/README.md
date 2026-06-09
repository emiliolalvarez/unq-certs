# unq-cert-auth

Servicio de **autenticación y autorización** para el panel del microsite. Login con JWT en cookie, CRUD de usuarios, y bootstrap del primer administrador.

## Stack

- Python 3.11+ · FastAPI · uvicorn (**HTTP, sin TLS** — es interno)
- PyJWT (HS256), passlib[bcrypt] + bcrypt
- pymysql (MySQL)
- Pydantic v2 + pydantic-settings · `src/` layout, `pyproject.toml` hatchling

## Endpoints

| Ruta | Descripción |
|------|-------------|
| `POST /v1/auth/login` | Inicia sesión, setea cookie `unq_session` |
| `POST /v1/auth/logout` | Cierra sesión, elimina cookie |
| `GET /v1/auth/me` | Devuelve usuario actual (usado por nginx `auth_request`) |
| `GET /v1/auth/users` | Lista usuarios (admin) |
| `POST /v1/auth/users` | Crea usuario (admin, excepto el primer bootstrap) |
| `DELETE /v1/auth/users/{id}` | Elimina usuario (admin, no permite auto-eliminación) |
| `PATCH /v1/auth/users/{id}/password` | Cambia password (self-or-admin) |
| `GET /health` | Healthcheck |

## Arquitectura

El servicio corre en **HTTP plano** (sin TLS) porque nginx termina el SSL y se comunica con auth por la red interna de Docker.

nginx (`unq-cert-microsite`) usa `auth_request` para validar sesiones: cada request a rutas protegidas dispara un subrequest interno a `http://unq-cert-auth:8010/v1/auth/me`. Si la cookie es válida, nginx sirve el contenido; si no, redirige al login.

### Sesión JWT

- Cookie: `unq_session` (httponly, secure, samesite=lax)
- TTL: 12 horas
- Payload: `sub` (user id), `username`, `is_admin`
- Firma: HS256 con `UNQ_AUTH_SECRET`

## Bootstrap del primer admin

Cuando no hay usuarios en la base de datos, el primer registro se crea automáticamente como administrador (sin requerir autenticación). Para crear el admin inicial:

```bash
docker compose run --rm --build unq-cert-auth \
  python -m unq_cert_auth.bootstrap_admin --username admin
```

El comando pedirá la password de forma segura si se omite el flag `--password`.

## Configuración

### config.yml:
- `auth`: host, port
- `mysql`: host, port, db, user

### Variables de entorno (prefijo `UNQ_MICROSITE_AUTH_`):
- `UNQ_MICROSITE_AUTH_MYSQL_PASSWORD` — password MySQL (desde `${MYSQL_PASSWORD}`)
- `UNQ_MICROSITE_AUTH_AUTH_SECRET` — secreto JWT (desde `${UNQ_AUTH_SECRET}`)
- `UNQ_CONFIG_PATH` — ruta a config.yml

⚠️ El prefijo es `UNQ_MICROSITE_AUTH_`, no `UNQ_AUTH_`. La variable `UNQ_AUTH_SECRET` se mapea en docker-compose.

## Tests

35 tests con `pytest` + `httpx`. Cubren:

| Componente | Tests |
|-----------|-------|
| Config (YAML + env) | 4 |
| JWT (issue, decode, expired, malformed) | 5 |
| Guards (require_auth, require_admin) | 3 |
| Login / Logout | 4 |
| /me (autenticado, no auth, usuario borrado) | 3 |
| CRUD usuarios (crear, listar, eliminar, cambiar password) | 16 |

La base de datos se mockea con `FakeCursor`/`FakeConn` — no necesita MySQL para correr.

```bash
# Desde la raíz del repo:
docker run --rm -v "$PWD/unq-cert-auth:/app" -w /app python:3.11-slim \
  bash -c "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

## Docker

```bash
docker compose build unq-cert-auth
docker compose up unq-cert-auth
```

- Puerto: 8010 (HTTP, sin exponer externamente)
- Base: `python:3.11-slim-bookworm` (single-stage, no multi-stage)
- Volúmenes: `config.yml:ro`
- Depende de: `unq-cert-mysql`
- Healthcheck: `GET /health`

## Notas

- La tabla `users` se crea automáticamente en el startup (`CREATE TABLE IF NOT EXISTS`)
- No hay migraciones de base de datos
- No permite eliminarse a uno mismo (`DELETE /v1/auth/users/{id}` → 400)
- Es el único servicio con single-stage Docker (sin builder/runtime separados)
- No tiene `requirements.lock` — las dependencias se resuelven frescas en cada build
