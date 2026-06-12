from __future__ import annotations

import json
import tempfile
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from unq_cert_issuer.db.repositories.certificate_repository import (
    CertificateFilters,
    CertificatePage,
    CertificateSummary,
)
from unq_cert_issuer.email_credentials_crypto import encrypt_password
from unq_cert_issuer.microsite_routes import router


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

LONG_MERKLE = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234ef34ab"
LONG_TX = "0x1a2b3c4d5e6f7890aabbccddeeff00112233445566778899aabbccddeeff3c4d"


def _make_summary(
    id: int = 1,
    merkle_root: str | None = LONG_MERKLE,
    tx_hash: str | None = LONG_TX,
    recipient_name: str = "Juan Perez",
    chain_id: int | None = 11155111,
    created_at: datetime | None = None,
) -> CertificateSummary:
    return CertificateSummary(
        id=id,
        created_at=created_at or datetime(2024, 1, 15, 12, 0, 0),
        merkle_root=merkle_root,
        tx_hash=tx_hash,
        chain_type="ethereum_sepolia",
        chain_id=chain_id,
        filename="cert_001.json",
        recipient_name=recipient_name,
    )


def _make_settings(
    signed_certs_dir: str = "/tmp/test_certs",
    verifier_base_url: str = "https://localhost:8002/index.html",
    smtp_host: str = "smtp.test.com",
) -> MagicMock:
    settings = MagicMock()
    settings.signed_certs_dir = signed_certs_dir
    settings.verifier_base_url = verifier_base_url
    settings.chain = "ethereum_sepolia"
    settings.chain_id = 11155111
    settings.smtp_host = smtp_host
    settings.smtp_port = 587
    settings.smtp_use_tls = True
    settings.smtp_from_address = "no-reply@unq.edu.ar"
    settings.smtp_from_name = "Universidad Nacional de Quilmes"
    settings.smtp_user = ""
    settings.smtp_password = ""
    settings.auth_secret = ""
    return settings


def _make_app(mock_repo: MagicMock, settings: MagicMock | None = None) -> FastAPI:
    """Builds a minimal FastAPI app with the microsite router and mocked state."""
    if settings is None:
        settings = _make_settings()

    mock_conn_factory = MagicMock()
    # Default: email_settings table has no row -> no sender override.
    mock_conn_factory.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value.fetchone.return_value = None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.conn_factory = mock_conn_factory
        yield

    test_app = FastAPI(lifespan=lifespan)
    test_app.include_router(router)

    return test_app


def _get(app: FastAPI, url: str, mock_repo: MagicMock | None = None, **params) -> "TestClient":
    """Helper: performs a GET request with optional CertificateRepository mock active."""
    full_url = url
    if params:
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        full_url = f"{url}?{qs}"

    with TestClient(app) as client:
        if mock_repo is not None:
            with patch(
                "unq_cert_issuer.microsite_routes.CertificateRepository",
                return_value=mock_repo,
            ):
                return client.get(full_url)
        return client.get(full_url)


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


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_empty_list():
    """Lista vacía → HTTP 200, items=[], next_cursor=null."""
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo)

    assert resp.status_code == 200
    data = resp.json()
    assert data["items"] == []
    assert data["next_cursor"] is None


def test_list_with_items_short_hash_format():
    """Lista con items → merkle_root_short tiene formato correcto '0xabc1...ef34'."""
    summary = _make_summary(merkle_root=LONG_MERKLE, tx_hash=LONG_TX)
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[summary], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo)

    assert resp.status_code == 200
    item = resp.json()["items"][0]

    # merkle_root_short: first 6 chars + '...' + last 4 chars
    assert item["merkle_root_short"] == f"{LONG_MERKLE[:6]}...{LONG_MERKLE[-4:]}"
    # tx_hash_short: same pattern
    assert item["tx_hash_short"] == f"{LONG_TX[:6]}...{LONG_TX[-4:]}"
    assert item["status"] == "active"


def test_list_response_includes_chain_id_per_item():
    """Cada item en la lista incluye chain_id (puede ser null)."""
    summary = _make_summary(chain_id=99118822)
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[summary], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo)

    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["chain_id"] == 99118822


def test_list_response_includes_chain_id_null_for_legacy():
    """Items sin chain_id (certificados viejos) devuelven null."""
    summary = _make_summary(chain_id=None)
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[summary], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo)

    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["chain_id"] is None


def test_list_response_includes_current_chain_id():
    """El response del listado incluye current_chain_id desde settings."""
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    settings = _make_settings()
    settings.chain_id = 11155111
    app = _make_app(mock_repo, settings=settings)
    resp = _get(app, "/v1/microsite/certificates", mock_repo)

    assert resp.status_code == 200
    data = resp.json()
    assert data["current_chain_id"] == 11155111


def test_limit_zero_returns_422():
    """limit=0 → HTTP 422 (ge=1 constraint)."""
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    app = _make_app(mock_repo)
    with TestClient(app) as client:
        resp = client.get("/v1/microsite/certificates?limit=0")

    assert resp.status_code == 422


def test_limit_over_max_returns_422():
    """limit=101 → HTTP 422 (le=100 constraint)."""
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    app = _make_app(mock_repo)
    with TestClient(app) as client:
        resp = client.get("/v1/microsite/certificates?limit=101")

    assert resp.status_code == 422


def test_cursor_zero_returns_422():
    """cursor=0 → HTTP 422 (gt=0 constraint)."""
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    app = _make_app(mock_repo)
    with TestClient(app) as client:
        resp = client.get("/v1/microsite/certificates?cursor=0")

    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Filter forwarding tests (T-10)
# ---------------------------------------------------------------------------


def test_list_filter_name_forwarded_to_repo():
    """GET /certificates?name=foo → list_page called with filters.name='foo'."""
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo, name="foo")

    assert resp.status_code == 200
    call_kwargs = mock_repo.list_page.call_args
    filters: CertificateFilters = call_kwargs.kwargs.get("filters") or call_kwargs[1].get("filters")
    assert filters is not None
    assert filters.name == "foo"


def test_list_filter_date_from_forwarded_to_repo():
    """GET /certificates?date_from=2026-01-01 → list_page called with filters.date_from set."""
    from datetime import date

    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo, date_from="2026-01-01")

    assert resp.status_code == 200
    call_kwargs = mock_repo.list_page.call_args
    filters: CertificateFilters = call_kwargs.kwargs.get("filters") or call_kwargs[1].get("filters")
    assert filters is not None
    assert filters.date_from == date(2026, 1, 1)


def test_list_filter_merkle_root_forwarded_to_repo():
    """GET /certificates?merkle_root=abc → list_page called with filters.merkle_root='abc'."""
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo, merkle_root="abc")

    assert resp.status_code == 200
    call_kwargs = mock_repo.list_page.call_args
    filters: CertificateFilters = call_kwargs.kwargs.get("filters") or call_kwargs[1].get("filters")
    assert filters is not None
    assert filters.merkle_root == "abc"


# ---------------------------------------------------------------------------
# download_certificate_json tests (T-10)
# ---------------------------------------------------------------------------


def test_download_json_200():
    """GET /{id}/json → 200, application/json, Content-Disposition attachment."""
    body = {"credentialSubject": {"name": "Alice"}}
    summary = _make_summary(id=1)

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary
    mock_repo.get_body_by_id.return_value = body

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates/1/json", mock_repo)

    assert resp.status_code == 200
    assert "application/json" in resp.headers["content-type"]
    assert "attachment" in resp.headers["content-disposition"]
    assert resp.json() == body


def test_download_json_404_when_cert_not_found():
    """GET /{id}/json → 404 when cert does not exist."""
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = None

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates/999/json", mock_repo)

    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# download_certificate_pdf tests (T-10)
# ---------------------------------------------------------------------------


def test_download_pdf_200():
    """GET /{id}/pdf → 200, application/pdf when PDF file exists."""
    summary = _make_summary(id=1)  # default filename is "cert_001.json"

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a real (empty) PDF file so FileResponse works
        pdf_path = Path(tmpdir) / "cert_001.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 dummy")

        settings = _make_settings(signed_certs_dir=tmpdir)
        app = _make_app(mock_repo, settings=settings)

        resp = _get(app, "/v1/microsite/certificates/1/pdf", mock_repo)

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"


def test_download_pdf_404_when_cert_not_found():
    """GET /{id}/pdf → 404 when cert does not exist in DB."""
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = None

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates/999/pdf", mock_repo)

    assert resp.status_code == 404


def test_download_pdf_404_when_pdf_file_missing():
    """GET /{id}/pdf → 404 when PDF file does not exist on disk."""
    summary = _make_summary(id=1)  # default filename is "cert_001.json"

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary

    with tempfile.TemporaryDirectory() as tmpdir:
        # No PDF file created → should 404
        settings = _make_settings(signed_certs_dir=tmpdir)
        app = _make_app(mock_repo, settings=settings)

        resp = _get(app, "/v1/microsite/certificates/1/pdf", mock_repo)

    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# get_verify_url tests
# ---------------------------------------------------------------------------

SAMPLE_UID = "3bc1a96a-3501-46ed-8f75-49612bbac257"


def test_get_verify_url_200():
    """GET /{id}/verify-url → 200, returns url with verifier_base_url and ?uid=<uuid>."""
    summary = _make_summary(id=1)
    summary.filename = f"{SAMPLE_UID}.json"

    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = summary

    settings = _make_settings(verifier_base_url="https://verifier.example.com/")
    app = _make_app(mock_repo, settings=settings)

    resp = _get(app, "/v1/microsite/certificates/1/verify-url", mock_repo)

    assert resp.status_code == 200
    data = resp.json()
    assert "url" in data
    assert "https://verifier.example.com/" in data["url"]
    assert f"?uid={SAMPLE_UID}" in data["url"]
    assert "cert=" not in data["url"]


def test_get_verify_url_404_when_cert_not_found():
    """GET /{id}/verify-url → 404 when cert does not exist."""
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = None

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates/999/verify-url", mock_repo)

    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# get_certificate_by_uid tests
# ---------------------------------------------------------------------------


def test_get_cert_by_uid_200():
    """GET /v1/microsite/certs/{uid} → 200 with certificate JSON."""
    body = {"credentialSubject": {"name": "Alice"}, "id": f"urn:uuid:{SAMPLE_UID}"}

    mock_repo = MagicMock()
    mock_repo.get_body_by_uid.return_value = body

    app = _make_app(mock_repo)
    resp = _get(app, f"/v1/microsite/certs/{SAMPLE_UID}", mock_repo)

    assert resp.status_code == 200
    assert resp.json() == body


def test_get_cert_by_uid_404():
    """GET /v1/microsite/certs/{uid} → 404 when uid not in DB."""
    mock_repo = MagicMock()
    mock_repo.get_body_by_uid.return_value = None

    app = _make_app(mock_repo)
    resp = _get(app, f"/v1/microsite/certs/{SAMPLE_UID}", mock_repo)

    assert resp.status_code == 404


def test_get_cert_by_uid_invalid_format_returns_400():
    """GET /v1/microsite/certs/{uid} → 400 for invalid UUID v4 strings.

    Note: path-traversal inputs (e.g. ../../etc/passwd) are normalised by
    Starlette before reaching the handler and return 404 — that is correct
    and secure behaviour tested separately below.
    """
    mock_repo = MagicMock()

    app = _make_app(mock_repo)
    for bad in ["not-a-uuid", "1234", "00000000-0000-0000-0000-000000000000"]:
        resp = _get(app, f"/v1/microsite/certs/{bad}", mock_repo)
        assert resp.status_code == 400, f"Expected 400 for input: {bad!r}"


def test_get_cert_by_uid_path_traversal_blocked():
    """Path-traversal attempts are blocked at the router level with 404."""
    mock_repo = MagicMock()

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certs/../../etc/passwd", mock_repo)
    assert resp.status_code == 404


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
