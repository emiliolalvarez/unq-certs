# Tasks: Extract Email Service

## Review Workload Forecast

| Field | Value |
|-------|-------|
| Estimated changed lines | 1500–2000 |
| 400-line budget risk | High |
| Chained PRs recommended | Yes |
| Suggested split | PR 1 → PR 2 |
| Delivery strategy | ask-on-risk |
| Chain strategy | stacked-to-main (suggested) |

Decision needed before apply: Yes
Chained PRs recommended: Yes
Chain strategy: stacked-to-main
400-line budget risk: High

### Suggested Work Units

| Unit | Goal | Likely PR | Notes |
|------|------|-----------|-------|
| 1 | Create `unq-cert-email` service (all new files) + Dockerfile + compose + nginx + config + env + frontend API layer | PR 1 | Base: main. All new code, old code untouched. Parallel-safe. |
| 2 | Remove email code from auth (crypto, repo, routes, db) + issuer (mailer, crypto, repo, migrations, route) + update setup wizard | PR 2 | Base: main. Depends on PR 1 being deployed. Cleanup only. |

## Phase 1: Email Service Foundation

- [x] 1.1 Create `unq-cert-email/` scaffold: `pyproject.toml`, `Dockerfile`, `src/unq_cert_email/__init__.py`
- [x] 1.2 Create `config.py` with `EmailServiceSettings` (pydantic-settings + YAML `email:` section, prefix `UNQ_EMAIL_`)
- [x] 1.3 Create `db.py`: MySQL conn factory, `_ensure_email_settings_table()` (CREATE IF NOT EXISTS + column guard via INFORMATION_SCHEMA)
- [x] 1.4 Create `crypto.py`: `encrypt_password()` / `decrypt_password()` (Fernet + SHA-256, same as auth's existing implementation)
- [x] 1.5 Create `mailer.py`: `send_email(settings, command)` — generic SMTP sender with UTF-8 AUTH PLAIN and attachment support

## Phase 2: Email Service Core

- [x] 2.1 Create `routes.py`: `GET/PUT /v1/email/settings` (sync HTTP, validates EmailStr, empty password preserves existing)
- [x] 2.2 Create `consumer.py`: aio-pika consumer for `email_send` queue, calls mailer, ack/nack on success/failure
- [x] 2.3 Create `main.py`: FastAPI app with lifespan (init DB, connect RabbitMQ, start consumer), register routes
- [x] 2.4 Create tests: `test_crypto.py` (roundtrip + different-key), `test_mailer.py` (mocked smtplib, UTF-8, attachments)
- [x] 2.5 Create tests: `test_db.py` (mocked conn, get/upsert), `test_routes.py` (TestClient, mock publisher + db)

## Phase 3: Infrastructure Wiring

- [x] 3.1 Add `unq-cert-email` service to `docker-compose.yml` (env vars, volumes, depends_on mysql+rabbitmq, healthcheck)
- [x] 3.2 Add `location /v1/email/` block to `unq-cert-microsite/nginx.conf` (proxy_pass + auth_request)
- [x] 3.3 Add `email:` section to `config.yml` (smtp_host/port/use_tls/from_address/from_name)
- [x] 3.4 Add `UNQ_EMAIL_RABBITMQ_URL`, `UNQ_EMAIL_MYSQL_PASSWORD`, `UNQ_EMAIL_AUTH_SECRET` to `.env.sample`
- [x] 3.5 Create `unq-cert-microsite/frontend/src/api/email.ts` (EmailSettings interface, get/put/send API calls)

## Phase 4: Auth Cleanup

- [x] 4.1 Delete `unq-cert-auth/src/unq_cert_auth/email_credentials_crypto.py`
- [x] 4.2 Delete `EmailSettingsRepository` from auth's `repository.py` + remove `_create_email_settings_table()` from `db.py`
- [x] 4.3 Delete email settings endpoints from auth's `main.py`
- [x] 4.4 Remove email-related test files from `unq-cert-auth/tests/`

## Phase 5: Issuer Cleanup

- [x] 5.1 Delete `mailer.py`, `email_credentials_crypto.py`, `email_settings_repo.py` from issuer
- [x] 5.2 Remove migrations 0005/0006 from issuer's `db/migrations.py` + remove callable support
- [x] 5.3 Replace send-email logic in `microsite_routes.py`: build `EmailCommand`, call email service via `httpx.post()`
- [x] 5.4 Remove smtp_* fields, auth_secret, email YAML parsing from issuer's `config.py`

## Phase 6: Frontend + Wizard Integration

- [x] 6.1 Update `auth.ts` (remove email settings exports), `certificates.ts` (keep sendCertificateEmail — calls issuer endpoint, no change needed)
- [x] 6.2 Update `UsersPage.tsx` to import from `api/email.ts` for email settings; ActionIcons unchanged (still uses sendCertificateEmail from certificates.ts via issuer)
- [x] 6.3 Add `formEmail` section to `scripts/setup/main.go`: `formKind`, Config fields (SMTPHost/Port/UseTLS/FromAddress/FromName/User/Password), `buildFields()` entries
- [x] 6.4 Add template vars for `config.yml` in wizard's `allOutFiles()` (EMAIL_SMTP_HOST, EMAIL_SMTP_PORT, EMAIL_SMTP_USE_TLS, EMAIL_FROM_ADDRESS, EMAIL_FROM_NAME)
