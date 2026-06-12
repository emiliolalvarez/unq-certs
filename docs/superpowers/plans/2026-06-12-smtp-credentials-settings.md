# SMTP Credentials Settings (Admin UI) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the `/users` "Configuración de email" form (`from_address`/`from_name`) with SMTP authentication credentials (`smtp_user`/`smtp_password`), encrypting the password at rest, so `unq-cert-issuer` can use admin-configured SMTP credentials instead of the hardcoded `.env` values, applied immediately without container restarts.

**Architecture:** Single-row `email_settings` table (shared by `unq-cert-auth` and `unq-cert-issuer`) is migrated from `from_address`/`from_name` to `smtp_user`/`smtp_password_encrypted`. `unq-cert-auth` exposes GET/PUT `/v1/auth/settings/email` (admin-only), encrypting the password with Fernet derived from `UNQ_AUTH_SECRET`. `unq-cert-issuer` reads the row at send-time, decrypts the password, and overrides `smtp_user`/`smtp_password`/`smtp_from_address` (using `smtp_user` as the `From:` address) before calling `mailer.send_certificate_email`.

**Tech Stack:** Python (FastAPI, pymysql, `cryptography.fernet.Fernet`, pydantic v2), TypeScript/React, MySQL 8.0.36 (`ADD COLUMN IF NOT EXISTS` / `DROP COLUMN IF EXISTS`).

**Design spec:** `docs/superpowers/specs/2026-06-12-smtp-credentials-settings-design.md`

---

### Task 1: `email_credentials_crypto` module for `unq-cert-auth`

**Files:**
- Create: `unq-cert-auth/src/unq_cert_auth/email_credentials_crypto.py`
- Test: `unq-cert-auth/tests/test_email_credentials_crypto.py`

- [ ] **Step 1: Write the failing test**

```python
from __future__ import annotations

from unq_cert_auth.email_credentials_crypto import decrypt_password, encrypt_password


def test_encrypt_decrypt_roundtrip() -> None:
    secret = "test-secret"
    plaintext = "my-smtp-password-ñ"

    encrypted = encrypt_password(plaintext, secret)

    assert encrypted != plaintext
    assert decrypt_password(encrypted, secret) == plaintext


def test_different_secrets_produce_different_ciphertext() -> None:
    plaintext = "my-smtp-password"

    encrypted_a = encrypt_password(plaintext, "secret-a")
    encrypted_b = encrypt_password(plaintext, "secret-b")

    assert encrypted_a != encrypted_b
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd unq-cert-auth && python -m pytest tests/test_email_credentials_crypto.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'unq_cert_auth.email_credentials_crypto'`

- [ ] **Step 3: Write the implementation**

```python
from __future__ import annotations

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

- [ ] **Step 4: Run test to verify it passes**

Run: `cd unq-cert-auth && python -m pytest tests/test_email_credentials_crypto.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add unq-cert-auth/src/unq_cert_auth/email_credentials_crypto.py unq-cert-auth/tests/test_email_credentials_crypto.py
git commit -m "feat(auth): add email credentials encryption helper"
```

---

### Task 2: `email_credentials_crypto` module for `unq-cert-issuer` (mirror of Task 1)

**Files:**
- Create: `unq-cert-issuer/src/unq_cert_issuer/email_credentials_crypto.py`
- Test: `unq-cert-issuer/tests/test_email_credentials_crypto.py`

- [ ] **Step 1: Write the failing test**

```python
from __future__ import annotations

from unq_cert_issuer.email_credentials_crypto import decrypt_password, encrypt_password


def test_encrypt_decrypt_roundtrip() -> None:
    secret = "test-secret"
    plaintext = "my-smtp-password-ñ"

    encrypted = encrypt_password(plaintext, secret)

    assert encrypted != plaintext
    assert decrypt_password(encrypted, secret) == plaintext


def test_different_secrets_produce_different_ciphertext() -> None:
    plaintext = "my-smtp-password"

    encrypted_a = encrypt_password(plaintext, "secret-a")
    encrypted_b = encrypt_password(plaintext, "secret-b")

    assert encrypted_a != encrypted_b
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd unq-cert-issuer && python -m pytest tests/test_email_credentials_crypto.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'unq_cert_issuer.email_credentials_crypto'`

- [ ] **Step 3: Write the implementation**

```python
from __future__ import annotations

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

- [ ] **Step 4: Run test to verify it passes**

Run: `cd unq-cert-issuer && python -m pytest tests/test_email_credentials_crypto.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add unq-cert-issuer/src/unq_cert_issuer/email_credentials_crypto.py unq-cert-issuer/tests/test_email_credentials_crypto.py
git commit -m "feat(issuer): add email credentials encryption helper"
```

---

### Task 3: `unq-cert-auth` — migrate `email_settings` table schema in `db.py`

**Files:**
- Modify: `unq-cert-auth/src/unq_cert_auth/db.py:44-56`

No new test for this step (DDL is exercised indirectly by Task 5's API tests, which mock `get_conn`/`init_db`). This is a direct schema change.

- [ ] **Step 1: Replace `_create_email_settings_table`**

Current code (lines 44-56):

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

Replace with:

```python
def _create_email_settings_table() -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS email_settings (
        id                      TINYINT PRIMARY KEY DEFAULT 1,
        smtp_user               VARCHAR(255) NULL,
        smtp_password_encrypted TEXT NULL,
        updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )
    """
    alter = """
    ALTER TABLE email_settings
      ADD COLUMN IF NOT EXISTS smtp_user VARCHAR(255) NULL,
      ADD COLUMN IF NOT EXISTS smtp_password_encrypted TEXT NULL,
      DROP COLUMN IF EXISTS from_address,
      DROP COLUMN IF EXISTS from_name
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)
            cur.execute(alter)
        conn.commit()
```

- [ ] **Step 2: Commit**

```bash
git add unq-cert-auth/src/unq_cert_auth/db.py
git commit -m "feat(auth): migrate email_settings table to smtp_user/smtp_password_encrypted"
```

---

### Task 4: `unq-cert-auth` — `EmailSettings` dataclass and `EmailSettingsRepository`

**Files:**
- Modify: `unq-cert-auth/src/unq_cert_auth/repository.py:96-129`
- Create: `unq-cert-auth/tests/test_email_settings_repository.py`

- [ ] **Step 1: Write the failing repository tests**

```python
from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_auth.repository import EmailSettingsRepository


def _make_conn_factory(fetchone_result: dict | None) -> MagicMock:
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_result

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return MagicMock(return_value=conn)


def test_get_returns_none_values_when_no_row() -> None:
    repo = EmailSettingsRepository(conn_factory=_make_conn_factory(None))

    result = repo.get()

    assert result.smtp_user is None
    assert result.smtp_password_encrypted is None


def test_get_returns_row_values() -> None:
    repo = EmailSettingsRepository(
        conn_factory=_make_conn_factory({"smtp_user": "matias@unq.edu.ar", "smtp_password_encrypted": "enc-token"})
    )

    result = repo.get()

    assert result.smtp_user == "matias@unq.edu.ar"
    assert result.smtp_password_encrypted == "enc-token"


def test_upsert_with_password_returns_provided_values() -> None:
    repo = EmailSettingsRepository(conn_factory=_make_conn_factory(None))

    result = repo.upsert(smtp_user="matias@unq.edu.ar", smtp_password_encrypted="enc-token")

    assert result.smtp_user == "matias@unq.edu.ar"
    assert result.smtp_password_encrypted == "enc-token"


def test_upsert_without_password_keeps_existing_encrypted_password() -> None:
    repo = EmailSettingsRepository(
        conn_factory=_make_conn_factory({"smtp_user": "old@unq.edu.ar", "smtp_password_encrypted": "existing-token"})
    )

    result = repo.upsert(smtp_user="new@unq.edu.ar", smtp_password_encrypted=None)

    assert result.smtp_user == "new@unq.edu.ar"
    assert result.smtp_password_encrypted == "existing-token"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd unq-cert-auth && python -m pytest tests/test_email_settings_repository.py -v`
Expected: FAIL — `EmailSettings`/`EmailSettingsRepository` still use `from_address`/`from_name`, so `repo.get().smtp_user` raises `AttributeError`, and `upsert(smtp_user=..., smtp_password_encrypted=...)` raises `TypeError` (unexpected keyword arguments).

- [ ] **Step 3: Replace the dataclass and repository**

Current code (`unq-cert-auth/src/unq_cert_auth/repository.py:96-129`):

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

Replace with:

```python
@dataclass
class EmailSettings:
    smtp_user: str | None
    smtp_password_encrypted: str | None


class EmailSettingsRepository:
    def __init__(self, conn_factory: ConnFactory) -> None:
        self._conn_factory = conn_factory

    def get(self) -> EmailSettings:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT smtp_user, smtp_password_encrypted FROM email_settings WHERE id = 1")
                row = cur.fetchone()
        if row is None:
            return EmailSettings(smtp_user=None, smtp_password_encrypted=None)
        return EmailSettings(smtp_user=row["smtp_user"], smtp_password_encrypted=row["smtp_password_encrypted"])

    def upsert(self, smtp_user: str, smtp_password_encrypted: str | None) -> EmailSettings:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                if smtp_password_encrypted is None:
                    cur.execute(
                        """
                        INSERT INTO email_settings (id, smtp_user, smtp_password_encrypted)
                        VALUES (1, %s, NULL)
                        ON DUPLICATE KEY UPDATE
                            smtp_user = VALUES(smtp_user)
                        """,
                        (smtp_user,),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO email_settings (id, smtp_user, smtp_password_encrypted)
                        VALUES (1, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            smtp_user = VALUES(smtp_user),
                            smtp_password_encrypted = VALUES(smtp_password_encrypted)
                        """,
                        (smtp_user, smtp_password_encrypted),
                    )
            conn.commit()
        if smtp_password_encrypted is None:
            existing = self.get()
            return EmailSettings(smtp_user=smtp_user, smtp_password_encrypted=existing.smtp_password_encrypted)
        return EmailSettings(smtp_user=smtp_user, smtp_password_encrypted=smtp_password_encrypted)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd unq-cert-auth && python -m pytest tests/test_email_settings_repository.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: Commit**

```bash
git add unq-cert-auth/src/unq_cert_auth/repository.py unq-cert-auth/tests/test_email_settings_repository.py
git commit -m "feat(auth): rework EmailSettingsRepository for smtp credentials"
```

---

### Task 5: `unq-cert-auth` — `main.py` endpoints and `test_auth.py` rewrite

**Files:**
- Modify: `unq-cert-auth/src/unq_cert_auth/main.py:1-19, 43-58, 253-273`
- Modify: `unq-cert-auth/tests/test_auth.py:363-425` (`TestEmailSettings` class)

- [ ] **Step 1: Rewrite `TestEmailSettings` (failing test first)**

Replace `unq-cert-auth/tests/test_auth.py:363-425` entirely with:

```python
class TestEmailSettings:
    def test_get_requires_auth(self, client: TestClient) -> None:
        resp = client.get("/v1/auth/settings/email")
        assert resp.status_code == 401

    def test_get_requires_admin(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=False, user_id=2)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 403

    def test_get_no_row_returns_defaults(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": None, "smtp_password_set": False}

    def test_get_existing_row(self, client: TestClient) -> None:
        FakeCursor.fetchone_result = {
            "smtp_user": "matias.tixeira@unq.edu.ar",
            "smtp_password_encrypted": "encrypted-token",
        }
        token = _make_token("test-secret", is_admin=True)
        resp = client.get("/v1/auth/settings/email", cookies={"unq_session": token})
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password_set": True}

    def test_put_requires_admin(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=False, user_id=2)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password": "secret-pw"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 403

    def test_put_first_save_with_password_succeeds(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password": "secret-pw"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password_set": True}

    def test_put_first_save_without_password_returns_422(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "matias.tixeira@unq.edu.ar", "smtp_password": ""},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 422

    def test_put_invalid_email_returns_422(self, client: TestClient) -> None:
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "not-an-email", "smtp_password": "secret-pw"},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 422

    def test_put_empty_password_keeps_existing_encrypted_password(self, client: TestClient) -> None:
        FakeCursor.fetchone_result = {
            "smtp_user": "old-user@unq.edu.ar",
            "smtp_password_encrypted": "existing-token",
        }
        token = _make_token("test-secret", is_admin=True)
        resp = client.put(
            "/v1/auth/settings/email",
            json={"smtp_user": "new-user@unq.edu.ar", "smtp_password": ""},
            cookies={"unq_session": token},
        )
        assert resp.status_code == 200
        assert resp.json() == {"smtp_user": "new-user@unq.edu.ar", "smtp_password_set": True}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd unq-cert-auth && python -m pytest tests/test_auth.py -v -k TestEmailSettings`
Expected: FAIL — `EmailSettingsView`/`UpdateEmailSettingsRequest` and the GET/PUT handlers still use `from_address`/`from_name`, so request bodies are rejected with 422 (unexpected/missing fields) and responses don't match.

- [ ] **Step 3: Update imports (lines 1-19)**

Current:

```python
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Cookie, FastAPI, HTTPException, Request, Response, status
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field, field_validator

from .config import AuthSettings
from .db import get_conn, init_db
from .repository import EmailSettingsRepository, UserRepository
```

Replace with:

```python
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Cookie, FastAPI, HTTPException, Request, Response, status
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field

from .config import AuthSettings
from .db import get_conn, init_db
from .email_credentials_crypto import encrypt_password
from .repository import EmailSettingsRepository, UserRepository
```

- [ ] **Step 4: Replace `EmailSettingsView` and `UpdateEmailSettingsRequest` (lines 43-58)**

Current:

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

Replace with:

```python
class EmailSettingsView(BaseModel):
    smtp_user: str | None
    smtp_password_set: bool


class UpdateEmailSettingsRequest(BaseModel):
    smtp_user: EmailStr
    smtp_password: str = ""
```

- [ ] **Step 5: Replace GET/PUT endpoints (lines 253-273)**

Current:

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

Replace with:

```python
@app.get("/v1/auth/settings/email", response_model=EmailSettingsView)
async def get_email_settings(
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> EmailSettingsView:
    require_admin(request, unq_session)
    repo = build_email_settings_repo(request)
    settings = repo.get()
    return EmailSettingsView(
        smtp_user=settings.smtp_user,
        smtp_password_set=settings.smtp_password_encrypted is not None,
    )


@app.put("/v1/auth/settings/email", response_model=EmailSettingsView)
async def update_email_settings(
    body: UpdateEmailSettingsRequest,
    request: Request,
    unq_session: str | None = Cookie(default=None),
) -> EmailSettingsView:
    require_admin(request, unq_session)
    repo = build_email_settings_repo(request)
    current = repo.get()
    if not body.smtp_password and current.smtp_password_encrypted is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="smtp_password is required when no password has been configured yet",
        )
    encrypted_password = (
        encrypt_password(body.smtp_password, request.app.state.settings.auth_secret)
        if body.smtp_password
        else None
    )
    settings = repo.upsert(smtp_user=str(body.smtp_user), smtp_password_encrypted=encrypted_password)
    return EmailSettingsView(
        smtp_user=settings.smtp_user,
        smtp_password_set=settings.smtp_password_encrypted is not None,
    )
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `cd unq-cert-auth && python -m pytest tests/test_auth.py -v -k TestEmailSettings`
Expected: PASS (9 passed)

- [ ] **Step 7: Run the full `unq-cert-auth` test suite**

Run: `cd unq-cert-auth && python -m pytest -v`
Expected: All tests pass (no regressions in other classes).

- [ ] **Step 8: Commit**

```bash
git add unq-cert-auth/src/unq_cert_auth/main.py unq-cert-auth/tests/test_auth.py
git commit -m "feat(auth): replace email sender settings API with smtp credentials"
```

---

### Task 6: `docker-compose.yml` — share `UNQ_AUTH_SECRET` with `unq-cert-issuer`

**Files:**
- Modify: `docker-compose.yml:82-88`

- [ ] **Step 1: Add `UNQ_ISSUER_AUTH_SECRET` to the `unq-cert-issuer` service environment**

Current (`docker-compose.yml:82-88`):

```yaml
    environment:
      UNQ_CONFIG_PATH: "/config/config.yml"
      BLOCKCHAIN_RPC_ACCESS_TOKEN: "${BLOCKCHAIN_RPC_ACCESS_TOKEN:-}"
      UNQ_ISSUER_RABBITMQ_URL: "amqp://${RABBITMQ_USER}:${RABBITMQ_PASSWORD}@unq-cert-rabbitmq:5672/"
      UNQ_ISSUER_MYSQL_PASSWORD: "${MYSQL_PASSWORD}"
      UNQ_ISSUER_SMTP_USER: "${SMTP_USER:-}"
      UNQ_ISSUER_SMTP_PASSWORD: "${SMTP_PASSWORD:-}"
```

Replace with:

```yaml
    environment:
      UNQ_CONFIG_PATH: "/config/config.yml"
      BLOCKCHAIN_RPC_ACCESS_TOKEN: "${BLOCKCHAIN_RPC_ACCESS_TOKEN:-}"
      UNQ_ISSUER_RABBITMQ_URL: "amqp://${RABBITMQ_USER}:${RABBITMQ_PASSWORD}@unq-cert-rabbitmq:5672/"
      UNQ_ISSUER_MYSQL_PASSWORD: "${MYSQL_PASSWORD}"
      UNQ_ISSUER_SMTP_USER: "${SMTP_USER:-}"
      UNQ_ISSUER_SMTP_PASSWORD: "${SMTP_PASSWORD:-}"
      UNQ_ISSUER_AUTH_SECRET: "${UNQ_AUTH_SECRET}"
```

- [ ] **Step 2: Commit**

```bash
git add docker-compose.yml
git commit -m "feat: share UNQ_AUTH_SECRET with unq-cert-issuer"
```

---

### Task 7: `unq-cert-issuer` — add `auth_secret` to `IssuerSettings`

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/config.py:151-159`

- [ ] **Step 1: Add the `auth_secret` field**

Current (`unq-cert-issuer/src/unq_cert_issuer/config.py:151-159`):

```python
    # Email / SMTP
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_use_tls: bool = True
    smtp_from_address: str = ""
    smtp_from_name: str = "Universidad Nacional de Quilmes"
    smtp_user: str = ""
    smtp_password: str = ""

    model_config = {"env_prefix": "UNQ_ISSUER_", "env_file": ".env", "env_file_encoding": "utf-8"}
```

Replace with:

```python
    # Email / SMTP
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_use_tls: bool = True
    smtp_from_address: str = ""
    smtp_from_name: str = "Universidad Nacional de Quilmes"
    smtp_user: str = ""
    smtp_password: str = ""

    # Auth (shared secret used to decrypt email_settings.smtp_password_encrypted)
    auth_secret: str = ""

    model_config = {"env_prefix": "UNQ_ISSUER_", "env_file": ".env", "env_file_encoding": "utf-8"}
```

- [ ] **Step 2: Commit**

```bash
git add unq-cert-issuer/src/unq_cert_issuer/config.py
git commit -m "feat(issuer): add auth_secret setting for email credential decryption"
```

---

### Task 8: `unq-cert-issuer` — migration `0005_email_settings_smtp_credentials`

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/db/migrations.py:97-110`
- Modify: `unq-cert-issuer/tests/test_migrations.py:35-51`

- [ ] **Step 1: Update the failing test's applied-versions list**

In `unq-cert-issuer/tests/test_migrations.py`, current `test_run_migrations_skips_previously_applied_versions` (lines 35-51):

```python
def test_run_migrations_skips_previously_applied_versions() -> None:
    conn_factory, conn, cur = _mock_conn_with_applied([
        "0001_issued_certificates",
        "0002_revocation_status",
        "0003_revocation_certificate_id_nullable",
        "0004_email_settings",
    ])

    run_migrations(conn_factory)

    conn.commit.assert_called_once()
    migration_inserts = [
        call_args
        for call_args in cur.execute.call_args_list
        if "INSERT INTO schema_migrations" in call_args[0][0]
    ]
    assert migration_inserts == []
```

Replace the `applied_versions` list with:

```python
def test_run_migrations_skips_previously_applied_versions() -> None:
    conn_factory, conn, cur = _mock_conn_with_applied([
        "0001_issued_certificates",
        "0002_revocation_status",
        "0003_revocation_certificate_id_nullable",
        "0004_email_settings",
        "0005_email_settings_smtp_credentials",
    ])

    run_migrations(conn_factory)

    conn.commit.assert_called_once()
    migration_inserts = [
        call_args
        for call_args in cur.execute.call_args_list
        if "INSERT INTO schema_migrations" in call_args[0][0]
    ]
    assert migration_inserts == []
```

- [ ] **Step 2: Run tests to verify behavior before the migration is added**

Run: `cd unq-cert-issuer && python -m pytest tests/test_migrations.py -v`
Expected: `test_run_migrations_skips_previously_applied_versions` still PASSES (the new version string just isn't in `MIGRATIONS` yet, so it has no effect — this step confirms the baseline before Step 3). `test_run_migrations_applies_all_when_empty_db` also PASSES.

- [ ] **Step 3: Update `0004_email_settings` schema and add `0005_email_settings_smtp_credentials`**

Current (`unq-cert-issuer/src/unq_cert_issuer/db/migrations.py:97-110`):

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
)
```

Replace with:

```python
    (
        "0004_email_settings",
        (
            """
            CREATE TABLE IF NOT EXISTS email_settings (
                id                      TINYINT PRIMARY KEY DEFAULT 1,
                smtp_user               VARCHAR(255) NULL,
                smtp_password_encrypted TEXT NULL,
                updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """,
        ),
    ),
    (
        "0005_email_settings_smtp_credentials",
        (
            """
            ALTER TABLE email_settings
              ADD COLUMN IF NOT EXISTS smtp_user VARCHAR(255) NULL,
              ADD COLUMN IF NOT EXISTS smtp_password_encrypted TEXT NULL,
              DROP COLUMN IF EXISTS from_address,
              DROP COLUMN IF EXISTS from_name
            """,
        ),
    ),
)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd unq-cert-issuer && python -m pytest tests/test_migrations.py -v`
Expected: PASS (2 passed) — `test_run_migrations_applies_all_when_empty_db` now applies 5 migrations including 0005; `test_run_migrations_skips_previously_applied_versions` confirms 0005 is skipped when already recorded.

- [ ] **Step 5: Commit**

```bash
git add unq-cert-issuer/src/unq_cert_issuer/db/migrations.py unq-cert-issuer/tests/test_migrations.py
git commit -m "feat(issuer): add migration 0005_email_settings_smtp_credentials"
```

---

### Task 9: `unq-cert-issuer` — rename `email_settings_repo.get_email_sender_override` to `get_smtp_credentials_override`

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/email_settings_repo.py`
- Modify: `unq-cert-issuer/tests/test_email_settings_repo.py`

- [ ] **Step 1: Rewrite the failing test**

Replace `unq-cert-issuer/tests/test_email_settings_repo.py` entirely with:

```python
from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_issuer.email_settings_repo import get_smtp_credentials_override


def _make_conn_factory(fetchone_result: dict | None) -> MagicMock:
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_result

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return MagicMock(return_value=conn)


def test_get_smtp_credentials_override_returns_none_when_no_row() -> None:
    conn_factory = _make_conn_factory(None)

    result = get_smtp_credentials_override(conn_factory)

    assert result == (None, None)


def test_get_smtp_credentials_override_returns_row_values() -> None:
    conn_factory = _make_conn_factory(
        {"smtp_user": "custom@unq.edu.ar", "smtp_password_encrypted": "encrypted-token"}
    )

    result = get_smtp_credentials_override(conn_factory)

    assert result == ("custom@unq.edu.ar", "encrypted-token")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd unq-cert-issuer && python -m pytest tests/test_email_settings_repo.py -v`
Expected: FAIL with `ImportError: cannot import name 'get_smtp_credentials_override'`

- [ ] **Step 3: Rewrite `email_settings_repo.py`**

Current (`unq-cert-issuer/src/unq_cert_issuer/email_settings_repo.py`):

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

Replace with:

```python
from __future__ import annotations

from typing import Callable

import pymysql

ConnFactory = Callable[[], pymysql.Connection]


def get_smtp_credentials_override(conn_factory: ConnFactory) -> tuple[str | None, str | None]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT smtp_user, smtp_password_encrypted FROM email_settings WHERE id = 1")
            row = cur.fetchone()
    if row is None:
        return None, None
    return row["smtp_user"], row["smtp_password_encrypted"]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd unq-cert-issuer && python -m pytest tests/test_email_settings_repo.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add unq-cert-issuer/src/unq_cert_issuer/email_settings_repo.py unq-cert-issuer/tests/test_email_settings_repo.py
git commit -m "feat(issuer): rename email sender override lookup to smtp credentials override"
```

---

### Task 10: `unq-cert-issuer` — `microsite_routes.py` override logic and `test_microsite_api.py` rewrite

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py:49-50, 302-310`
- Modify: `unq-cert-issuer/tests/test_microsite_api.py` (imports, `_make_settings`, lines ~567-665)

- [ ] **Step 1: Add `auth_secret` to the test settings factory and import `encrypt_password`**

In `unq-cert-issuer/tests/test_microsite_api.py`, add this import alongside the existing ones near the top of the file (after `from unq_cert_issuer.microsite_routes import router`):

```python
from unq_cert_issuer.email_credentials_crypto import encrypt_password
```

Current `_make_settings` (lines 48-63):

```python
def _make_settings(
    signed_certs_dir: str = "/tmp/test_certs",
    verifier_base_url: str = "https://localhost:8002/index.html",
    smtp_host: str = "smtp.test.com",
) -> MagicMock:
    settings = MagicMock()
    settings.signed_certs_dir = signed_certs_dir
    settings.verifier_base_url = verifier_base_url
    settings.smtp_host = smtp_host
    settings.smtp_port = 587
    settings.smtp_use_tls = True
    settings.smtp_from_address = "no-reply@unq.edu.ar"
    settings.smtp_from_name = "Universidad Nacional de Quilmes"
    settings.smtp_user = ""
    settings.smtp_password = ""
    return settings
```

Replace with:

```python
def _make_settings(
    signed_certs_dir: str = "/tmp/test_certs",
    verifier_base_url: str = "https://localhost:8002/index.html",
    smtp_host: str = "smtp.test.com",
) -> MagicMock:
    settings = MagicMock()
    settings.signed_certs_dir = signed_certs_dir
    settings.verifier_base_url = verifier_base_url
    settings.smtp_host = smtp_host
    settings.smtp_port = 587
    settings.smtp_use_tls = True
    settings.smtp_from_address = "no-reply@unq.edu.ar"
    settings.smtp_from_name = "Universidad Nacional de Quilmes"
    settings.smtp_user = ""
    settings.smtp_password = ""
    settings.auth_secret = ""
    return settings
```

- [ ] **Step 2: Rewrite the override tests (failing first)**

Replace `test_send_email_uses_db_override_when_present`, `test_send_email_falls_back_to_config_when_no_override`, and `test_send_email_override_keeps_config_from_name_when_blank` (current lines ~567-665) entirely with:

```python
def test_send_email_uses_smtp_credentials_override_when_present():
    """POST /{id}/send-email -> uses smtp_user/decrypted smtp_password override from email_settings table."""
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
        settings.auth_secret = "test-secret"
        app = _make_app(mock_repo, settings=settings)

        encrypted_password = encrypt_password("custom-smtp-pass", "test-secret")

        with patch("unq_cert_issuer.microsite_routes.send_certificate_email") as mock_send, patch(
            "unq_cert_issuer.microsite_routes.get_smtp_credentials_override",
            return_value=("custom@unq.edu.ar", encrypted_password),
        ):
            resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 200
    mock_send.assert_called_once()
    settings.model_copy.assert_called_once_with(
        update={
            "smtp_user": "custom@unq.edu.ar",
            "smtp_password": "custom-smtp-pass",
            "smtp_from_address": "custom@unq.edu.ar",
        }
    )
    assert mock_send.call_args.kwargs["settings"] == settings.model_copy.return_value


def test_send_email_falls_back_to_config_when_no_override():
    """POST /{id}/send-email -> uses settings as-is when email_settings table has no row."""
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


def test_send_email_ignores_override_when_password_missing():
    """POST /{id}/send-email -> falls back to config when email_settings has smtp_user but no encrypted password."""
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
        settings.auth_secret = "test-secret"
        app = _make_app(mock_repo, settings=settings)

        with patch("unq_cert_issuer.microsite_routes.send_certificate_email") as mock_send, patch(
            "unq_cert_issuer.microsite_routes.get_smtp_credentials_override",
            return_value=("custom@unq.edu.ar", None),
        ):
            resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 200
    mock_send.assert_called_once()
    assert mock_send.call_args.kwargs["settings"] == settings
    settings.model_copy.assert_not_called()
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd unq-cert-issuer && python -m pytest tests/test_microsite_api.py -v -k send_email`
Expected: FAIL — `microsite_routes` still imports `get_email_sender_override` and has no `get_smtp_credentials_override` to patch (`AttributeError`/`ImportError` when patching).

- [ ] **Step 4: Update `microsite_routes.py` import and override logic**

Current import (`unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py:49-50`):

```python
from .email_settings_repo import get_email_sender_override
from .mailer import send_certificate_email
```

Replace with:

```python
from .email_credentials_crypto import decrypt_password
from .email_settings_repo import get_smtp_credentials_override
from .mailer import send_certificate_email
```

Current override logic (`unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py:302-310`):

```python
    override_from_address, override_from_name = get_email_sender_override(request.app.state.conn_factory)
    mail_settings = settings
    if override_from_address:
        mail_settings = settings.model_copy(
            update={
                "smtp_from_address": override_from_address,
                "smtp_from_name": override_from_name or settings.smtp_from_name,
            }
        )
```

Replace with:

```python
    override_smtp_user, override_smtp_password_encrypted = get_smtp_credentials_override(
        request.app.state.conn_factory
    )
    mail_settings = settings
    if override_smtp_user and override_smtp_password_encrypted:
        decrypted_password = decrypt_password(override_smtp_password_encrypted, settings.auth_secret)
        mail_settings = settings.model_copy(
            update={
                "smtp_user": override_smtp_user,
                "smtp_password": decrypted_password,
                "smtp_from_address": override_smtp_user,
            }
        )
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd unq-cert-issuer && python -m pytest tests/test_microsite_api.py -v -k send_email`
Expected: PASS (all `send_email` tests pass)

- [ ] **Step 6: Run the full `unq-cert-issuer` test suite**

Run: `cd unq-cert-issuer && python -m pytest -v`
Expected: All tests pass (no regressions in `test_mailer.py`, `test_migrations.py`, `test_email_settings_repo.py`, etc.)

- [ ] **Step 7: Commit**

```bash
git add unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py unq-cert-issuer/tests/test_microsite_api.py
git commit -m "feat(issuer): send certificate emails using smtp credentials override"
```

---

### Task 11: Frontend — `api/auth.ts` `EmailSettings` interface

**Files:**
- Modify: `unq-cert-microsite/frontend/src/api/auth.ts:79-102`

- [ ] **Step 1: Replace the `EmailSettings` interface and functions**

Current (`unq-cert-microsite/frontend/src/api/auth.ts:79-102`):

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

Replace with:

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

- [ ] **Step 2: Commit**

```bash
git add unq-cert-microsite/frontend/src/api/auth.ts
git commit -m "feat(frontend): switch email settings API client to smtp credentials"
```

---

### Task 12: Frontend — `UsersPage.tsx` form rewrite

**Files:**
- Modify: `unq-cert-microsite/frontend/src/pages/UsersPage.tsx`

- [ ] **Step 1: Replace state declarations (lines 15-19)**

Current:

```typescript
  const [fromAddress, setFromAddress] = useState('')
  const [fromName, setFromName] = useState('')
  const [emailSettingsError, setEmailSettingsError] = useState<string | null>(null)
  const [emailSettingsSaved, setEmailSettingsSaved] = useState(false)
  const [savingEmailSettings, setSavingEmailSettings] = useState(false)
```

Replace with:

```typescript
  const [smtpUser, setSmtpUser] = useState('')
  const [smtpPassword, setSmtpPassword] = useState('')
  const [smtpPasswordSet, setSmtpPasswordSet] = useState(false)
  const [emailSettingsError, setEmailSettingsError] = useState<string | null>(null)
  const [emailSettingsSaved, setEmailSettingsSaved] = useState(false)
  const [savingEmailSettings, setSavingEmailSettings] = useState(false)
```

- [ ] **Step 2: Replace the `loadEmailSettings` effect (lines 35-47)**

Current:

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

Replace with:

```typescript
  useEffect(() => {
    async function loadEmailSettings() {
      try {
        const data = await getEmailSettings()
        setSmtpUser(data.smtp_user ?? '')
        setSmtpPasswordSet(data.smtp_password_set)
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Error'
        setEmailSettingsError(message)
      }
    }
    void loadEmailSettings()
  }, [])
```

- [ ] **Step 3: Replace `onSubmitEmailSettings` (lines 71-87)**

Current:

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

Replace with:

```typescript
  async function onSubmitEmailSettings(event: FormEvent) {
    event.preventDefault()
    setEmailSettingsError(null)
    setEmailSettingsSaved(false)
    setSavingEmailSettings(true)
    try {
      const data = await updateEmailSettings({ smtp_user: smtpUser, smtp_password: smtpPassword })
      setSmtpUser(data.smtp_user ?? '')
      setSmtpPasswordSet(data.smtp_password_set)
      setSmtpPassword('')
      setEmailSettingsSaved(true)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error'
      setEmailSettingsError(message)
    } finally {
      setSavingEmailSettings(false)
    }
  }
```

- [ ] **Step 4: Replace the "Configuración de email" form (lines 119-139)**

Current:

```typescript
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
```

Replace with:

```typescript
      <h2>Configuración de email</h2>
      <form onSubmit={onSubmitEmailSettings} className={styles.form}>
        <input
          type="email"
          value={smtpUser}
          onChange={(e) => setSmtpUser(e.target.value)}
          required
          placeholder="Usuario SMTP"
          className={styles.inputCompact}
        />
        <input
          type="password"
          value={smtpPassword}
          onChange={(e) => setSmtpPassword(e.target.value)}
          required={!smtpPasswordSet}
          placeholder={smtpPasswordSet ? '(sin cambios)' : 'Contraseña SMTP'}
          className={styles.inputCompact}
        />
        <button type="submit" disabled={savingEmailSettings}>Guardar</button>
      </form>
      {emailSettingsError ? <p className={styles.error}>{emailSettingsError}</p> : null}
      {emailSettingsSaved ? <p>Configuración guardada correctamente.</p> : null}
```

- [ ] **Step 5: Type-check and build the frontend**

Run: `cd unq-cert-microsite/frontend && npx tsc --noEmit && npm run build`
Expected: No type errors, build succeeds.

- [ ] **Step 6: Commit**

```bash
git add unq-cert-microsite/frontend/src/pages/UsersPage.tsx
git commit -m "feat(frontend): replace email sender form with smtp credentials form"
```

---

### Task 13: Final verification

- [ ] **Step 1: Run the full `unq-cert-auth` test suite**

Run: `cd unq-cert-auth && python -m pytest -v`
Expected: All tests pass.

- [ ] **Step 2: Run the full `unq-cert-issuer` test suite**

Run: `cd unq-cert-issuer && python -m pytest -v`
Expected: All tests pass.

- [ ] **Step 3: Run frontend type-check and build**

Run: `cd unq-cert-microsite/frontend && npx tsc --noEmit && npm run build`
Expected: No errors.

- [ ] **Step 4: Note manual deployment step (not part of automated tests)**

Once merged, the user must rebuild `unq-cert-auth`, `unq-cert-issuer`, and `unq-cert-microsite` containers (via `!sudo docker compose up -d --build`) for the new schema migration, `UNQ_ISSUER_AUTH_SECRET` env var, and frontend changes to take effect. After rebuild, the admin should re-enter the SMTP credentials at `/users` (the old `from_address`/`from_name` row will have those columns dropped by the migration).
