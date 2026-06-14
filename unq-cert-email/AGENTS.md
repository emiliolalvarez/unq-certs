# unq-cert-email

**SMTP account management and async email sending** for the system. CRUD for multiple sending accounts with Fernet-encrypted passwords, RabbitMQ consumer for reliable delivery with retries.

## Stack

- Python 3.11+, FastAPI, uvicorn (**HTTP, no TLS**)
- cryptography (Fernet) for password encryption
- aio-pika (async RabbitMQ consumer)
- pymysql (MySQL)
- Pydantic v2 + pydantic-settings
- `src/` layout, pyproject.toml hatchling
- No `requirements.lock` — dependencies resolved fresh at build time

## Port / Entrypoint

- **Port**: 8011 (HTTP — internal service, not exposed)
- **Entrypoint**: `unq_cert_email.main:app`
- **CMD**: `uvicorn unq_cert_email.main:app --host 0.0.0.0 --port 8011`
- **No HTTPS**: nginx terminates TLS and talks to email service over the internal Docker network

## Key Files

| File | Purpose |
|------|---------|
| `src/unq_cert_email/main.py` | App factory, lifespan (MySQL init, RabbitMQ consumer + publisher), `/health` |
| `src/unq_cert_email/config.py` | `EmailServiceSettings` via pydantic-settings + YAML (`mysql` section only) |
| `src/unq_cert_email/routes.py` | Full CRUD for sending accounts + `POST /v1/email/send` (publishes to queue) |
| `src/unq_cert_email/db.py` | `init_db` + `email_sending_accounts` CRUD helpers |
| `src/unq_cert_email/consumer.py` | `EmailConsumer` — async RabbitMQ consumer, resolves account at runtime, SMTP send |
| `src/unq_cert_email/mailer.py` | `send_email(settings, command)` — generic SMTP sender with UTF-8 AUTH PLAIN |
| `src/unq_cert_email/crypto.py` | `encrypt_password` / `decrypt_password` — Fernet with SHA-256 derived key |

## Configuration

### Env (prefix `UNQ_EMAIL_`):
- `UNQ_EMAIL_RABBITMQ_USER` — RabbitMQ username (default: `guest`)
- `UNQ_EMAIL_RABBITMQ_PASSWORD` — RabbitMQ password (default: `guest`)
- `UNQ_EMAIL_MYSQL_PASSWORD` — MySQL password
- `UNQ_EMAIL_AUTH_SECRET` — shared secret for Fernet key derivation (same as `UNQ_AUTH_SECRET`)
- `UNQ_EMAIL_RABBITMQ_URL` — (optional) full AMQP URL override, wins over host + user/password combo
- `UNQ_CONFIG_PATH` — path to config.yml

### YAML (config.yml):
- `mysql`: host, port, db, user (password via env)
- `rabbitmq.host`: RabbitMQ host:port (e.g. `unq-cert-rabbitmq:5672`). Combined with env credentials to build AMQP URL
- `rabbitmq.email_queue`: queue name for async sending (default: `email_send`)

**No SMTP defaults in config.** All SMTP settings (host, port, TLS, credentials, from address/name) are stored per-account in the DB.

## Routes

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Healthcheck |
| `GET` | `/v1/email/sending-accounts` | List all accounts |
| `POST` | `/v1/email/sending-accounts` | Create account (password encrypted) |
| `GET` | `/v1/email/sending-accounts/{id}` | Get account by ID |
| `PUT` | `/v1/email/sending-accounts/{id}` | Update account (password optional) |
| `DELETE` | `/v1/email/sending-accounts/{id}` | Delete account |
| `POST` | `/v1/email/sending-accounts/{id}/default` | Set account as default |
| `POST` | `/v1/email/send` | Enqueue email for async sending (returns 202) |

## Architecture / Decisions

- **CRUD with Fernet encryption**: passwords encrypted at rest using `cryptography.fernet.Fernet` with a SHA-256 derived key from `UNQ_AUTH_SECRET`. Password is NEVER returned in API responses (only `password_set: bool`)
- **Secrets never in queue payloads**: the RabbitMQ message carries only `sending_account_id`. The consumer resolves and decrypts the password at runtime using `UNQ_AUTH_SECRET`
- **Default fallback**: if no account has `is_default=true`, the first account sorted by ID serves as default. Accounts can be deleted freely without requiring a replacement default
- **Missing account on consumption**: if the referenced account is deleted between queue publish and consumption, the consumer raises `SendingAccountUnavailable` → message moves to `email_send_failed` immediately (no retry)
- **Retry logic**: up to 3 retries with `x-retry-count` header for transient failures (SMTP unreachable, timeout). Terminal failures and max-retries go to `email_send_failed`
- **HTTP-only**: intentional. nginx proxies `https://<domain>/v1/email/*` → `http://unq-cert-email:8011`
- **Shared auth_secret**: uses the same `UNQ_AUTH_SECRET` as `unq-cert-auth` for Fernet key derivation
- **No multi-stage Docker**: single-stage `pip install .` (like auth)

## Dependencies

- **Consumed by**: `unq-cert-microsite` (nginx proxy + frontend API calls)
- **External**: fastapi, uvicorn, pydantic, pymysql, cryptography, aio-pika, PyYAML, email-validator

## Testing

22 tests (pytest + httpx). Mock DB via `make_mock_conn` / `make_conn_factory`, mock publisher, mocked `smtplib` — no MySQL, RabbitMQ, or SMTP needed.

| Component | Tests |
|-----------|-------|
| Config (YAML + env) | 1 |
| Crypto (roundtrip, different-key) | 2 |
| DB (table creation, CRUD, default fallback, delete) | 5 |
| Mailer (plain text, attachments) | 2 |
| Routes (account CRUD, send with/without account ID, 503) | 9 |
| Consumer (selected account, default fallback, deleted account) | 3 |

Run:
```bash
docker run --rm -v "$PWD/unq-cert-email:/app" -w /app python:3.11-slim bash -c \
  "pip install -e '.[dev]' -q && python -m pytest tests/ -v"
```

## Docker

- `Dockerfile` — single-stage (no multi-stage)
- Base: `python:3.11-slim-bookworm`
- Volumes: `config.yml:ro`
- No external port mapping in compose (internal network only)

## Healthcheck

`GET /health` → `{"status": "ok"}`

## Non-obvious

- Env prefix is `UNQ_EMAIL_`. The `UNQ_AUTH_SECRET` var is mapped via compose to `UNQ_EMAIL_AUTH_SECRET`
- RabbitMQ URL is NOT hardcoded. It's built from `rabbitmq.host` (YAML) + `UNQ_EMAIL_RABBITMQ_USER`/`_PASSWORD` (env). Can be overridden entirely with `UNQ_EMAIL_RABBITMQ_URL`
- Falls back to `RABBITMQ_USER`/`RABBITMQ_PASSWORD` env vars if `UNQ_EMAIL_RABBITMQ_USER`/`_PASSWORD` are not set (for shared env setups)
- No `email:` section in config.yml — the email service reads `mysql:` section for DB connection and `rabbitmq.email_queue` for the queue name
- The queue name is `email_send`; failed messages go to `email_send_failed` (auto-derived)
- Default account fallback to first-created account happens in `get_default_sending_account()` DB helper, not in the route layer
- Consumers use `asyncio.to_thread()` for `send_email()` — SMTP is synchronous
- `SendingAccountUnavailable` is NOT retried (terminal error — account was deleted)
- Tests use `make_mock_conn(fetchone_result)` pattern for per-test mock control
