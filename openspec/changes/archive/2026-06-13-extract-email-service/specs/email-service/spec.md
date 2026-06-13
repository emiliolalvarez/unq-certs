# email-service Specification

## Purpose

The email-service manages SMTP credentials (Fernet-encrypted, stored in `email_settings` table) and sends emails over SMTP. It consolidates logic previously duplicated between `unq-cert-auth` and `unq-cert-issuer` into a single owned domain.

## Requirements

### Requirement: GET /v1/email/settings returns current SMTP credentials

The service MUST expose `GET /v1/email/settings` returning `{smtp_user: str | null, smtp_password_set: bool}`. The smtp_password MUST NEVER be returned in the response.

#### Scenario: Settings exist

- GIVEN a row exists in `email_settings` with `smtp_user = "admin@unq.edu.ar"` and a non-null `smtp_password_encrypted`
- WHEN a GET request is sent to `/v1/email/settings`
- THEN the response MUST be `{"smtp_user": "admin@unq.edu.ar", "smtp_password_set": true}`

#### Scenario: No settings configured

- GIVEN the `email_settings` table has no row (id=1 does not exist)
- WHEN a GET request is sent to `/v1/email/settings`
- THEN the response MUST be `{"smtp_user": null, "smtp_password_set": false}`

### Requirement: PUT /v1/email/settings updates SMTP credentials

The service MUST expose `PUT /v1/email/settings` accepting `{smtp_user: EmailStr, smtp_password: str}`. Non-empty passwords MUST be encrypted via Fernet with `UNQ_AUTH_SECRET` before storage. Empty passwords MUST preserve the existing encrypted value if one exists.

#### Scenario: Set initial credentials with password

- GIVEN no row exists in `email_settings`
- WHEN a PUT request is sent with `{"smtp_user": "admin@unq.edu.ar", "smtp_password": "s3cret"}`
- THEN the password MUST be encrypted with `UNQ_AUTH_SECRET` and stored
- AND the response MUST be `{"smtp_user": "admin@unq.edu.ar", "smtp_password_set": true}`

#### Scenario: Reject empty password when none configured

- GIVEN no row exists in `email_settings`
- WHEN a PUT request is sent with `{"smtp_user": "admin@unq.edu.ar", "smtp_password": ""}`
- THEN the response MUST be `422 Unprocessable Entity`

#### Scenario: Empty password preserves existing

- GIVEN a row exists with encrypted password and `smtp_user = "old@unq.edu.ar"`
- WHEN a PUT request is sent with `{"smtp_user": "new@unq.edu.ar", "smtp_password": ""}`
- THEN the `smtp_user` MUST be updated to `"new@unq.edu.ar"`
- AND the encrypted password MUST remain unchanged
- AND the response MUST be `{"smtp_user": "new@unq.edu.ar", "smtp_password_set": true}`

#### Scenario: Invalid email rejected

- WHEN a PUT request is sent with `{"smtp_user": "not-an-email", "smtp_password": "s3cret"}`
- THEN the response MUST be `422 Unprocessable Entity`

### Requirement: POST /v1/email/send sends an email via SMTP

The service MUST expose `POST /v1/email/send` accepting `{to: EmailStr, subject: str, body: str, attachments: list[{filename: str, content_base64: str}] | null}`. SMTP settings are resolved from DB override (decrypted with `UNQ_AUTH_SECRET`) or config defaults. The `from` address is `smtp_user` when override is active, otherwise `from_address` from config. If `smtp_host` is not configured, the service MUST return 503.

#### Scenario: Send with DB override credentials

- GIVEN the `email_settings` table has `smtp_user = "admin@unq.edu.ar"` with a valid encrypted password
- WHEN a POST request is sent with `{"to": "alumno@test.com", "subject": "Test", "body": "Hello", "attachments": null}`
- THEN the service MUST decrypt the password with `UNQ_AUTH_SECRET`
- AND connect to the SMTP host with `admin@unq.edu.ar` as both user and from address
- AND return `{"status": "ok", "sent_to": "alumno@test.com"}`

#### Scenario: Send with config defaults (no override)

- GIVEN the `email_settings` table has no row (or row with null smtp_user)
- AND `config.yml` has `smtp_host: "smtp.unq.edu.ar"`, `smtp_user: "relay@unq.edu.ar"`, `smtp_password: "...`
- WHEN a POST request is sent with valid body
- THEN the service MUST use the config defaults for SMTP connection
- AND return `{"status": "ok", "sent_to": "<to>"}`

#### Scenario: SMTP not configured

- GIVEN `smtp_host` is empty (no config, no override)
- WHEN a POST request is sent
- THEN the response MUST be `503 Service Unavailable`

#### Scenario: SMTP connection fails

- GIVEN `smtp_host` is configured but the SMTP server is unreachable
- WHEN a POST request is sent
- THEN the response MUST be `502 Bad Gateway`

#### Scenario: Send with attachment

- WHEN a POST request is sent with `{"attachments": [{"filename": "diploma.pdf", "content_base64": "<base64>"}]}`
- THEN the email MUST include the attachment with correct filename and decoded content
- AND return 200

### Requirement: Service owns the email_settings table

The service MUST create the `email_settings` table on startup via `CREATE TABLE IF NOT EXISTS`. It MUST migrate legacy columns (`from_address`, `from_name`) to the current schema using `INFORMATION_SCHEMA` introspection (ALTER with conditional ADD/DROP). The service MUST be the single owner of this table — no other service creates or migrates it.

#### Scenario: Table creation on first run

- GIVEN the `email_settings` table does not exist
- WHEN the service starts
- THEN it MUST create the table with columns: `id TINYINT PRIMARY KEY DEFAULT 1`, `smtp_user VARCHAR(255) NULL`, `smtp_password_encrypted TEXT NULL`, `updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`

#### Scenario: Legacy column migration

- GIVEN the `email_settings` table exists with `from_address` and `from_name` columns (from a previous schema version)
- WHEN the service starts
- THEN it MUST ALTER the table: ADD `smtp_user` and `smtp_password_encrypted` if missing, DROP `from_address` and `from_name` if present

## Compliance

| # | Requirement | Happy | Empty/Null | Invalid | Auth | Error |
|---|-------------|-------|------------|---------|------|-------|
| R1 | GET /v1/email/settings | ✅ | ✅ | — | nginx | — |
| R2 | PUT /v1/email/settings | ✅ | ✅ | ✅ | nginx | — |
| R3 | POST /v1/email/send | ✅ | — | — | nginx | 503, 502 |
| R4 | Table ownership | ✅ | — | — | — | — |
