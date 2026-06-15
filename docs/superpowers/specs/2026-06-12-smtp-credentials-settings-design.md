# SMTP Credentials Settings (Admin UI) — Design

## Goal

Replace the "Configuración de email" admin form (currently `from_address` /
`from_name`) with **SMTP authentication credentials** (`smtp_user` /
`smtp_password`) — the values currently hardcoded in `.env` as `SMTP_USER` /
`SMTP_PASSWORD`. Changes apply immediately to subsequent certificate emails,
no container restart, no `.env`/`config.yml` edits.

## Background / Current State

The previous "Email Sender Settings" feature added a single-row table
`email_settings` (`certdb`) with `from_address`/`from_name`, configurable
from `/users`, overriding `config.yml`'s `email.from_address`/`from_name`
when `unq-cert-issuer` sends a certificate email.

That feature is no longer what's needed: the actual pain point is that SMTP
**credentials** (`SMTP_USER`/`SMTP_PASSWORD`, used for `AUTH PLAIN` in
`mailer.py`) are hardcoded in `.env` and require a container recreate to
change. `from_address`/`from_name` are being dropped from the admin UI
entirely.

## Scope

**In scope:** `smtp_user` and `smtp_password` only, editable from the UI,
applied to every subsequent email immediately. The stored password is
encrypted at rest.

**Out of scope:**
- SMTP host/port/TLS — stay in `config.yml` as today.
- A "reset to .env default" button. If an admin wants to revert, they can
  re-enter the `.env` values manually in the form (first save still requires
  a password — see API section).

## Architecture

1. Admin opens "Usuarios" page → form loads `GET /v1/auth/settings/email`
   (admin-only, served by `unq-cert-auth`).
2. Admin enters `smtp_user`/`smtp_password` and saves →
   `PUT /v1/auth/settings/email`. `unq-cert-auth` encrypts the password and
   upserts row `id=1` of `email_settings`.
3. Next certificate email sent by `unq-cert-issuer` reads the row at
   send-time. If `smtp_user` and an encrypted password are both present, it
   decrypts the password and uses these credentials (and `smtp_user` as the
   `From:` address) instead of `.env`'s `SMTP_USER`/`SMTP_PASSWORD` and
   `config.yml`'s `email.from_address`.

### From: header

With `from_address`/`from_name` removed from the override, the `From:`
header would otherwise always fall back to `config.yml`'s
`email.from_address` (e.g. `no-reply@unq.edu.ar`) — but some institutional
SMTP servers reject or rewrite a `From:` address that doesn't match the
authenticated SMTP user. To avoid this:

- When an SMTP credentials override is active, `From:` uses
  `smtp_user` as the address and `config.yml`'s `email.from_name` as the
  display name (unchanged).
- When no override is active, `From:` uses `config.yml`'s
  `email.from_address`/`from_name` as before.

## Data model

Single-row table `email_settings` (`certdb`), shared by `unq-cert-auth` and
`unq-cert-issuer`:

```sql
CREATE TABLE IF NOT EXISTS email_settings (
    id           TINYINT PRIMARY KEY DEFAULT 1,
    smtp_user    VARCHAR(255) NULL,
    smtp_password_encrypted TEXT NULL,
    updated_at   DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
)
```

### Migration from the previous schema

Both services run (idempotently, via MySQL 8.0.29+'s
`ADD COLUMN IF NOT EXISTS` / `DROP COLUMN IF EXISTS`):

```sql
ALTER TABLE email_settings
  ADD COLUMN IF NOT EXISTS smtp_user VARCHAR(255) NULL,
  ADD COLUMN IF NOT EXISTS smtp_password_encrypted TEXT NULL,
  DROP COLUMN IF EXISTS from_address,
  DROP COLUMN IF EXISTS from_name;
```

- `unq-cert-auth`: added to `_create_email_settings_table()` in `db.py`,
  run after the idempotent `CREATE TABLE IF NOT EXISTS` (which now declares
  the new schema for fresh installs).
- `unq-cert-issuer`: new migration entry `"0005_email_settings_smtp_credentials"`
  in `db/migrations.py` with the same `ALTER TABLE` statement, after the
  existing `CREATE TABLE IF NOT EXISTS` (also updated to the new schema).

For fresh installs, `CREATE TABLE IF NOT EXISTS` already creates the final
schema, so the `ALTER TABLE` is a no-op.

## Encryption

`smtp_password` is encrypted at rest using `cryptography.fernet.Fernet`,
keyed by `UNQ_AUTH_SECRET` (already a shared secret in `.env`, currently used
only by `unq-cert-auth` for JWT signing).

Since `UNQ_AUTH_SECRET` isn't guaranteed to be a 32-byte Fernet key in every
deployment, both services derive a Fernet key from it via SHA-256:

```python
import base64
import hashlib
from cryptography.fernet import Fernet

def _derive_fernet_key(secret: str) -> bytes:
    return base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())

def encrypt_password(plaintext: str, secret: str) -> str:
    return Fernet(_derive_fernet_key(secret)).encrypt(plaintext.encode("utf-8")).decode("ascii")

def decrypt_password(token: str, secret: str) -> str:
    return Fernet(_derive_fernet_key(secret)).decrypt(token.encode("ascii")).decode("utf-8")
```

This small module is duplicated in both services as
`email_credentials_crypto.py` (no shared library exists between
`unq-cert-auth` and `unq-cert-issuer`).

### Sharing `UNQ_AUTH_SECRET` with `unq-cert-issuer`

`unq-cert-issuer` doesn't currently receive `UNQ_AUTH_SECRET`. Add to
`docker-compose.yml`'s `unq-cert-issuer` service:

```yaml
environment:
  UNQ_ISSUER_AUTH_SECRET: "${UNQ_AUTH_SECRET}"
```

And add `auth_secret: str = ""` to `IssuerSettings` (`config.py`), picked up
via the existing `UNQ_ISSUER_` env prefix.

## API: `unq-cert-auth`

### `GET /v1/auth/settings/email`

- Auth: `require_admin` (existing helper).
- Response `200`: `{"smtp_user": string | null, "smtp_password_set": boolean}`
  — the encrypted password is **never** returned. `smtp_password_set` is
  `true` iff `smtp_password_encrypted` is non-null in the DB.
- `401` if not logged in, `403` if logged in but not admin.

### `PUT /v1/auth/settings/email`

- Auth: `require_admin`.
- Body: `{"smtp_user": EmailStr, "smtp_password": string}`. `smtp_password`
  may be an empty string.
- Behavior:
  - `smtp_password` non-empty → encrypt and store, along with `smtp_user`.
  - `smtp_password` empty **and** a password is already stored
    (`smtp_password_set == true`) → keep the existing encrypted password,
    update only `smtp_user`.
  - `smtp_password` empty **and** no password stored yet
    (`smtp_password_set == false`) → `422`, "smtp_password is required when
    no password has been configured yet".
- Response `200`: same shape as GET, reflecting the saved state.
- `422` on invalid `smtp_user` email format, or the empty-password case above.
- `401`/`403` same as GET.

### Implementation notes

- `db.py`: `_create_email_settings_table()` updated to the new schema
  (`CREATE TABLE IF NOT EXISTS` with `smtp_user`/`smtp_password_encrypted`),
  plus the `ALTER TABLE` migration statement for existing installs.
- `repository.py`: `EmailSettings` dataclass becomes
  `EmailSettings(smtp_user: str | None, smtp_password_encrypted: str | None)`.
  `EmailSettingsRepository`:
  - `get() -> EmailSettings` — `SELECT smtp_user, smtp_password_encrypted FROM
    email_settings WHERE id = 1`, returns both `None` if no row.
  - `upsert(smtp_user: str, smtp_password_encrypted: str | None) -> EmailSettings`:
    - If `smtp_password_encrypted is None`: `INSERT INTO email_settings (id,
      smtp_user, smtp_password_encrypted) VALUES (1, %s, NULL) ON DUPLICATE
      KEY UPDATE smtp_user = VALUES(smtp_user)` (existing encrypted password,
      if any, is left untouched).
    - Else: `INSERT INTO email_settings (id, smtp_user,
      smtp_password_encrypted) VALUES (1, %s, %s) ON DUPLICATE KEY UPDATE
      smtp_user = VALUES(smtp_user), smtp_password_encrypted =
      VALUES(smtp_password_encrypted)`.
- `main.py`: `EmailSettingsView` (`smtp_user`, `smtp_password_set`),
  `UpdateEmailSettingsRequest` (`smtp_user: EmailStr`, `smtp_password: str`).
  PUT handler encrypts non-empty passwords via
  `email_credentials_crypto.encrypt_password(password,
  request.app.state.settings.auth_secret)` before calling `upsert`.

## `unq-cert-issuer` changes

### Migration

New entry `"0005_email_settings_smtp_credentials"` in `db/migrations.py`
with the `ALTER TABLE` statement above. The existing `"0004_email_settings"`
migration's `CREATE TABLE IF NOT EXISTS` is updated to declare the new
schema directly (so fresh installs never see the old columns).

### Repository / lookup

`email_settings_repo.py`: rename `get_email_sender_override` to
`get_smtp_credentials_override`:

```python
def get_smtp_credentials_override(conn_factory: ConnFactory) -> tuple[str | None, str | None]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT smtp_user, smtp_password_encrypted FROM email_settings WHERE id = 1")
            row = cur.fetchone()
    if row is None:
        return None, None
    return row["smtp_user"], row["smtp_password_encrypted"]
```

(Returns the encrypted password as-is; decryption happens in
`microsite_routes.py`, which has access to `settings.auth_secret`.)

### `send_certificate_email_endpoint`

```python
override_smtp_user, override_smtp_password_encrypted = get_smtp_credentials_override(request.app.state.conn_factory)
mail_settings = settings
if override_smtp_user and override_smtp_password_encrypted:
    decrypted_password = decrypt_password(override_smtp_password_encrypted, settings.auth_secret)
    mail_settings = settings.model_copy(update={
        "smtp_user": override_smtp_user,
        "smtp_password": decrypted_password,
        "smtp_from_address": override_smtp_user,
    })
```

If either value is missing (e.g. `smtp_user` saved without ever setting a
password — blocked by the 422 validation above, but defensively handled
here too), the override is skipped and `settings`/`config.yml`/`.env`
values are used unchanged.

Pass `mail_settings` (instead of `settings`) to `send_certificate_email`,
as today.

### `mailer.py`

No changes — it already authenticates via `settings.smtp_user` /
`settings.smtp_password` using UTF-8 `AUTH PLAIN`, and builds `From:` from
`settings.smtp_from_address` / `settings.smtp_from_name`.

## Frontend changes

### `api/auth.ts`

```typescript
export interface EmailSettings {
  smtp_user: string | null
  smtp_password_set: boolean
}

export async function getEmailSettings(): Promise<EmailSettings> {
  const res = await fetch('/v1/auth/settings/email')
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<EmailSettings>
}

export async function updateEmailSettings(input: { smtp_user: string; smtp_password: string }): Promise<EmailSettings> {
  const res = await fetch('/v1/auth/settings/email', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  })
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<EmailSettings>
}
```

### `UsersPage.tsx`

The existing "Configuración de email" section (above the "Usuarios" table)
is updated in place:

- State: `smtpUser`, `smtpPassword` (both `string`), `smtpPasswordSet`
  (`boolean`), `emailSettingsError`, `emailSettingsSaved`,
  `savingEmailSettings`.
- `useEffect` on mount: `getEmailSettings()` → populate `smtpUser`
  (empty string if `null`) and `smtpPasswordSet`. `smtpPassword` always
  starts empty.
- Form with two inputs:
  - "Usuario SMTP" — `type="email"`, `required`.
  - "Contraseña SMTP" — `type="password"`, `required` only when
    `smtpPasswordSet === false`; placeholder `"(sin cambios)"` when
    `smtpPasswordSet === true`.
- "Guardar" → `updateEmailSettings({smtp_user: smtpUser, smtp_password:
  smtpPassword})`. On success: update `smtpPasswordSet` from the response,
  clear `smtpPassword`, show success message (same pattern as the existing
  `error`/`styles.error`).

## Error handling summary

| Scenario | Status | Result |
|---|---|---|
| Not logged in | 401 | Redirected to `/login` (existing `ProtectedRoute`) |
| Logged in, not admin | n/a | Redirected away from `/users` (existing guard) |
| Invalid `smtp_user` email format on save | 422 | Inline error message |
| Empty `smtp_password` on first-ever save | 422 | Inline error message |
| Empty `smtp_password` on later save (password already set) | 200 | Existing password kept, `smtp_user` updated |
| DB row absent (first load) | 200, `smtp_user: null`, `smtp_password_set: false` | Form shows empty inputs, password required |
| Override row present but missing password (edge case) | n/a | `unq-cert-issuer` ignores override, falls back to `.env`/`config.yml` |

## Testing

- **`unq-cert-auth`**:
  - `email_credentials_crypto`: encrypt/decrypt round-trip.
  - `GET`/`PUT /v1/auth/settings/email`: 403 non-admin, 401 unauthenticated,
    422 invalid email, 422 empty password on first save, persistence
    round-trip (PUT with password then GET reflects `smtp_user` +
    `smtp_password_set: true`), PUT with empty password on a second save
    keeps the previously stored encrypted password (verify via a second
    repository-level `get()`).
- **`unq-cert-issuer`**:
  - Migration test: `"0005_email_settings_smtp_credentials"` applied,
    `applied_versions` updated.
  - `email_settings_repo.get_smtp_credentials_override`: row present /
    absent.
  - `email_credentials_crypto`: encrypt/decrypt round-trip (mirrors the
    auth-side test, using the same derivation).
  - `test_microsite_api.py`: sending an email uses the DB override
    (`smtp_user`/decrypted `smtp_password`/`From:` = `smtp_user`) when the
    row has both fields set, and falls back to `.env`/`config.yml` when the
    row is absent or missing the password.
- **Frontend**: `npx tsc --noEmit` + `npm run build`.
