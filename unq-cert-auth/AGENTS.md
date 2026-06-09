# unq-cert-auth

**Authentication and authorization** for the microsite panel. Login, JWT session in cookie, user CRUD, admin bootstrap.

## Stack

- Python 3.11+, FastAPI, uvicorn (**HTTP, no TLS**)
- PyJWT (HS256), passlib[bcrypt] + bcrypt
- pymysql (MySQL)
- Pydantic v2 + pydantic-settings
- `src/` layout, pyproject.toml hatchling

## Port / Entrypoint

- **Port**: 8010 (HTTP — internal service, not exposed)
- **Entrypoint**: `unq_cert_auth.main:app`
- **CMD**: `uvicorn unq_cert_auth.main:app --host 0.0.0.0 --port 8010`
- **No HTTPS**: nginx terminates TLS and talks to auth over the internal Docker network

## Key Files

| File | Purpose |
|------|---------|
| `src/unq_cert_auth/main.py` | FastAPI app with all routes (`/v1/auth/*`, `/health`). JWT issue/decode, cookie management. DI via `request.app.state` |
| `src/unq_cert_auth/config.py` | `AuthSettings` via pydantic-settings + YAML (`auth` and `mysql` sections) |
| `src/unq_cert_auth/db.py` | MySQL connection factory + `init_db()`. Creates `users` table via `CREATE TABLE IF NOT EXISTS` |
| `src/unq_cert_auth/repository.py` | `UserRepository`: find_by_username, find_by_id, list_all, create, delete, update_password |
| `src/unq_cert_auth/bootstrap_admin.py` | CLI script for initial admin creation: `python -m unq_cert_auth.bootstrap_admin --username admin` |

## Configuration

### config.yml:
- `auth`: host, port
- `mysql`: host, port, db, user (password via env — secret)

### Env (prefix `UNQ_MICROSITE_AUTH_`):
- `UNQ_MICROSITE_AUTH_MYSQL_PASSWORD` — mapped from `${MYSQL_PASSWORD}` in compose
- `UNQ_MICROSITE_AUTH_AUTH_SECRET` — mapped from `${UNQ_AUTH_SECRET}`
- `UNQ_CONFIG_PATH` — path to config.yml

## Architecture / Decisions

- **HTTP-only**: intentional. nginx `auth_request` talks to auth over internal network
- **JWT in httponly cookie** (`unq_session`): `secure=True, samesite=lax`, 12h TTL. Payload: sub, username, is_admin
- **Consumed via nginx `auth_request`**: microsite nginx proxies `/internal/auth/me` → `http://unq-cert-auth:8010/v1/auth/me`
- **First-user-is-admin**: if no users exist, the first signup is automatically admin (no auth required). Admin auth enforced afterwards
- **Self-or-admin password**: admins can change any password; non-admins only their own
- **No multi-stage Docker**: single-stage `pip install .` (unlike other services)
- **No `requirements.lock`**: dependencies resolved fresh at build time

## Dependencies

- **Consumed by**: `unq-cert-microsite` (nginx auth_request)
- **External**: fastapi, uvicorn, pydantic, pymysql, cryptography, passlib[bcrypt], bcrypt, PyJWT, PyYAML

## Testing

35 tests (pytest + httpx). Mock DB via `FakeCursor`/`FakeConn` — no MySQL needed.

| Component | Tests |
|-----------|-------|
| Config (YAML + env) | 4 |
| JWT (issue, decode, expired, malformed) | 5 |
| Guards (`require_auth`, `require_admin`) | 3 |
| Login / Logout | 4 |
| `/v1/auth/me` | 3 |
| User CRUD | 16 |

Run: `pip install -e '.[dev]' && python -m pytest tests/ -v`

## Docker

- `Dockerfile` — single-stage (no multi-stage)
- Base: `python:3.11-slim-bookworm`
- Volumes: `config.yml:ro`
- No external port mapping in compose (internal network only)

## Healthcheck

`GET /health` → `{"status": "ok"}`

```bash
python -c "import urllib.request; urllib.request.urlopen('http://localhost:8010/health')"
```

## Non-obvious

- Env prefix is `UNQ_MICROSITE_AUTH_`, not `UNQ_AUTH_`. The `UNQ_AUTH_SECRET` var is mapped via compose
- Admin bootstrap CLI: `docker compose run --rm --build unq-cert-auth python -m unq_cert_auth.bootstrap_admin --username admin`. Prompts securely for password if omitted
- `DELETE /v1/auth/users/{id}` rejects self-deletion (400)
- The `users` table is auto-created on startup. No migrations
- Tests use `FakeCursor.fetchone_results` queue for sequential mock calls (e.g. find_by_username → None, find_by_id → row)
