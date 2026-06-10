# Email Sender Settings (Admin UI) — Design

## Goal

Let an admin configure the "from" email address and display name used when
sending certificate emails (the send-by-email feature added previously),
from the web UI, with changes applying immediately — no container restart.

## Background / Current State

`unq-cert-issuer` sends certificate emails via `mailer.send_certificate_email`,
using `IssuerSettings.smtp_from_address` / `smtp_from_name`. These come from
`config.yml`'s `email:` section, which is:
- mounted read-only into 6 containers
- only re-read when the issuer container is recreated

There is currently no way to change the sender identity without editing
`config.yml` and recreating the `unq-cert-issuer` container.

## Scope

**In scope:** `from_address` and `from_name` only, editable from the UI,
applied to every subsequent email immediately.

**Out of scope:**
- SMTP host/port/credentials/TLS — stay in `.env` / `config.yml` as today.
- A "reset to config.yml default" button. If an admin wants to revert, they
  re-enter the `config.yml` values manually in the form.

## Architecture

A new single-row table `email_settings` in the shared MySQL database
(`certdb`), which both `unq-cert-auth` and `unq-cert-issuer` already connect
to:

```sql
CREATE TABLE IF NOT EXISTS email_settings (
    id           TINYINT PRIMARY KEY DEFAULT 1,
    from_address VARCHAR(255) NULL,
    from_name    VARCHAR(255) NULL,
    updated_at   DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
)
```

The `CREATE TABLE IF NOT EXISTS` is added independently to both services
(`unq-cert-auth`'s `db.py` init and `unq-cert-issuer`'s migrations) — both are
idempotent, so whichever service starts first creates it; no startup-order
dependency between services.

Row `id=1` either doesn't exist yet, or has `from_address`/`from_name` set
(both set together — see API below). If `from_address` is `NULL`/absent,
`unq-cert-issuer` falls back to `config.yml`'s `email.from_address` /
`email.from_name`.

**Data flow:**
1. Admin opens "Usuarios" page → form loads current override via
   `GET /v1/auth/settings/email` (served by `unq-cert-auth`, admin-only).
2. Admin edits and saves → `PUT /v1/auth/settings/email` upserts the row.
3. Next certificate email sent by `unq-cert-issuer` reads the row at
   send-time and uses it if `from_address` is set, else `config.yml` defaults.

This avoids touching `.env`, `config.yml`, nginx, or any container restarts.

## API: `unq-cert-auth`

### `GET /v1/auth/settings/email`

- Auth: `require_admin` (existing helper, cookie-based — same pattern as
  `GET /v1/auth/users`)
- Response `200`: `{"from_address": string | null, "from_name": string | null}`
  (both `null` if the row doesn't exist yet or fields were never set)
- `401` if not logged in, `403` if logged in but not admin

### `PUT /v1/auth/settings/email`

- Auth: `require_admin`
- Body: `{"from_address": EmailStr, "from_name": string}` — `from_name` must
  be 1-255 chars after trimming (use pydantic `Field(min_length=1, max_length=255)`
  with a validator that strips whitespace and rejects empty-after-strip)
- Upserts row `id=1` (`INSERT ... ON DUPLICATE KEY UPDATE`)
- Response `200`: same shape as GET, echoing the saved values
- `422` on invalid email or empty `from_name`
- `401`/`403` same as GET

### Implementation notes

- `db.py`: add `_create_email_settings_table()`, called from `init_db()`
  alongside `_create_users_table()`.
- `repository.py`: new `EmailSettingsRepository` with:
  - `get() -> tuple[str | None, str | None]` — `SELECT from_address, from_name
    FROM email_settings WHERE id = 1`, returns `(None, None)` if no row.
  - `upsert(from_address: str, from_name: str) -> None` — `INSERT INTO
    email_settings (id, from_address, from_name) VALUES (1, %s, %s) ON
    DUPLICATE KEY UPDATE from_address = VALUES(from_address), from_name =
    VALUES(from_name)`.
- `main.py`: two new endpoints following the exact structure of
  `list_users`/`create_user` (Pydantic request/response models, `require_admin`,
  `build_repo`-style factory for the new repository).

## `unq-cert-issuer` changes

### Migration

Add a new migration entry (next sequential number after the existing ones in
`db/migrations.py`) with the same `CREATE TABLE IF NOT EXISTS email_settings`
DDL as above.

### Repository / lookup

New small function (e.g. in a new `email_settings_repo.py` or alongside
`CertificateRepository`):

```python
def get_email_sender_override(conn_factory: ConnFactory) -> tuple[str | None, str | None]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT from_address, from_name FROM email_settings WHERE id = 1")
            row = cur.fetchone()
    if row is None:
        return None, None
    return row["from_address"], row["from_name"]
```

### `send_certificate_email_endpoint`

Before calling `send_certificate_email`, resolve the sender identity:

```python
override_from_address, override_from_name = get_email_sender_override(request.app.state.conn_factory)
mail_settings = settings
if override_from_address:
    mail_settings = settings.model_copy(update={
        "smtp_from_address": override_from_address,
        "smtp_from_name": override_from_name or settings.smtp_from_name,
    })
```

Pass `mail_settings` (instead of `settings`) to `send_certificate_email`. This
avoids changing `mailer.py`'s function signature — `IssuerSettings` is a
pydantic model, so `model_copy(update=...)` produces a shallow copy with the
overridden fields, leaving the original `app.state` settings untouched.

### `mailer.py` change

`_sanitize_header_value` (added in the previous feature for `degree_name`) is
now also applied to `settings.smtp_from_name` before `formataddr(...)`, since
`from_name` can now be free text entered by an admin via the UI — same
header-injection defense rationale as `degree_name`.

## Frontend changes

### `api/auth.ts`

```typescript
export interface EmailSettings {
  from_address: string | null
  from_name: string | null
}

export async function getEmailSettings(): Promise<EmailSettings> {
  const res = await fetch('/v1/auth/settings/email')
  if (!res.ok) {
    throw new Error(`Error ${res.status}`)
  }
  return res.json() as Promise<EmailSettings>
}

export async function updateEmailSettings(input: { from_address: string; from_name: string }): Promise<EmailSettings> {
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

New section **"Configuración de email"**, rendered above the existing users
table (page is already admin-only via the existing `if (!user.is_admin)
return <Navigate ... />` guard).

- State: `fromAddress`, `fromName` (both `string`), `emailSettingsError`,
  `savingEmailSettings`.
- `useEffect` on mount: `getEmailSettings()` → populate `fromAddress`/`fromName`
  (empty string if `null`).
- Form with two inputs:
  - "Correo remitente" — `type="email"`, `required`, placeholder "Usa el valor
    de config.yml si se deja vacío" when current value is empty
  - "Nombre remitente" — text, `required`, same placeholder behavior
- "Guardar" button → `updateEmailSettings({from_address: fromAddress, from_name: fromName})`,
  shows success/error using the same `error`-state + `styles.error` pattern
  already used in this page.

## Error handling summary

| Scenario | Status | Result |
|---|---|---|
| Not logged in | 401 | Redirected to `/login` (existing `ProtectedRoute`) |
| Logged in, not admin | n/a | Redirected away from `/users` (existing guard) |
| Invalid email format on save | 422 | Inline error message in the new section |
| Empty `from_name` on save | 422 | Inline error message |
| DB row absent (first load) | 200, both fields `null` | Form shows empty inputs with placeholder |

## Testing

- **`unq-cert-auth`**: new tests for `GET`/`PUT /v1/auth/settings/email` —
  403 for non-admin, 401 for unauthenticated, 422 for invalid email / empty
  `from_name`, and a persistence round-trip (PUT then GET reflects the saved
  values).
- **`unq-cert-issuer`**: extend `test_microsite_api.py` — sending an email
  uses the DB override (`from_address`/`from_name` in the sent message) when
  the row is set, and falls back to `config.yml`'s values when the table is
  empty. Add a `test_mailer.py` case asserting `from_name` is sanitized
  (CRLF stripped) the same way `degree_name` is.
- **Frontend**: `npx tsc --noEmit` + `npm run build`.
