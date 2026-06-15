# Email Sender Settings (Admin UI) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let an admin set the certificate email "from address" and "from name" via the web UI (in `UsersPage.tsx`), persisted in MySQL, applied immediately to every subsequent certificate email without restarting any container.

**Architecture:** A new single-row `email_settings` table in the shared `certdb` MySQL database (created idempotently by both `unq-cert-auth` and `unq-cert-issuer`). `unq-cert-auth` exposes admin-gated `GET`/`PUT /v1/auth/settings/email`. `unq-cert-issuer` reads the row at send-time and, if `from_address` is set, builds a `model_copy` of `IssuerSettings` with the overridden `smtp_from_address`/`smtp_from_name` before calling `send_certificate_email`. The frontend adds a "Configuración de email" form to the existing admin-only `UsersPage.tsx`.

**Tech Stack:** FastAPI, pydantic v2, pymysql, React + TypeScript, pytest.

**Spec:** `docs/superpowers/specs/2026-06-10-email-sender-settings-design.md`

---

### Task 1: `unq-cert-auth` — email_settings table, repository, and admin endpoints

**Files:**
- Modify: `unq-cert-auth/pyproject.toml`
- Modify: `unq-cert-auth/src/unq_cert_auth/db.py`
- Modify: `unq-cert-auth/src/unq_cert_auth/repository.py`
- Modify: `unq-cert-auth/src/unq_cert_auth/main.py`
- Test: `unq-cert-auth/tests/test_auth.py`

- [ ] **Step 1: Set up a local virtualenv and confirm the existing test suite passes**

`unq-cert-auth` has no `.venv` yet. Create one and run the existing tests as a baseline.

Run:
```bash
cd unq-cert-auth
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -q
```
Expected: all existing tests pass (e.g. `XX passed`).

- [ ] **Step 2: Add the `email-validator` dependency**

`pydantic.EmailStr` (used for the new `PUT` endpoint's request body) requires the `email-validator` package, which `unq-cert-auth` does not currently declare (unlike `unq-cert-issuer`, which already has it).

In `unq-cert-auth/pyproject.toml`, the `dependencies` list currently ends with:
```toml
dependencies = [
  "fastapi>=0.110,<1.0",
  "uvicorn[standard]>=0.27,<1.0",
  "pydantic>=2.6,<3.0",
  "pydantic-settings>=2.2,<3.0",
  "pymysql>=1.1,<2.0",
  "cryptography>=40.0",
  "passlib[bcrypt]>=1.7,<2.0",
  "bcrypt>=4.0,<4.1",
  "PyJWT>=2.8,<3.0",
  "PyYAML>=6.0,<7.0",
]
```

Add `"email-validator>=2.0,<3.0",` as the last entry:
```toml
dependencies = [
  "fastapi>=0.110,<1.0",
  "uvicorn[standard]>=0.27,<1.0",
  "pydantic>=2.6,<3.0",
  "pydantic-settings>=2.2,<3.0",
  "pymysql>=1.1,<2.0",
  "cryptography>=40.0",
  "passlib[bcrypt]>=1.7,<2.0",
  "bcrypt>=4.0,<4.1",
  "PyJWT>=2.8,<3.0",
  "PyYAML>=6.0,<7.0",
  "email-validator>=2.0,<3.0",
]
```

Then reinstall:
```bash
.venv/bin/pip install -e ".[dev]"
```

- [ ] **Step 3: Write failing tests for the new endpoints**

Open `unq-cert-auth/tests/test_auth.py`. It currently ends (line 361) with `TestUpdatePassword.test_update_password_user_not_found`. Append a new `TestEmailSettings` class at the end of the file:

```python
class TestEmailSettings:
    def test_get_requires_auth(self, client: TestClient) -> None:
        resp = client.get("/v1/auth/settings/email")
        assert resp.status_code == 401

    def test_get_requires_admin(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=False, user_id=2)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 403

    def test_get_no_row_returns_nulls(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 200
        assert resp.json() == {"from_address": None, "from_name": None}

    def test_get_existing_row(self, client: TestClient) -> None:
        FakeCursor.fetchone_result = {"from_address": "no-reply@unq.edu.ar", "from_name": "UNQ"}
        token = _make_token("test-secret", is_admin=True)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 200
        assert resp.json() == {"from_address": "no-reply@unq.edu.ar", "from_name": "UNQ"}

    def test_put_requires_admin(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=False, user_id=2)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"from_address": "no-reply@unq.edu.ar", "from_name": "UNQ"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 403

    def test_put_saves_and_returns_values(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"from_address": "no-reply@unq.edu.ar", "from_name": "Universidad Nacional de Quilmes"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 200
        assert resp.json() == {
            "from_address": "no-reply@unq.edu.ar",
            "from_name": "Universidad Nacional de Quilmes",
        }

    def test_put_invalid_email_returns_422(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"from_address": "not-an-email", "from_name": "UNQ"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 422

    def test_put_blank_from_name_returns_422(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"from_address": "no-reply@unq.edu.ar", "from_name": "   "},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 422
```

`FakeCursor` and `_make_token` are already imported/defined at the top of `test_auth.py` (`from .conftest import FakeCursor, set_logged_in_user, set_no_user, set_users` and the module-level `_make_token` helper).

- [ ] **Step 4: Run the new tests to verify they fail**

Run:
```bash
.venv/bin/pytest tests/test_auth.py::TestEmailSettings -v
```
Expected: all 8 tests FAIL (404 Not Found, since `/v1/auth/settings/email` doesn't exist yet).

- [ ] **Step 5: Add the `email_settings` table to `db.py`**

In `unq-cert-auth/src/unq_cert_auth/db.py`, the `init_db` function (lines 9-20) currently ends with:
```python
    _create_users_table()
```

Change it to:
```python
    _create_users_table()
    _create_email_settings_table()
```

Then add a new function after `_create_users_table` (after line 41):
```python


def _create_email_settings_table() -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS email_settings (
        id           TINYINT PRIMARY KEY DEFAULT 1,
        from_address VARCHAR(255) NULL,
        from_name    VARCHAR(255) NULL,
        updated_at   DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)
        conn.commit()
```

- [ ] **Step 6: Add `EmailSettings` and `EmailSettingsRepository` to `repository.py`**

In `unq-cert-auth/src/unq_cert_auth/repository.py`, append at the end of the file (after the `UserRepository._from_row` method, line 94):

```python


@dataclass
class EmailSettings:
    from_address: str | None
    from_name: str | None


class EmailSettingsRepository:
    def __init__(self, conn_factory: ConnFactory) -> None:
        self._conn_factory = conn_factory

    def get(self) -> EmailSettings:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT from_address, from_name FROM email_settings WHERE id = 1")
                row = cur.fetchone()
        if row is None:
            return EmailSettings(from_address=None, from_name=None)
        return EmailSettings(from_address=row["from_address"], from_name=row["from_name"])

    def upsert(self, from_address: str, from_name: str) -> EmailSettings:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO email_settings (id, from_address, from_name)
                    VALUES (1, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        from_address = VALUES(from_address),
                        from_name = VALUES(from_name)
                    """,
                    (from_address, from_name),
                )
            conn.commit()
        return EmailSettings(from_address=from_address, from_name=from_name)
```

`@dataclass` and `ConnFactory` are already imported/defined at the top of this file.

- [ ] **Step 7: Add the request/response models, repo factory, and endpoints to `main.py`**

In `unq-cert-auth/src/unq_cert_auth/main.py`, update the imports.

Line 10 currently:
```python
from pydantic import BaseModel, Field
```
Change to:
```python
from pydantic import BaseModel, EmailStr, Field, field_validator
```

Line 14 currently:
```python
from .repository import UserRepository
```
Change to:
```python
from .repository import EmailSettingsRepository, UserRepository
```

After the `UserView` model (lines 36-40), add two new models:
```python


class EmailSettingsView(BaseModel):
    from_address: str | None
    from_name: str | None


class UpdateEmailSettingsRequest(BaseModel):
    from_address: EmailStr
    from_name: str = Field(min_length=1, max_length=255)

    @field_validator("from_name")
    @classmethod
    def _strip_from_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("from_name must not be blank")
        return stripped
```

After `build_repo` (lines 50-51), add:
```python


def build_email_settings_repo(request: Request) -> EmailSettingsRepository:
    return EmailSettingsRepository(conn_factory=request.app.state.conn_factory)
```

Finally, append the two new endpoints at the end of the file (after `update_user_password`, line 229):
```python


@app.get("/v1/auth/settings/email", response_model=EmailSettingsView)
async def get_email_settings(
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> EmailSettingsView:
    require_admin(request, unq_session)
    repo = build_email_settings_repo(request)
    settings = repo.get()
    return EmailSettingsView(from_address=settings.from_address, from_name=settings.from_name)


@app.put("/v1/auth/settings/email", response_model=EmailSettingsView)
async def update_email_settings(
    body: UpdateEmailSettingsRequest,
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> EmailSettingsView:
    require_admin(request, unq_session)
    repo = build_email_settings_repo(request)
    settings = repo.upsert(from_address=str(body.from_address), from_name=body.from_name)
    return EmailSettingsView(from_address=settings.from_address, from_name=settings.from_name)
```

- [ ] **Step 8: Run the new tests to verify they pass**

Run:
```bash
.venv/bin/pytest tests/test_auth.py::TestEmailSettings -v
```
Expected: all 8 tests PASS.

- [ ] **Step 9: Run the full `unq-cert-auth` test suite**

Run:
```bash
.venv/bin/pytest -q
```
Expected: all tests pass, no regressions.

- [ ] **Step 10: Commit**

```bash
cd unq-cert-auth
git add pyproject.toml src/unq_cert_auth/db.py src/unq_cert_auth/repository.py src/unq_cert_auth/main.py tests/test_auth.py
git commit -m "feat(auth): add admin-only email sender settings endpoints"
```

---

### Task 2: `unq-cert-issuer` — `email_settings` migration and override repository

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/db/migrations.py`
- Modify: `unq-cert-issuer/tests/test_migrations.py`
- Create: `unq-cert-issuer/src/unq_cert_issuer/email_settings_repo.py`
- Test: `unq-cert-issuer/tests/test_email_settings_repo.py`

- [ ] **Step 1: Write failing tests for `get_email_sender_override`**

Create `unq-cert-issuer/tests/test_email_settings_repo.py`:

```python
from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_issuer.email_settings_repo import get_email_sender_override


def _make_conn_factory(fetchone_result: dict | None) -> MagicMock:
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_result

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return MagicMock(return_value=conn)


def test_get_email_sender_override_returns_none_when_no_row() -> None:
    conn_factory = _make_conn_factory(None)

    result = get_email_sender_override(conn_factory)

    assert result == (None, None)


def test_get_email_sender_override_returns_row_values() -> None:
    conn_factory = _make_conn_factory({"from_address": "custom@unq.edu.ar", "from_name": "Custom Name"})

    result = get_email_sender_override(conn_factory)

    assert result == ("custom@unq.edu.ar", "Custom Name")
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run:
```bash
cd unq-cert-issuer
.venv/bin/pytest tests/test_email_settings_repo.py -v
```
Expected: both tests FAIL with `ModuleNotFoundError: No module named 'unq_cert_issuer.email_settings_repo'`.

- [ ] **Step 3: Implement `email_settings_repo.py`**

Create `unq-cert-issuer/src/unq_cert_issuer/email_settings_repo.py`:

```python
from __future__ import annotations

from typing import Callable

import pymysql

ConnFactory = Callable[[], pymysql.Connection]


def get_email_sender_override(conn_factory: ConnFactory) -> tuple[str | None, str | None]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT from_address, from_name FROM email_settings WHERE id = 1")
            row = cur.fetchone()
    if row is None:
        return None, None
    return row["from_address"], row["from_name"]
```

- [ ] **Step 4: Run the new tests to verify they pass**

Run:
```bash
.venv/bin/pytest tests/test_email_settings_repo.py -v
```
Expected: both tests PASS.

- [ ] **Step 5: Add the migration**

In `unq-cert-issuer/src/unq_cert_issuer/db/migrations.py`, the `MIGRATIONS` tuple currently ends with the `"0003_revocation_certificate_id_nullable"` entry (lines 88-96), closed by `)` on line 97. Add a new entry after it, before the closing `)`:

```python
    (
        "0004_email_settings",
        (
            """
            CREATE TABLE IF NOT EXISTS email_settings (
                id           TINYINT PRIMARY KEY DEFAULT 1,
                from_address VARCHAR(255) NULL,
                from_name    VARCHAR(255) NULL,
                updated_at   DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """,
        ),
    ),
```

- [ ] **Step 6: Update `test_migrations.py` for the new migration**

Adding `"0004_email_settings"` to `MIGRATIONS` makes `test_run_migrations_skips_previously_applied_versions` (in `unq-cert-issuer/tests/test_migrations.py`, lines 35-50) fail, because it asserts `migration_inserts == []` for an "already applied" list that won't include the new migration.

Update the `applied_versions` list passed to `_mock_conn_with_applied` (line 36-40) from:
```python
    conn_factory, conn, cur = _mock_conn_with_applied([
        "0001_issued_certificates",
        "0002_revocation_status",
        "0003_revocation_certificate_id_nullable",
    ])
```
to:
```python
    conn_factory, conn, cur = _mock_conn_with_applied([
        "0001_issued_certificates",
        "0002_revocation_status",
        "0003_revocation_certificate_id_nullable",
        "0004_email_settings",
    ])
```

- [ ] **Step 7: Run the migrations tests**

Run:
```bash
.venv/bin/pytest tests/test_migrations.py -v
```
Expected: both tests PASS.

- [ ] **Step 8: Commit**

```bash
cd unq-cert-issuer
git add src/unq_cert_issuer/db/migrations.py src/unq_cert_issuer/email_settings_repo.py tests/test_migrations.py tests/test_email_settings_repo.py
git commit -m "feat(issuer): add email_settings table migration and override lookup"
```

---

### Task 3: `unq-cert-issuer` — sanitize `from_name` header value

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/mailer.py`
- Test: `unq-cert-issuer/tests/test_mailer.py`

- [ ] **Step 1: Write a failing test for `from_name` sanitization**

In `unq-cert-issuer/tests/test_mailer.py`, append after `test_send_certificate_email_sanitizes_degree_name_with_crlf` (end of file, after line 129):

```python


def test_send_certificate_email_sanitizes_from_name_with_crlf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_from_name="UNQ\r\nBcc: evil@example.com")

    smtp_cls, smtp_instance = _mock_smtp()

    with patch("unq_cert_issuer.mailer.smtplib.SMTP", smtp_cls):
        send_certificate_email(
            settings=settings,
            to_email="alumno@example.com",
            recipient_name="Juan Perez",
            degree_name="Licenciatura en Sistemas",
            pdf_path=pdf_path,
            verify_url="https://localhost:8007/verify?uid=abc-123",
        )

    sent_msg = smtp_instance.send_message.call_args[0][0]
    from_header = sent_msg["From"]
    assert "\r" not in from_header
    assert "\n" not in from_header
    assert "UNQ" in from_header
```

- [ ] **Step 2: Run the test to verify it fails**

Run:
```bash
cd unq-cert-issuer
.venv/bin/pytest tests/test_mailer.py::test_send_certificate_email_sanitizes_from_name_with_crlf -v
```
Expected: FAIL — `from_header` contains `\r\n` (assertion error on `"\r" not in from_header`).

- [ ] **Step 3: Sanitize `smtp_from_name` in `mailer.py`**

In `unq-cert-issuer/src/unq_cert_issuer/mailer.py`, line 28 currently reads:
```python
    msg["From"] = formataddr((settings.smtp_from_name, settings.smtp_from_address))
```

Change to:
```python
    msg["From"] = formataddr((_sanitize_header_value(settings.smtp_from_name), settings.smtp_from_address))
```

- [ ] **Step 4: Run the test to verify it passes**

Run:
```bash
.venv/bin/pytest tests/test_mailer.py -v
```
Expected: all tests in `test_mailer.py` PASS (including the new one).

- [ ] **Step 5: Commit**

```bash
cd unq-cert-issuer
git add src/unq_cert_issuer/mailer.py tests/test_mailer.py
git commit -m "fix(issuer): sanitize from_name header value to prevent header injection"
```

---

### Task 4: `unq-cert-issuer` — apply the sender override when sending certificate emails

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py`
- Test: `unq-cert-issuer/tests/test_microsite_api.py`

- [ ] **Step 1: Make the test fixture's `conn_factory` return "no override" by default**

In `unq-cert-issuer/tests/test_microsite_api.py`, `_make_app` (lines 66-82) currently creates `mock_conn_factory = MagicMock()` with no configured return value. Without configuration, `cur.fetchone()` on it returns a truthy `MagicMock`, which would make `get_email_sender_override` look like it found a row. Configure it to return `None` (matching an empty `email_settings` table, the default state after migration), so all existing send-email tests keep exercising the "no override" / config-fallback path unless a test explicitly overrides it.

Change:
```python
    mock_conn_factory = MagicMock()
```
to:
```python
    mock_conn_factory = MagicMock()
    # Default: email_settings table has no row -> no sender override.
    mock_conn_factory.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value.fetchone.return_value = None
```

- [ ] **Step 2: Write failing tests for the override behavior**

In `unq-cert-issuer/tests/test_microsite_api.py`, append after `test_send_email_502_when_smtp_send_fails` (end of file, after line 563):

```python


def test_send_email_uses_db_override_when_present():
    """POST /{id}/send-email -> uses from_address/from_name override from email_settings table."""
    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"
    body = {"credentialSubject": {"name": "Juan Perez"}, "name": "Licenciatura en Sistemas"}

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary
    mock_repo.get_body_by_id.return_value = body

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = Path(tmpdir) / f"{SAMPLE_UID}.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 dummy")

        settings = _make_settings(signed_certs_dir=tmpdir, verifier_base_url="https://verifier.example.com/")
        app = _make_app(mock_repo, settings=settings)

        with patch("unq_cert_issuer.microsite_routes.send_certificate_email") as mock_send, patch(
            "unq_cert_issuer.microsite_routes.get_email_sender_override",
            return_value=("custom@unq.edu.ar", "Custom Sender"),
        ):
            resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 200
    mock_send.assert_called_once()
    settings.model_copy.assert_called_once_with(
        update={"smtp_from_address": "custom@unq.edu.ar", "smtp_from_name": "Custom Sender"}
    )
    assert mock_send.call_args.kwargs["settings"] == settings.model_copy.return_value


def test_send_email_falls_back_to_config_when_no_override():
    """POST /{id}/send-email -> uses settings as-is when email_settings table has no override."""
    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"
    body = {"credentialSubject": {"name": "Juan Perez"}, "name": "Licenciatura en Sistemas"}

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary
    mock_repo.get_body_by_id.return_value = body

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = Path(tmpdir) / f"{SAMPLE_UID}.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 dummy")

        settings = _make_settings(signed_certs_dir=tmpdir, verifier_base_url="https://verifier.example.com/")
        app = _make_app(mock_repo, settings=settings)

        with patch("unq_cert_issuer.microsite_routes.send_certificate_email") as mock_send:
            resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 200
    mock_send.assert_called_once()
    assert mock_send.call_args.kwargs["settings"] == settings
    settings.model_copy.assert_not_called()


def test_send_email_override_keeps_config_from_name_when_blank():
    """When the DB override has from_address but no from_name, keep config's smtp_from_name."""
    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"
    body = {"credentialSubject": {"name": "Juan Perez"}, "name": "Licenciatura en Sistemas"}

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary
    mock_repo.get_body_by_id.return_value = body

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = Path(tmpdir) / f"{SAMPLE_UID}.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 dummy")

        settings = _make_settings(signed_certs_dir=tmpdir, verifier_base_url="https://verifier.example.com/")
        app = _make_app(mock_repo, settings=settings)

        with patch("unq_cert_issuer.microsite_routes.send_certificate_email") as mock_send, patch(
            "unq_cert_issuer.microsite_routes.get_email_sender_override",
            return_value=("custom@unq.edu.ar", None),
        ):
            resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 200
    mock_send.assert_called_once()
    settings.model_copy.assert_called_once_with(
        update={"smtp_from_address": "custom@unq.edu.ar", "smtp_from_name": settings.smtp_from_name}
    )
```

- [ ] **Step 3: Run the new tests to verify they fail**

Run:
```bash
cd unq-cert-issuer
.venv/bin/pytest tests/test_microsite_api.py -k "override or fallback" -v
```
Expected: all 3 new tests FAIL — `get_email_sender_override` is not imported/used yet, so `settings.model_copy` is never called and `mock_send.call_args.kwargs["settings"]` is always `settings`.

- [ ] **Step 4: Wire the override into `send_certificate_email_endpoint`**

In `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py`, add the import. Line 49 currently:
```python
from .mailer import send_certificate_email
```
Change to:
```python
from .email_settings_repo import get_email_sender_override
from .mailer import send_certificate_email
```

Then update `send_certificate_email_endpoint` (lines 267-314). It currently computes `verify_url` and then has:
```python
    verify_url = f"{settings.verifier_base_url}?uid={verify_uid}"

    try:
        await run_in_threadpool(
            send_certificate_email,
            settings=settings,
            to_email=str(body.email),
            recipient_name=recipient_name,
            degree_name=degree_name,
            pdf_path=pdf_path,
            verify_url=verify_url,
        )
    except (smtplib.SMTPException, OSError):
        raise HTTPException(status_code=502, detail="Could not send email")
```

Change it to:
```python
    verify_url = f"{settings.verifier_base_url}?uid={verify_uid}"

    override_from_address, override_from_name = get_email_sender_override(request.app.state.conn_factory)
    mail_settings = settings
    if override_from_address:
        mail_settings = settings.model_copy(
            update={
                "smtp_from_address": override_from_address,
                "smtp_from_name": override_from_name or settings.smtp_from_name,
            }
        )

    try:
        await run_in_threadpool(
            send_certificate_email,
            settings=mail_settings,
            to_email=str(body.email),
            recipient_name=recipient_name,
            degree_name=degree_name,
            pdf_path=pdf_path,
            verify_url=verify_url,
        )
    except (smtplib.SMTPException, OSError):
        raise HTTPException(status_code=502, detail="Could not send email")
```

- [ ] **Step 5: Run the new tests to verify they pass**

Run:
```bash
.venv/bin/pytest tests/test_microsite_api.py -k "override or fallback" -v
```
Expected: all 3 tests PASS.

- [ ] **Step 6: Run the full `unq-cert-issuer` test suite**

Run:
```bash
.venv/bin/pytest -q
```
Expected: all tests pass, no regressions (101+ existing tests plus the new ones from Tasks 2-4).

- [ ] **Step 7: Commit**

```bash
cd unq-cert-issuer
git add src/unq_cert_issuer/microsite_routes.py tests/test_microsite_api.py
git commit -m "feat(issuer): apply admin-configured sender override when sending certificate emails"
```

---

### Task 5: Frontend — "Configuración de email" section in `UsersPage.tsx`

**Files:**
- Modify: `unq-cert-microsite/frontend/src/api/auth.ts`
- Modify: `unq-cert-microsite/frontend/src/pages/UsersPage.tsx`

- [ ] **Step 1: Add `EmailSettings` type and API functions to `api/auth.ts`**

Append to the end of `unq-cert-microsite/frontend/src/api/auth.ts` (after `updateUserPassword`, line 78):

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

- [ ] **Step 2: Update imports and add state/effect/handler in `UsersPage.tsx`**

In `unq-cert-microsite/frontend/src/pages/UsersPage.tsx`, line 3 currently:
```typescript
import { createUser, deleteUser, listUsers, updateUserPassword } from '../api/auth'
```
Change to:
```typescript
import { createUser, deleteUser, getEmailSettings, listUsers, updateEmailSettings, updateUserPassword } from '../api/auth'
```

After the existing state declarations (lines 10-14):
```typescript
  const [users, setUsers] = useState<AuthUser[]>([])
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [isAdmin, setIsAdmin] = useState(false)
  const [error, setError] = useState<string | null>(null)
```
add:
```typescript
  const [fromAddress, setFromAddress] = useState('')
  const [fromName, setFromName] = useState('')
  const [emailSettingsError, setEmailSettingsError] = useState<string | null>(null)
  const [emailSettingsSaved, setEmailSettingsSaved] = useState(false)
  const [savingEmailSettings, setSavingEmailSettings] = useState(false)
```

After the existing `useEffect` (lines 26-28):
```typescript
  useEffect(() => {
    void refreshUsers()
  }, [])
```
add:
```typescript

  useEffect(() => {
    async function loadEmailSettings() {
      try {
        const data = await getEmailSettings()
        setFromAddress(data.from_address ?? '')
        setFromName(data.from_name ?? '')
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Error'
        setEmailSettingsError(message)
      }
    }
    void loadEmailSettings()
  }, [])
```

After the existing `onSubmit` function (lines 37-50), add a new handler:
```typescript

  async function onSubmitEmailSettings(event: FormEvent) {
    event.preventDefault()
    setEmailSettingsError(null)
    setEmailSettingsSaved(false)
    setSavingEmailSettings(true)
    try {
      const data = await updateEmailSettings({ from_address: fromAddress, from_name: fromName })
      setFromAddress(data.from_address ?? '')
      setFromName(data.from_name ?? '')
      setEmailSettingsSaved(true)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error'
      setEmailSettingsError(message)
    } finally {
      setSavingEmailSettings(false)
    }
  }
```

- [ ] **Step 3: Add the new section to the JSX**

The component's returned JSX currently starts (line 80-82):
```tsx
  return (
    <div className={styles.container}>
      <h2>Usuarios</h2>
```

Insert a new section before `<h2>Usuarios</h2>`:
```tsx
  return (
    <div className={styles.container}>
      <h2>Configuración de email</h2>
      <form onSubmit={onSubmitEmailSettings} className={styles.form}>
        <input
          type="email"
          value={fromAddress}
          onChange={(e) => setFromAddress(e.target.value)}
          required
          placeholder="Correo remitente"
          className={styles.inputCompact}
        />
        <input
          value={fromName}
          onChange={(e) => setFromName(e.target.value)}
          required
          placeholder="Nombre remitente"
          className={styles.inputCompact}
        />
        <button type="submit" disabled={savingEmailSettings}>Guardar</button>
      </form>
      {emailSettingsError ? <p className={styles.error}>{emailSettingsError}</p> : null}
      {emailSettingsSaved ? <p>Configuración guardada correctamente.</p> : null}

      <h2>Usuarios</h2>
```

- [ ] **Step 4: Type-check and build the frontend**

Run:
```bash
cd unq-cert-microsite/frontend
npm run build
```
Expected: `tsc` reports no errors and `vite build` completes successfully.

- [ ] **Step 5: Commit**

```bash
cd unq-cert-microsite/frontend
git add src/api/auth.ts src/pages/UsersPage.tsx
git commit -m "feat(microsite): add admin email sender settings form to Usuarios page"
```

---

## Manual verification (after all tasks)

This is local-stack verification, not part of the automated test suite:

1. Rebuild and recreate `unq-cert-auth`, `unq-cert-issuer`, and `unq-cert-microsite` containers (`docker compose up -d --build --no-deps unq-cert-auth unq-cert-issuer unq-cert-microsite`).
2. Log in as an admin, go to "Usuarios", confirm the "Configuración de email" form loads (empty if `email_settings` has no row).
3. Save a custom from-address/from-name, confirm success message.
4. Send a certificate email (✉️ button on a certificate) and confirm the captured message's `From` header uses the new override (check `/tmp/aiosmtpd.log` or equivalent debug sink).
5. Clear the override back to the `config.yml` defaults if desired by re-entering those values.
