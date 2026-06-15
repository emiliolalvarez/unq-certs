# Send Certificate by Email Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a button on the microsite's `/certificates` page that lets an admin send an issued certificate (PDF attached + verification link) to an email address.

**Architecture:** A new `POST /v1/microsite/certificates/{cert_id}/send-email` endpoint in `unq-cert-issuer` (FastAPI) builds the email via a new `mailer.py` module (stdlib `smtplib` + `email.message.EmailMessage`) using SMTP settings added to `IssuerSettings`/`config.yml`/`.env`. The frontend (`unq-cert-microsite`) gets a new `sendCertificateEmail()` API call and a ✉️ button in `ActionIcons.tsx` on the certificates list, following the existing `handleRevoke` prompt/alert pattern. No nginx changes needed (`/v1/microsite/*` is already a prefix-match proxy).

**Tech Stack:** Python 3.12, FastAPI, pydantic / pydantic-settings, smtplib (stdlib), pytest, React + TypeScript, vite.

**Reference spec:** `docs/superpowers/specs/2026-06-10-send-certificate-email-design.md`

**IMPORTANT — do not push to GitHub.** Local commits are fine (and required per task), but never run `git push` or create PRs/branches on the remote for this work unless the user explicitly asks for it in that turn.

---

## Task 1: Set up local Python dev environment for unq-cert-issuer tests

No docker access is available in this environment, so backend tests run via a local virtualenv. `unq-cert-issuer/.venv/` is already covered by `.gitignore` (`**/.venv/`).

**Files:**
- None (environment setup only — no commit for this task)

- [ ] **Step 1: Create the virtualenv and install the package with dev dependencies**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs/unq-cert-issuer
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[dev]"
```

- [ ] **Step 2: Run the existing test suite to confirm a clean baseline**

Run: `.venv/bin/pytest -q`
Expected: all existing tests PASS (no failures). If any test fails for reasons unrelated to this feature, stop and report — do not proceed until the baseline is green.

---

## Task 2: Add SMTP settings to IssuerSettings + config.yml mapping

**Files:**
- Modify: `unq-cert-issuer/src/unq_cert_issuer/config.py`
- Test: `unq-cert-issuer/tests/test_config.py`

- [ ] **Step 1: Write the failing tests**

Append to `unq-cert-issuer/tests/test_config.py`:

```python
def test_email_yaml_settings_mapped_to_smtp_fields(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "email:\n"
        "  smtp_host: smtp.example.com\n"
        "  smtp_port: 2525\n"
        "  smtp_use_tls: false\n"
        "  from_address: no-reply@example.com\n"
        "  from_name: Example University\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    settings = IssuerSettings()

    assert settings.smtp_host == "smtp.example.com"
    assert settings.smtp_port == 2525
    assert settings.smtp_use_tls is False
    assert settings.smtp_from_address == "no-reply@example.com"
    assert settings.smtp_from_name == "Example University"


def test_smtp_defaults_when_no_email_section(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    settings = IssuerSettings()

    assert settings.smtp_host == ""
    assert settings.smtp_port == 587
    assert settings.smtp_use_tls is True
    assert settings.smtp_from_name == "Universidad Nacional de Quilmes"
    assert settings.smtp_user == ""
    assert settings.smtp_password == ""


def test_smtp_credentials_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))
    monkeypatch.setenv("UNQ_ISSUER_SMTP_USER", "smtp-user")
    monkeypatch.setenv("UNQ_ISSUER_SMTP_PASSWORD", "smtp-pass")

    settings = IssuerSettings()

    assert settings.smtp_user == "smtp-user"
    assert settings.smtp_password == "smtp-pass"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_config.py -k smtp -v`
Expected: FAIL with `AttributeError: 'IssuerSettings' object has no attribute 'smtp_host'` (or similar) for all three new tests.

- [ ] **Step 3: Add the SMTP fields to IssuerSettings**

In `unq-cert-issuer/src/unq_cert_issuer/config.py`, add new fields right after `revocation_base_url` (line 138):

```python
    # Revocation
    revocation_list_capacity: int = 100000
    revocation_base_url: str = "https://localhost:8005/status/revocation"

    # Email / SMTP
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_use_tls: bool = True
    smtp_from_address: str = ""
    smtp_from_name: str = "Universidad Nacional de Quilmes"
    smtp_user: str = ""
    smtp_password: str = ""
```

- [ ] **Step 4: Map the `email:` yaml section in `_issuer_yaml_settings()`**

In `unq-cert-issuer/src/unq_cert_issuer/config.py`, in `_issuer_yaml_settings()`, add a mapping for the `email` section right before `return out` (currently line 80):

```python
    email = data.get("email", {}) or {}
    for src_key, target_key in (
        ("smtp_host", "smtp_host"),
        ("smtp_port", "smtp_port"),
        ("smtp_use_tls", "smtp_use_tls"),
        ("from_address", "smtp_from_address"),
        ("from_name", "smtp_from_name"),
    ):
        if src_key in email:
            out[target_key] = email[src_key]
    return out
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_config.py -v`
Expected: all tests PASS, including the 3 new ones.

- [ ] **Step 6: Commit**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs
git add unq-cert-issuer/src/unq_cert_issuer/config.py unq-cert-issuer/tests/test_config.py
git commit -m "feat(issuer): add SMTP settings to IssuerSettings"
```

---

## Task 3: Create mailer.py module for sending certificate emails

**Files:**
- Create: `unq-cert-issuer/src/unq_cert_issuer/mailer.py`
- Test: `unq-cert-issuer/tests/test_mailer.py`

- [ ] **Step 1: Write the failing tests**

Create `unq-cert-issuer/tests/test_mailer.py`:

```python
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from unq_cert_issuer.mailer import send_certificate_email


def _make_settings(**overrides) -> MagicMock:
    settings = MagicMock()
    settings.smtp_host = "smtp.test.com"
    settings.smtp_port = 587
    settings.smtp_use_tls = True
    settings.smtp_from_address = "no-reply@unq.edu.ar"
    settings.smtp_from_name = "Universidad Nacional de Quilmes"
    settings.smtp_user = ""
    settings.smtp_password = ""
    for key, value in overrides.items():
        setattr(settings, key, value)
    return settings


def _mock_smtp():
    instance = MagicMock()
    cls = MagicMock()
    cls.return_value.__enter__.return_value = instance
    return cls, instance


def test_send_certificate_email_builds_message_and_sends(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings()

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

    smtp_cls.assert_called_once_with("smtp.test.com", 587)
    smtp_instance.starttls.assert_called_once()
    smtp_instance.login.assert_not_called()
    assert smtp_instance.send_message.call_count == 1

    sent_msg = smtp_instance.send_message.call_args[0][0]
    assert sent_msg["To"] == "alumno@example.com"
    assert "Licenciatura en Sistemas" in sent_msg["Subject"]
    assert "no-reply@unq.edu.ar" in sent_msg["From"]

    body = sent_msg.get_body(preferencelist=("plain",)).get_content()
    assert "Juan Perez" in body
    assert "https://localhost:8007/verify?uid=abc-123" in body

    attachments = list(sent_msg.iter_attachments())
    assert len(attachments) == 1
    assert attachments[0].get_filename() == "abc-123.pdf"
    assert attachments[0].get_content() == b"%PDF-1.4 dummy"


def test_send_certificate_email_skips_starttls_when_disabled(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_use_tls=False)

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

    smtp_instance.starttls.assert_not_called()


def test_send_certificate_email_logs_in_when_credentials_set(tmp_path: Path) -> None:
    pdf_path = tmp_path / "abc-123.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 dummy")
    settings = _make_settings(smtp_user="smtp-user", smtp_password="smtp-pass")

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

    smtp_instance.login.assert_called_once_with("smtp-user", "smtp-pass")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/ginko/Documentos/ultimaV/unq-certs/unq-cert-issuer && .venv/bin/pytest tests/test_mailer.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'unq_cert_issuer.mailer'`.

- [ ] **Step 3: Implement mailer.py**

Create `unq-cert-issuer/src/unq_cert_issuer/mailer.py`:

```python
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from .config import IssuerSettings


def send_certificate_email(
    settings: IssuerSettings,
    to_email: str,
    recipient_name: str,
    degree_name: str,
    pdf_path: Path,
    verify_url: str,
) -> None:
    msg = EmailMessage()
    msg["Subject"] = f"Tu certificado: {degree_name}" if degree_name else "Tu certificado"
    msg["From"] = formataddr((settings.smtp_from_name, settings.smtp_from_address))
    msg["To"] = to_email

    greeting = f"Hola {recipient_name}," if recipient_name else "Hola,"
    intro = (
        f"Adjuntamos tu certificado: {degree_name}."
        if degree_name
        else "Adjuntamos tu certificado."
    )
    body = "\n".join(
        [
            greeting,
            "",
            intro,
            "",
            "Podes verificar su autenticidad en el siguiente enlace:",
            verify_url,
        ]
    )
    msg.set_content(body)

    msg.add_attachment(
        pdf_path.read_bytes(),
        maintype="application",
        subtype="pdf",
        filename=pdf_path.name,
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_mailer.py -v`
Expected: all 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs
git add unq-cert-issuer/src/unq_cert_issuer/mailer.py unq-cert-issuer/tests/test_mailer.py
git commit -m "feat(issuer): add mailer module for sending certificate emails"
```

---

## Task 4: Add POST /v1/microsite/certificates/{cert_id}/send-email endpoint

**Files:**
- Modify: `unq-cert-issuer/pyproject.toml`
- Modify: `unq-cert-issuer/requirements.lock`
- Modify: `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py`
- Test: `unq-cert-issuer/tests/test_microsite_api.py`

- [ ] **Step 1: Add the `email-validator` dependency**

In `unq-cert-issuer/pyproject.toml`, in `dependencies` (after `"PyYAML>=6.0,<7.0",` on line 23):

```toml
    "PyYAML>=6.0,<7.0",
    "email-validator>=2.0,<3.0",
]
```

In `unq-cert-issuer/requirements.lock`, insert these two lines in alphabetical order, right after `cytoolz==1.1.0` (line 23) and before `eth-abi==5.2.0`:

```
cytoolz==1.1.0
dnspython==2.7.0
email-validator==2.2.0
eth-abi==5.2.0
```

Reinstall in the venv so `pydantic.EmailStr` is importable:

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs/unq-cert-issuer
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -c "from pydantic import EmailStr; print('ok')"
```

Expected: prints `ok`.

- [ ] **Step 2: Write the failing tests**

In `unq-cert-issuer/tests/test_microsite_api.py`, update `_make_settings()` (lines 48-55) to include SMTP defaults:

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

Add a `_post()` helper right after `_get()` (after line 91):

```python
def _post(app: FastAPI, url: str, json_body: dict, mock_repo: MagicMock | None = None) -> "TestClient":
    """Helper: performs a POST request with optional CertificateRepository mock active."""
    with TestClient(app) as client:
        if mock_repo is not None:
            with patch(
                "unq_cert_issuer.microsite_routes.CertificateRepository",
                return_value=mock_repo,
            ):
                return client.post(url, json=json_body)
        return client.post(url, json=json_body)
```

Append the new test cases at the end of the file:

```python
# ---------------------------------------------------------------------------
# send-email tests
# ---------------------------------------------------------------------------


def test_send_email_200():
    """POST /{id}/send-email -> 200, calls mailer with verify url and pdf path."""
    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"
    body = {
        "credentialSubject": {"name": "Juan Perez"},
        "name": "Licenciatura en Sistemas",
    }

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
    assert resp.json() == {"status": "ok", "sent_to": "alumno@example.com"}

    mock_send.assert_called_once()
    call_kwargs = mock_send.call_args.kwargs
    assert call_kwargs["to_email"] == "alumno@example.com"
    assert call_kwargs["recipient_name"] == "Juan Perez"
    assert call_kwargs["degree_name"] == "Licenciatura en Sistemas"
    assert call_kwargs["pdf_path"] == pdf_path
    assert call_kwargs["verify_url"] == f"https://verifier.example.com/?uid={SAMPLE_UID}"


def test_send_email_404_when_cert_not_found():
    """POST /{id}/send-email -> 404 when cert does not exist."""
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = None

    app = _make_app(mock_repo)
    resp = _post(app, "/v1/microsite/certificates/999/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 404


def test_send_email_404_when_pdf_missing():
    """POST /{id}/send-email -> 404 when PDF file does not exist on disk."""
    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary

    with tempfile.TemporaryDirectory() as tmpdir:
        settings = _make_settings(signed_certs_dir=tmpdir)
        app = _make_app(mock_repo, settings=settings)

        resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 404


def test_send_email_503_when_smtp_not_configured():
    """POST /{id}/send-email -> 503 when settings.smtp_host is empty."""
    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary

    settings = _make_settings(smtp_host="")
    app = _make_app(mock_repo, settings=settings)

    resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 503


def test_send_email_422_invalid_email():
    """POST /{id}/send-email -> 422 when the email field is not a valid address."""
    mock_repo = MagicMock()

    app = _make_app(mock_repo)
    resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "not-an-email"}, mock_repo)

    assert resp.status_code == 422


def test_send_email_422_when_no_valid_uid_for_verify_link():
    """POST /{id}/send-email -> 422 when neither filename nor body id contain a valid uuid v4."""
    summary = _make_summary(id=1)
    summary.filename = "cert_001.json"
    body = {"credentialSubject": {"name": "Juan Perez"}, "name": "Licenciatura en Sistemas"}

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary
    mock_repo.get_body_by_id.return_value = body

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = Path(tmpdir) / "cert_001.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 dummy")

        settings = _make_settings(signed_certs_dir=tmpdir)
        app = _make_app(mock_repo, settings=settings)

        resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 422


def test_send_email_502_when_smtp_send_fails():
    """POST /{id}/send-email -> 502 when send_certificate_email raises an SMTP error."""
    import smtplib

    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"
    body = {"credentialSubject": {"name": "Juan Perez"}, "name": "Licenciatura en Sistemas"}

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary
    mock_repo.get_body_by_id.return_value = body

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = Path(tmpdir) / f"{SAMPLE_UID}.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 dummy")

        settings = _make_settings(signed_certs_dir=tmpdir)
        app = _make_app(mock_repo, settings=settings)

        with patch(
            "unq_cert_issuer.microsite_routes.send_certificate_email",
            side_effect=smtplib.SMTPException("boom"),
        ):
            resp = _post(app, "/v1/microsite/certificates/1/send-email", {"email": "alumno@example.com"}, mock_repo)

    assert resp.status_code == 502
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd /home/ginko/Documentos/ultimaV/unq-certs/unq-cert-issuer && .venv/bin/pytest tests/test_microsite_api.py -k send_email -v`
Expected: FAIL — route doesn't exist yet (404 for all, or `ImportError` for `send_certificate_email` patch target).

- [ ] **Step 4: Implement the endpoint**

In `unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py`, add new imports at the top (after the existing `from pathlib import Path` on line 7):

```python
from __future__ import annotations

import json as _json
import re
import smtplib
import uuid
from datetime import date as date_type
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, EmailStr
```

Add the import for `send_certificate_email` next to the other local imports (after line 52, alongside the `.microsite_models` import block):

```python
from .db.repositories.certificate_repository import CertificateFilters, CertificateRepository
from .mailer import send_certificate_email
from .microsite_models import (
    CertificateListResponse,
    CertificateSummaryDTO,
    TransactionDetailDTO,
    VerifyUrlResponse,
    short_hash,
)
```

Add the request model and endpoint at the end of the file (after `get_verify_url`, line 257):

```python
class SendEmailRequest(BaseModel):
    email: EmailStr


@router.post("/v1/microsite/certificates/{cert_id}/send-email")
async def send_certificate_email_endpoint(cert_id: int, body: SendEmailRequest, request: Request):
    settings = request.app.state.settings
    if not settings.smtp_host:
        raise HTTPException(status_code=503, detail="Email sending is not configured")

    repo = CertificateRepository(request.app.state.conn_factory)
    cert = repo.get_by_id(cert_id)
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found")

    uid = cert.filename.replace(".json", "")
    pdf_path = Path(settings.signed_certs_dir) / f"{uid}.pdf"
    if not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="PDF not found")

    cert_body = repo.get_body_by_id(cert_id)
    if cert_body is None:
        raise HTTPException(status_code=404, detail="Certificate body not found")

    recipient_name = cert_body.get("credentialSubject", {}).get("name", "")
    degree_name = cert_body.get("name", "")

    verify_uid = _normalize_uuid_v4(uid)
    if verify_uid is None:
        verify_uid = _extract_uid_from_cert_body(cert_body)
        if verify_uid is None:
            raise HTTPException(
                status_code=422,
                detail="Certificate does not contain a valid UUID for verifier link",
            )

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

    return {"status": "ok", "sent_to": str(body.email)}
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_microsite_api.py -v`
Expected: all tests PASS, including the 7 new send-email tests.

Then run the full suite to confirm nothing else broke:

Run: `.venv/bin/pytest -q`
Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs
git add unq-cert-issuer/pyproject.toml unq-cert-issuer/requirements.lock \
  unq-cert-issuer/src/unq_cert_issuer/microsite_routes.py unq-cert-issuer/tests/test_microsite_api.py
git commit -m "feat(issuer): add send-email endpoint for issued certificates"
```

---

## Task 5: Add `email:` section to config.yml

**Files:**
- Modify: `config.yml`

- [ ] **Step 1: Add the email section**

In `/home/ginko/Documentos/ultimaV/unq-certs/config.yml`, add a new top-level `email:` section after the `issuer:` block (after line 26, before `verifier:`):

```yaml
issuer:
  verifier_base_url: "https://:8007/verify"
  revocation_list_capacity: 100000
  revocation_base_url: "https://localhost:8005/status/revocation"

email:
  smtp_host: ""
  smtp_port: 587
  smtp_use_tls: true
  from_address: "no-reply@unq.edu.ar"
  from_name: "Universidad Nacional de Quilmes"

verifier:
  did_resolver_url: "https://unq-did-resolver:8080/1.0/identifiers"
```

- [ ] **Step 2: Verify the yaml loads correctly**

Run:

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs/unq-cert-issuer
UNQ_CONFIG_PATH=/home/ginko/Documentos/ultimaV/unq-certs/config.yml .venv/bin/python -c "
from unq_cert_issuer.config import IssuerSettings
s = IssuerSettings()
print(s.smtp_host, s.smtp_port, s.smtp_use_tls, s.smtp_from_address, s.smtp_from_name)
"
```

Expected output: ` 587 True no-reply@unq.edu.ar Universidad Nacional de Quilmes` (empty `smtp_host` since it's not set yet).

Note: `config.yml` is gitignored (see `.gitignore`), so this change is local-only and won't be committed. No commit step for this task.

---

## Task 6: Add SMTP_USER/SMTP_PASSWORD to .env and .env.sample

**Files:**
- Modify: `.env.sample`
- Modify: `.env` (gitignored, local-only)

Do **not** modify `.env.template` — it is tied to the Go setup wizard (`scripts/setup/cert-setup`) which currently has uncommitted local changes, and is out of scope for this feature.

- [ ] **Step 1: Add the SMTP variables to `.env.sample`**

In `/home/ginko/Documentos/ultimaV/unq-certs/.env.sample`, append at the end of the file (after the `MYSQL_PASSWORD="certpass"` line):

```
MYSQL_PASSWORD="certpass"

# SMTP (envío de certificados por email)
SMTP_USER=""
SMTP_PASSWORD=""
```

- [ ] **Step 2: Add the same variables to `.env`**

`.env` is gitignored. In `/home/ginko/Documentos/ultimaV/unq-certs/.env`, append at the end of the file (after `UNQ_AUTH_SECRET="psyJds77ctRx1EBFSTEAysLZCK5RLK7U7QbFeeKZn_Y="`):

```
UNQ_AUTH_SECRET="psyJds77ctRx1EBFSTEAysLZCK5RLK7U7QbFeeKZn_Y="

# SMTP (envío de certificados por email)
SMTP_USER=""
SMTP_PASSWORD=""
```

- [ ] **Step 3: Commit (only `.env.sample` is tracked)**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs
git add .env.sample
git commit -m "docs: document SMTP_USER/SMTP_PASSWORD env vars in .env.sample"
```

---

## Task 7: Wire SMTP credentials into docker-compose.yml

**Files:**
- Modify: `docker-compose.yml`

- [ ] **Step 1: Add the env vars to the unq-cert-issuer service**

In `/home/ginko/Documentos/ultimaV/unq-certs/docker-compose.yml`, in the `unq-cert-issuer` service's `environment` block (lines 82-86), add two new entries:

```yaml
    environment:
      UNQ_CONFIG_PATH: "/config/config.yml"
      BLOCKCHAIN_RPC_ACCESS_TOKEN: "${BLOCKCHAIN_RPC_ACCESS_TOKEN:-}"
      UNQ_ISSUER_RABBITMQ_URL: "amqp://${RABBITMQ_USER}:${RABBITMQ_PASSWORD}@unq-cert-rabbitmq:5672/"
      UNQ_ISSUER_MYSQL_PASSWORD: "${MYSQL_PASSWORD}"
      UNQ_ISSUER_SMTP_USER: "${SMTP_USER:-}"
      UNQ_ISSUER_SMTP_PASSWORD: "${SMTP_PASSWORD:-}"
```

- [ ] **Step 2: Validate the compose file syntax**

Run: `cd /home/ginko/Documentos/ultimaV/unq-certs && docker compose config --quiet`

If this fails with a docker permission error (known issue in this environment — see `unq-cert-issuer/AGENTS.md` / prior session notes), instead validate the YAML is well-formed with:

```bash
python3 -c "import yaml; yaml.safe_load(open('docker-compose.yml')); print('ok')"
```

Expected: `ok`.

- [ ] **Step 3: Commit**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs
git add docker-compose.yml
git commit -m "feat: pass SMTP credentials to unq-cert-issuer container"
```

---

## Task 8: Add sendCertificateEmail to frontend api/certificates.ts

**Files:**
- Modify: `unq-cert-microsite/frontend/src/api/certificates.ts`

- [ ] **Step 1: Add the new function**

Append to `/home/ginko/Documentos/ultimaV/unq-certs/unq-cert-microsite/frontend/src/api/certificates.ts` (after `fetchTransactionDetail`, end of file):

```typescript
export async function sendCertificateEmail(id: number, email: string): Promise<void> {
  const res = await fetch(`${BASE}/certificates/${id}/send-email`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email }),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => null) as { detail?: string } | null
    throw new Error(typeof data?.detail === 'string' ? data.detail : `Error ${res.status}`)
  }
}
```

- [ ] **Step 2: Commit**

This compiles together with Task 9's changes (the function is unused until `ActionIcons.tsx` calls it, which would fail `tsc` with `noUnusedLocals` if it were a local variable — but an exported, unused function is allowed by TypeScript). Still, verify it doesn't break the build in isolation:

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs/unq-cert-microsite/frontend
npm install
npx tsc --noEmit
```

Expected: no type errors.

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs
git add unq-cert-microsite/frontend/src/api/certificates.ts
git commit -m "feat(microsite): add sendCertificateEmail API call"
```

---

## Task 9: Add "send by email" button to ActionIcons.tsx

**Files:**
- Modify: `unq-cert-microsite/frontend/src/components/ActionIcons.tsx`

- [ ] **Step 1: Update the import**

In `/home/ginko/Documentos/ultimaV/unq-certs/unq-cert-microsite/frontend/src/components/ActionIcons.tsx`, change line 2:

```typescript
import { fetchVerifyUrl, revokeCertificate, sendCertificateEmail } from '../api/certificates'
```

- [ ] **Step 2: Add `sendingEmail` state**

After line 49 (`const [revoking, setRevoking] = useState(false)`):

```typescript
  const [verifying, setVerifying] = useState(false)
  const [revoking, setRevoking] = useState(false)
  const [sendingEmail, setSendingEmail] = useState(false)
```

- [ ] **Step 3: Add the `handleSendEmail` handler**

After the `handleRevoke` function (after line 78):

```typescript
  const handleSendEmail = async () => {
    if (sendingEmail) return
    const email = window.prompt('Ingresá el email del destinatario:')
    if (!email) return
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      alert('Email inválido')
      return
    }
    setSendingEmail(true)
    try {
      await sendCertificateEmail(certId, email)
      alert(`Certificado enviado a ${email}`)
    } catch (err) {
      alert(`No se pudo enviar el email: ${String(err)}`)
    } finally {
      setSendingEmail(false)
    }
  }
```

- [ ] **Step 4: Add the ✉️ button**

After the revoke `<button>` (after line 130, before the closing `</div>` on line 131):

```typescript
      <button
        onClick={handleRevoke}
        disabled={!canRevoke || revoking}
        title={canRevoke ? 'Revocar certificado' : 'Certificado revocado'}
        style={!canRevoke || revoking ? disabledBtnStyle : iconBtnStyle}
        aria-label="Revocar certificado"
      >
        <span aria-hidden>{revoking ? '⏳' : '🚫'}</span>
      </button>

      <button
        onClick={handleSendEmail}
        disabled={sendingEmail}
        title="Enviar por email"
        style={sendingEmail ? disabledBtnStyle : iconBtnStyle}
        aria-label="Enviar por email"
      >
        <span aria-hidden>{sendingEmail ? '⏳' : '✉️'}</span>
      </button>
    </div>
  )
}
```

- [ ] **Step 5: Type-check and build**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs/unq-cert-microsite/frontend
npm run build
```

Expected: builds successfully with no TypeScript errors, output written to `dist/`.

- [ ] **Step 6: Commit**

```bash
cd /home/ginko/Documentos/ultimaV/unq-certs
git add unq-cert-microsite/frontend/src/components/ActionIcons.tsx
git commit -m "feat(microsite): add send-by-email button to certificates list"
```

---

## Post-implementation manual verification (for the user, requires docker)

These steps require rebuilding/restarting docker containers, which the assistant cannot do in this environment (no docker permissions). After Tasks 1-9 are complete:

1. Configure SMTP in `config.yml` (`email.smtp_host`, etc.) and `.env` (`SMTP_USER`/`SMTP_PASSWORD`) with a real or test SMTP server.
2. Rebuild and restart the affected services:
   ```bash
   docker compose build unq-cert-issuer unq-cert-microsite
   docker compose up -d unq-cert-issuer unq-cert-microsite
   ```
3. Open `https://localhost:8007/certificates`, click the ✉️ button on one of the 3 test certificates (ids 1-3, created earlier in this session), enter a real email address, and confirm:
   - the email arrives with the PDF attached
   - the email body contains a working `https://localhost:8007/verify?uid=...` link
4. To check the "not configured" path without sending a real email, leave `email.smtp_host` empty in `config.yml`, restart `unq-cert-issuer`, and confirm the button shows the `503 Email sending is not configured` error via `alert()`.

---

## Self-review notes

- **Spec coverage:** endpoint contract (Task 4), mailer module (Task 3), config fields + yaml mapping (Task 2), `.env`/`config.yml`/`docker-compose.yml` wiring (Tasks 5-7), frontend API + button (Tasks 8-9), nginx (no change, confirmed in spec) — all covered.
- **Type consistency:** `send_certificate_email(settings, to_email, recipient_name, degree_name, pdf_path, verify_url)` signature matches between Task 3 (definition), Task 3 tests, and Task 4 (call site + tests). `sendCertificateEmail(id, email)` matches between Task 8 (definition) and Task 9 (call site).
- **No placeholders:** all code blocks are complete; no TBD/TODO left.
