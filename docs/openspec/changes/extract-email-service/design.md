# Design: Extract Email Service

## Technical Approach

Extract the SMTP settings management and email sending logic from `unq-cert-auth` and `unq-cert-issuer` into a new `unq-cert-email` service. The new service:
- Owns the `email_settings` table exclusively
- Exposes `GET/PUT /v1/email/settings` (sync HTTP, admin-only)
- Exposes `POST /v1/email/send` which validates and publishes to RabbitMQ (returns 202)
- Has an async consumer that reads the queue and sends via SMTP
- Knows nothing about certificates — receives generic `EmailCommand` objects

The issuer keeps the email assembly logic (recipient name, degree name, verify URL, PDF) and calls the email service via HTTP with a fully-built EmailCommand. The email service handles delivery reliability via the queue.

## Architecture Decisions

| Option | Tradeoffs | Decision |
|--------|-----------|----------|
| **Send protocol**: sync HTTP vs message queue | Queue adds resilience: if SMTP is down the message stays queued and retries. Sync HTTP would return 502 to the user. The admin doesn't need a synchronous response for sending — 202 Accepted is sufficient. | **Message queue** (RabbitMQ, same instance used by tools/issuer) |
| **Settings protocol**: sync vs queue | Admin needs immediate feedback that settings were saved. No benefit from async. | Sync HTTP |
| **Who publishes to queue**: issuer vs email service | If issuer publishes directly, the email service doesn't need an HTTP endpoint for sending. But the email service is the natural owner of queue management and retry. | Email service receives HTTP request and publishes internally |
| **Internal comms**: HTTP vs HTTPS | HTTP is simpler on Docker network. Email service follows auth's pattern (HTTP-only). | HTTP (uvicorn no SSL) |
| **Crypto location**: central lib vs inline | Inline avoids a shared package dependency. 18 lines, stable algorithm (Fernet + SHA-256). | Inline in `unq-cert-email` |
| **Table ownership**: email service vs shared | Email service is the sole owner. Adopts existing table without drops. Auth stops creating it. | Email service runs `CREATE TABLE IF NOT EXISTS` + column guard |
| **Email assembly location**: email service vs issuer | Issuer has access to cert data (body JSON, PDF paths). Email service should not know about certificates. | Issuer assembles EmailCommand, calls email service |

## Data Flow

### Settings (sync HTTP)

```
Admin browser → PUT /v1/email/settings (via nginx auth_request)
  → crypto.encrypt_password(password, auth_secret)
  → db.upsert(smtp_user, encrypted_token)  ← MySQL email_settings
  ← {smtp_user, smtp_password_set: true}
```

### Send email (async via queue)

```
Admin browser → POST /v1/microsite/certificates/{id}/send-email
  → Issuer assembles EmailCommand:
      to, subject, body, [PDF attachment base64]
  → POST http://unq-cert-email:8011/v1/email/send (internal Docker)
      → Email service validates + publishes to RabbitMQ queue `email_send`
      ← 202 Accepted
  ← forwarded to browser

  ── RabbitMQ consumer (same service) ──
  aio-pika consumer → reads email_send queue
    → db.get_smtp_credentials_override()
    → crypto.decrypt_password(encrypted, auth_secret)
    → settings.model_copy(update={smtp_user, smtp_password, smtp_from_address})
    → mailer.send_email(settings, command)
    → if OK: ack message
    → if SMTP fails: nack/reject → RabbitMQ retries
```

### Config path

```
Email service:
  → config.yml `email:` section: smtp_host, smtp_port, smtp_use_tls, from_address, from_name
  → env UNQ_EMAIL_MYSQL_PASSWORD, UNQ_EMAIL_AUTH_SECRET
  → env UNQ_EMAIL_SMTP_USER, UNQ_EMAIL_SMTP_PASSWORD (default credentials)
  → env UNQ_EMAIL_RABBITMQ_URL (AMQP URL, shared with tools/issuer)
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `unq-cert-email/pyproject.toml` | Create | hatchling, deps: fastapi, pydantic, pymysql, cryptography, PyYAML, pydantic-settings, email-validator, aio-pika |
| `unq-cert-email/Dockerfile` | Create | Multi-stage (like issuer): builder + runtime. python:3.11-slim-bookworm |
| `unq-cert-email/src/unq_cert_email/__init__.py` | Create | Empty |
| `unq-cert-email/src/unq_cert_email/main.py` | Create | FastAPI app, lifespan (init_db, connect RabbitMQ, start consumer), register routes |
| `unq-cert-email/src/unq_cert_email/config.py` | Create | `EmailServiceSettings` — pydantic-settings + YAML `email:` section, env prefix `UNQ_EMAIL_` |
| `unq-cert-email/src/unq_cert_email/db.py` | Create | conn factory + `_ensure_email_settings_table()` + `get_smtp_credentials_override()` + `upsert_email_settings()` |
| `unq-cert-email/src/unq_cert_email/crypto.py` | Create | `encrypt_password` / `decrypt_password` (Fernet + SHA-256, único lugar en el stack) |
| `unq-cert-email/src/unq_cert_email/mailer.py` | Create | `send_email(settings, command)` — generic SMTP sender with UTF-8 AUTH PLAIN |
| `unq-cert-email/src/unq_cert_email/routes.py` | Create | GET/PUT `/v1/email/settings`, POST `/v1/email/send` (publishes to queue) |
| `unq-cert-email/src/unq_cert_email/consumer.py` | Create | aio-pika consumer: escucha `email_send`, llama mailer, ack/nack |
| `unq-cert-email/tests/conftest.py` | Create | Fixtures for mocked db, mocked smtplib, test app |
| `unq-cert-email/tests/test_crypto.py` | Create | Roundtrip + different-key tests |
| `unq-cert-email/tests/test_mailer.py` | Create | Mock smtplib, test UTF-8 AUTH PLAIN, attachment encoding |
| `unq-cert-email/tests/test_routes.py` | Create | TestClient for GET/PUT settings, POST send (mock publisher) |
| `unq-cert-email/tests/test_db.py` | Create | Mock conn factory, test get/upsert |
| `unq-cert-microsite/nginx.conf` | Modify | Add `location /v1/email/` block (proxy_pass to unq-cert-email:8011) |
| `docker-compose.yml` | Modify | Add `unq-cert-email` service with env vars, volumes, depends_on |
| `.env.sample` | Modify | Add UNQ_EMAIL_RABBITMQ_URL, UNQ_EMAIL_MYSQL_PASSWORD |
| `config.yml` | Modify | Add `email:` section (already in template) |
| `unq-cert-auth/src/unq_cert_auth/main.py` | Modify | Delete email settings endpoints |
| `unq-cert-auth/src/unq_cert_auth/repository.py` | Modify | Delete EmailSettingsRepository |
| `unq-cert-auth/src/unq_cert_auth/db.py` | Modify | Delete `_create_email_settings_table()` |
| `unq-cert-auth/src/unq_cert_auth/email_credentials_crypto.py` | Delete | Replaced by email service |
| `unq-cert-auth/tests/...` | Delete | 3 email test files |
| `unq-cert-issuer/src/unq_cert_issuer/mailer.py` | Delete | Replaced by email service |
| `unq-cert-issuer/src/unq_cert_issuer/email_credentials_crypto.py` | Delete | No longer needed |
| `unq-cert-issuer/src/unq_cert_issuer/email_settings_repo.py` | Delete | No longer needed |
| `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py` | Modify | Replace send-email logic: build EmailCommand, call email service via httpx |
| `unq-cert-issuer/src/unq_cert_issuer/config.py` | Modify | Remove smtp_* fields, auth_secret, email YAML parsing |
| `unq-cert-issuer/src/unq_cert_issuer/db/migrations.py` | Modify | Remove `_add_smtp_credentials_columns`, migrations 0005/0006, callable support |
| `unq-cert-microsite/frontend/src/api/email.ts` | Create | EmailSettings interface + API calls |
| `unq-cert-microsite/frontend/src/api/auth.ts` | Modify | Remove email settings exports |
| `unq-cert-microsite/frontend/src/api/certificates.ts` | Modify | Remove sendCertificateEmail |
| `unq-cert-microsite/frontend/src/pages/UsersPage.tsx` | Modify | Import from api/email.ts |
| `unq-cert-microsite/frontend/src/components/ActionIcons.tsx` | Modify | Import from api/email.ts |
| `scripts/setup/main.go` | Modify | New Config fields, formEmail, template vars |

## Interfaces / Contracts

```python
# ── Request/Response models ──
class UpdateEmailSettingsRequest(BaseModel):
    smtp_user: EmailStr
    smtp_password: str = ""

class EmailSettingsView(BaseModel):
    smtp_user: str | None
    smtp_password_set: bool

class Attachment(BaseModel):
    filename: str
    content_base64: str
    mime_type: str = "application/pdf"

class SendEmailRequest(BaseModel):
    to: EmailStr
    subject: str
    body: str
    attachments: list[Attachment] = []

class SendEmailResponse(BaseModel):
    status: str            # "queued"
    sent_to: str

# ── EmailCommand (internal to email service) ──
@dataclass
class EmailCommand:
    to: str
    subject: str
    body: str
    attachments: list[Attachment]

# ── Settings models ──
@dataclass
class EmailSettingsRow:
    smtp_user: str | None
    smtp_password_encrypted: str | None
```

## Migration Strategy

1. Email service runs `CREATE TABLE IF NOT EXISTS email_settings` + column guard (idempotent)
2. Auth removes its table creation — email service is now sole owner
3. Existing encrypted tokens remain valid (same algorithm + secret)
4. Issuer removes migrations 0005/0006 (already ran in prod)
5. Config.yml `email:` section is read ONLY by email service now
6. Issuer config stops reading email: section

## Rollback Strategy

1. Revert nginx.conf — remove /v1/email/ location
2. Restore issuer's deleted files, remove httpx call
3. Restore auth's deleted files
4. Revert frontend imports
5. Deploy previous images for auth, issuer, microsite
6. Stop unq-cert-email service
7. Verify email_settings table untouched

## Testing Strategy

| Layer | What | How |
|-------|------|-----|
| Unit — crypto | encrypt/decrypt roundtrip, different key | Plain pytest |
| Unit — mailer | send_email with mocked smtplib, UTF-8, attachments | `patch("smtplib.SMTP")` |
| Unit — db | get/upsert with mocked conn | FakeCursor pattern |
| Integration — routes | TestClient for all 3 endpoints | FastAPI TestClient, mock publisher + db |
| Unit — issuer | Mock httpx call to email service | `patch("httpx.Client.post")` |
| Unit — consumer | aio-pika mock, verify ack/nack on success/failure | `patch("aio-pika")` |
