from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from unq_cert_issuer.db.repositories.certificate_repository import (
    CertificatePage,
    CertificateSummary,
)
from unq_cert_issuer.microsite_routes import router


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

DEFAULT_TEMPLATE = "https://sepolia.etherscan.io/tx/{tx_hash}"

LONG_MERKLE = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234ef34ab"
LONG_TX = "0x1a2b3c4d5e6f7890aabbccddeeff00112233445566778899aabbccddeeff3c4d"


def _make_summary(
    id: int = 1,
    merkle_root: str | None = LONG_MERKLE,
    tx_hash: str | None = LONG_TX,
    recipient_name: str = "Juan Perez",
    created_at: datetime | None = None,
) -> CertificateSummary:
    return CertificateSummary(
        id=id,
        created_at=created_at or datetime(2024, 1, 15, 12, 0, 0),
        merkle_root=merkle_root,
        tx_hash=tx_hash,
        chain_type="ethereum_sepolia",
        filename="cert_001.json",
        recipient_name=recipient_name,
    )


def _make_settings(template: str = DEFAULT_TEMPLATE) -> MagicMock:
    settings = MagicMock()
    settings.explorer_tx_url_template = template
    return settings


def _make_app(mock_repo: MagicMock, settings: MagicMock | None = None) -> FastAPI:
    """Builds a minimal FastAPI app with the microsite router and mocked state."""
    if settings is None:
        settings = _make_settings()

    mock_conn_factory = MagicMock()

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


def test_tx_explorer_url_built_correctly():
    """tx_explorer_url construida correctamente con el template por defecto."""
    summary = _make_summary(tx_hash=LONG_TX)
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[summary], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo)

    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["tx_explorer_url"] == f"https://sepolia.etherscan.io/tx/{LONG_TX}"


def test_tx_hash_null_gives_null_explorer_url():
    """tx_hash=null en BD → tx_explorer_url=null en respuesta."""
    summary = _make_summary(tx_hash=None)
    mock_repo = MagicMock()
    mock_repo.list_page.return_value = CertificatePage(items=[summary], next_cursor=None)

    app = _make_app(mock_repo)
    resp = _get(app, "/v1/microsite/certificates", mock_repo)

    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["tx_hash"] is None
    assert item["tx_explorer_url"] is None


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
