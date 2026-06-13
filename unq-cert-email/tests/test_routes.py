from __future__ import annotations

from typing import AsyncGenerator
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from unq_cert_email import db as _db
from unq_cert_email.crypto import encrypt_password


@pytest.fixture
async def client_with_settings(app, monkeypatch) -> AsyncGenerator[AsyncClient, None]:
    """Fixture with a mocked DB that returns an existing row."""
    from unq_cert_email.main import app as _app

    conn_factory = MagicMock()
    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    cur = MagicMock()
    cur.__enter__ = MagicMock(return_value=cur)
    cur.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value = cur

    # Return existing row
    cur.fetchone.return_value = {
        "smtp_user": "admin@unq.edu.ar",
        "smtp_password_encrypted": encrypt_password("s3cret", _app.state.settings.auth_secret),
    }

    conn_factory.return_value = conn
    _app.state.conn_factory = conn_factory

    async with AsyncClient(app=_app, base_url="http://test") as ac:
        yield ac


class TestGetSettings:
    async def test_returns_no_settings_when_no_row(self, client: AsyncClient) -> None:
        resp = await client.get("/v1/email/settings")
        assert resp.status_code == 200
        data = resp.json()
        assert data == {"smtp_user": None, "smtp_password_set": False}

    async def test_returns_settings_when_row_exists(self, client_with_settings: AsyncClient) -> None:
        resp = await client_with_settings.get("/v1/email/settings")
        assert resp.status_code == 200
        data = resp.json()
        assert data["smtp_user"] == "admin@unq.edu.ar"
        assert data["smtp_password_set"] is True


class TestPutSettings:
    async def test_set_initial_credentials(self, app: FastAPI, client: AsyncClient) -> None:
        from conftest import make_conn_factory

        app.state.conn_factory = make_conn_factory(
            {"smtp_user": "admin@unq.edu.ar", "smtp_password_encrypted": "encrypted-token"}
        )

        resp = await client.put(
            "/v1/email/settings",
            json={"smtp_user": "admin@unq.edu.ar", "smtp_password": "s3cret"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["smtp_user"] == "admin@unq.edu.ar"
        assert data["smtp_password_set"] is True

    async def test_reject_empty_password_when_none_configured(self, client: AsyncClient) -> None:
        resp = await client.put(
            "/v1/email/settings",
            json={"smtp_user": "admin@unq.edu.ar", "smtp_password": ""},
        )
        assert resp.status_code == 422

    async def test_invalid_email_rejected(self, client: AsyncClient) -> None:
        resp = await client.put(
            "/v1/email/settings",
            json={"smtp_user": "not-an-email", "smtp_password": "s3cret"},
        )
        assert resp.status_code == 422


class TestPostSend:
    async def test_returns_503_when_smtp_not_configured(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/v1/email/send",
            json={"to": "alumno@test.com", "subject": "Test", "body": "Hello"},
        )
        assert resp.status_code == 503

    async def test_returns_202_when_valid(self, app: FastAPI, client: AsyncClient, monkeypatch) -> None:
        from unq_cert_email.config import EmailServiceSettings

        # Set SMTP host so it passes the config check
        settings = EmailServiceSettings(smtp_host="smtp.test.com")
        app.state.settings = settings

        resp = await client.post(
            "/v1/email/send",
            json={"to": "alumno@test.com", "subject": "Test", "body": "Hello"},
        )
        assert resp.status_code == 202
        data = resp.json()
        assert data["status"] == "queued"
        assert data["sent_to"] == "alumno@test.com"
