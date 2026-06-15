# Proposal: Extract unq-cert-email service

## Intent

Consolidate all email logic (SMTP settings, Fernet crypto, sending) into a dedicated microservice — removing duplicated code between auth and issuer, and establishing a single owner for the `email_settings` table.

## Scope

### In Scope
- New `unq-cert-email` service: Python FastAPI, HTTPS, port 8011
- `GET/PUT /v1/email/settings` (from auth) + `POST /v1/email/send` (from issuer)
- Fernet crypto (`UNQ_AUTH_SECRET`) unified in one place
- `nginx.conf`: location `/v1/email/` → `https://unq-cert-email:8011`
- Dockerfile, docker-compose service, healthcheck
- Frontend: API URLs → `/v1/email/settings` and `/v1/email/send`
- Issuer: delete `mailer.py`, `email_credentials_crypto.py`, `email_settings_repo.py`, migrations 0005/0006, send-email route
- Auth: delete `email_credentials_crypto.py`, `EmailSettingsRepository`, email settings endpoints, `_create_email_settings_table()`
- `config.yml`: add `email:` section; `docker-compose.yml`/`.env.sample`: add `UNQ_EMAIL_*` vars
- `scripts/setup/main.go`: add `formEmail` section with SMTP host/port/TLS/from/credentials prompts, + template vars for `.env` and `config.yml`

### Out of Scope
- Email send logs / history (tabla email_logs)
- Template engine for bodies
- Changes to cert-tools, verifier, or auth model

## Capabilities

### New Capabilities
- `email-service`: SMTP settings management (GET/PUT) with Fernet crypto, and email sending (POST) via `EmailCommand` object.

### Modified Capabilities
None — pure extraction, no spec-level behavior change.

## Approach

1. Create `unq-cert-email/` (src/ layout, pyproject.toml, Dockerfile). Port 8011 HTTPS.
2. Port auth's `EmailSettingsRepository` + crypto + both settings endpoints to new service.
3. Port issuer's `mailer.py` + send-email endpoint — adapt to accept `EmailCommand` (to, subject, body, attachments).
4. Wire nginx: `location /v1/email/ { proxy_pass https://unq-cert-email:8011; proxy_ssl_verify off; auth_request /internal/auth/me; }`
5. Update frontend: `certificates.ts` → `/v1/email/send`; settings UI → `/v1/email/settings`.
6. Strip email code from auth (crypto, repo, routes, `_create_email_settings_table`).
7. Strip email code from issuer (mailer, crypto, repo, migrations 0005/0006, send-email route).
8. Add `email:` section to `config.yml` (smtp_host/port/use_tls/from_address/from_name). Wire env in compose.
9. Email service adopts `email_settings` table via `CREATE TABLE IF NOT EXISTS` + `ALTER` (same logic as auth today). Issuer's migration 0005/0006 removed — they exist in DB already.
10. **Setup wizard**: add `formEmail` section, Config fields, template vars.

## Affected Areas

| Area | Action | Description |
|------|--------|-------------|
| `unq-cert-email/` | **Create** | New service: `src/unq_cert_email/`, Dockerfile, pyproject.toml |
| `unq-cert-issuer/src/...` | **Delete** | `mailer.py`, `email_credentials_crypto.py`, `email_settings_repo.py`, `db/migrations.py` 0005/0006, send-email route in `microsite_routes.py` |
| `unq-cert-auth/src/...` | **Delete** | `email_credentials_crypto.py`, `EmailSettingsRepository` in `repository.py`, settings endpoints in `main.py`, `_create_email_settings_table()` in `db.py` |
| `unq-cert-microsite/nginx.conf` | **Modify** | Add `location /v1/email/` block |
| `unq-cert-microsite/frontend/src/api/certificates.ts` | **Modify** | URL from `/certificates/{id}/send-email` → `/v1/email/send` |
| `docker-compose.yml` | **Modify** | Add `unq-cert-email` service, env vars |
| `config.yml` | **Modify** | Add `email:` section (already in template) |
| `.env.sample` | **Modify** | Add `UNQ_EMAIL_MYSQL_PASSWORD`, `UNQ_EMAIL_AUTH_SECRET` |
| `scripts/setup/main.go` | **Modify** | New `formEmail` + `Config` SMTP fields + template vars |

### Wizard: cambios en `scripts/setup/main.go`

El wizard ya tiene las templates (`config.yml.template` y `.env.template`) con placeholders SMTP, pero el wizard no las usa. La modificación incluye:

```go
// 1. Nuevo formKind
formEmail formKind = iota  // agregar después de formRevocation

// 2. Nuevos campos en Config
type Config struct {
    // ...existente...
    SMTPHost      string
    SMTPPort      string
    SMTPUseTLS    string
    SMTPFromAddress string
    SMTPFromName  string
    SMTPUser      string
    SMTPPassword  string
}

// 3. Nuevo formEmail en buildFields()
email := []fieldDef{
    {label: "SMTP host", placeholder: "smtp.unq.edu.ar", value: &cfg.SMTPHost},
    {label: "SMTP port", placeholder: "587", value: &cfg.SMTPPort},
    {label: "SMTP use TLS (true/false)", placeholder: "true", value: &cfg.SMTPUseTLS},
    {label: "From address", placeholder: "no-reply@unq.edu.ar", value: &cfg.SMTPFromAddress},
    {label: "From name", placeholder: "Universidad Nacional de Quilmes", value: &cfg.SMTPFromName},
    {label: "SMTP user (opcional)", placeholder: "", value: &cfg.SMTPUser},
    {label: "SMTP password (opcional)", placeholder: "", value: &cfg.SMTPPassword, secret: true},
}

// 4. Template vars en allOutFiles()
// config.yml email: section ya existe, se agregan placeholders:
//   smtp_host: "{{SMTP_HOST}}"
//   smtp_port: {{SMTP_PORT}}
//   smtp_use_tls: {{SMTP_USE_TLS}}
//   from_address: "{{SMTP_FROM_ADDRESS}}"
//   from_name: "{{SMTP_FROM_NAME}}"
//
// .env:
//   SMTP_USER="{{SMTP_USER}}"
//   SMTP_PASSWORD="{{SMTP_PASSWORD}}"
```

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Lost `email_settings` data | Low | Service adopts table with IF NOT EXISTS + ALTER — no DROP |
| Secret misalignment | Med | Map `UNQ_AUTH_SECRET` → `UNQ_EMAIL_AUTH_SECRET` in compose |
| Frontend URL stale after deploy | Med | Atomic deploy: add new routes first, remove old ones after |
| Issuer migration list gap | Med | Migrations 0005/0006 removed from code; they already ran on prod DB |

## Rollback Plan

1. Revert nginx.conf — remove `location /v1/email/`
2. Restore issuer's deleted files (mailer, crypto, repo, migrations, route)
3. Restore auth's deleted files (crypto, repo, routes, `_create_email_settings_table`)
4. Revert frontend URLs to old paths
5. Deploy previous images for auth, issuer, microsite
6. Stop `unq-cert-email` service
7. Verify `email_settings` table is untouched

## Dependencies

- `UNQ_AUTH_SECRET` must remain the same value (Fernet key)
- MySQL credentials for new service (same `certdb`)
- New Docker network alias `unq-cert-email` resolvable by nginx

## Success Criteria

- [ ] `GET /v1/email/settings` returns same shape as old `GET /v1/auth/settings/email`
- [ ] `PUT /v1/email/settings` encrypts + stores password correctly
- [ ] `POST /v1/email/send` sends email identically to old issuer endpoint
- [ ] Existing `email_settings` table data is preserved after migration
- [ ] No email code remains in auth or issuer (crypto, repo, routes, migrations)
- [ ] All auth tests pass (email-related tests removed)
- [ ] All issuer tests pass (email-related tests removed)
- [ ] Frontend works with new `/v1/email/*` URLs
