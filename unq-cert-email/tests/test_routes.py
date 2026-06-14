from __future__ import annotations

from typing import AsyncGenerator
from unittest.mock import MagicMock, patch
import json

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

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

    async with AsyncClient(transport=ASGITransport(app=_app), base_url="http://test") as ac:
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


class TestSendingAccounts:
    async def test_create_account_encrypts_password_and_hides_secret(
        self,
        client: AsyncClient,
        app: FastAPI,
    ) -> None:
        created_account = {
            "id": 11,
            "from_name": "UNQ Certs",
            "from_address": "certs@unq.edu.ar",
            "smtp_host": "smtp.unq.edu.ar",
            "smtp_port": 587,
            "smtp_use_tls": True,
            "smtp_user": "certs@unq.edu.ar",
            "smtp_password_encrypted": "encrypted-token",
            "is_default": True,
        }
        with patch("unq_cert_email.routes.create_sending_account", return_value=created_account) as create:
            resp = await client.post(
                "/v1/email/sending-accounts",
                json={
                    "from_name": "UNQ Certs",
                    "from_address": "certs@unq.edu.ar",
                    "smtp_host": "smtp.unq.edu.ar",
                    "smtp_port": 587,
                    "smtp_use_tls": True,
                    "smtp_user": "certs@unq.edu.ar",
                    "smtp_password": "plain-secret",
                    "is_default": True,
                },
            )

        assert resp.status_code == 201
        data = resp.json()
        assert data == {
            "id": 11,
            "from_name": "UNQ Certs",
            "from_address": "certs@unq.edu.ar",
            "smtp_host": "smtp.unq.edu.ar",
            "smtp_port": 587,
            "smtp_use_tls": True,
            "smtp_user": "certs@unq.edu.ar",
            "smtp_password_set": True,
            "is_default": True,
        }
        assert "smtp_password" not in data
        assert create.call_args.kwargs["smtp_password_encrypted"] != "plain-secret"

    async def test_list_accounts_hides_encrypted_password(self, client: AsyncClient) -> None:
        rows = [
            {
                "id": 1,
                "from_name": "UNQ",
                "from_address": "certs@unq.edu.ar",
                "smtp_host": "smtp.unq.edu.ar",
                "smtp_port": 587,
                "smtp_use_tls": 1,
                "smtp_user": "certs@unq.edu.ar",
                "smtp_password_encrypted": "encrypted-token",
                "is_default": 0,
            }
        ]
        with patch("unq_cert_email.routes.list_sending_accounts", return_value=rows):
            resp = await client.get("/v1/email/sending-accounts")

        assert resp.status_code == 200
        assert resp.json() == [
            {
                "id": 1,
                "from_name": "UNQ",
                "from_address": "certs@unq.edu.ar",
                "smtp_host": "smtp.unq.edu.ar",
                "smtp_port": 587,
                "smtp_use_tls": True,
                "smtp_user": "certs@unq.edu.ar",
                "smtp_password_set": True,
                "is_default": False,
            }
        ]

    async def test_update_account_without_password_preserves_existing_secret(self, client: AsyncClient) -> None:
        updated_account = {
            "id": 2,
            "from_name": "UNQ Updated",
            "from_address": "certs@unq.edu.ar",
            "smtp_host": "smtp.unq.edu.ar",
            "smtp_port": 465,
            "smtp_use_tls": True,
            "smtp_user": "certs@unq.edu.ar",
            "smtp_password_encrypted": "old-encrypted-token",
            "is_default": False,
        }
        with patch("unq_cert_email.routes.update_sending_account", return_value=updated_account) as update:
            resp = await client.put(
                "/v1/email/sending-accounts/2",
                json={"from_name": "UNQ Updated", "smtp_port": 465},
            )

        assert resp.status_code == 200
        assert resp.json()["smtp_password_set"] is True
        assert update.call_args.kwargs["smtp_password_encrypted"] is None
        assert update.call_args.kwargs["updates"] == {"from_name": "UNQ Updated", "smtp_port": 465}

    async def test_set_default_clears_other_defaults(self, client: AsyncClient) -> None:
        default_account = {
            "id": 3,
            "from_name": "UNQ",
            "from_address": "certs@unq.edu.ar",
            "smtp_host": "smtp.unq.edu.ar",
            "smtp_port": 587,
            "smtp_use_tls": True,
            "smtp_user": "certs@unq.edu.ar",
            "smtp_password_encrypted": "encrypted-token",
            "is_default": True,
        }
        with patch("unq_cert_email.routes.set_default_sending_account", return_value=default_account) as set_default:
            resp = await client.post("/v1/email/sending-accounts/3/default")

        assert resp.status_code == 200
        assert resp.json()["is_default"] is True
        assert set_default.call_args.kwargs["account_id"] == 3

    async def test_delete_account_returns_no_content_without_replacement_default(self, client: AsyncClient) -> None:
        with patch("unq_cert_email.routes.delete_sending_account", return_value=True) as delete:
            resp = await client.delete("/v1/email/sending-accounts/4")

        assert resp.status_code == 204
        assert resp.content == b""
        assert delete.call_args.kwargs["account_id"] == 4


class TestPostSend:
    async def test_returns_503_when_no_sending_account_available(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/v1/email/send",
            json={"to": "alumno@test.com", "subject": "Test", "body": "Hello"},
        )
        assert resp.status_code == 503

    async def test_queues_explicit_sending_account_id_only(self, app: FastAPI, client: AsyncClient) -> None:
        account = {
            "id": 42,
            "from_name": "UNQ Certs",
            "from_address": "certs@unq.edu.ar",
            "smtp_host": "smtp.unq.edu.ar",
            "smtp_port": 587,
            "smtp_use_tls": True,
            "smtp_user": "certs@unq.edu.ar",
            "smtp_password_encrypted": "encrypted-secret",
            "is_default": False,
        }
        with patch("unq_cert_email.routes.get_sending_account", return_value=account):
            resp = await client.post(
                "/v1/email/send",
                json={
                    "to": "alumno@test.com",
                    "subject": "Test",
                    "body": "Hello",
                    "sending_account_id": 42,
                },
            )

        assert resp.status_code == 202
        published = json.loads(app.state.publisher.publish.call_args.args[0].decode("utf-8"))
        assert published == {
            "to": "alumno@test.com",
            "subject": "Test",
            "body": "Hello",
            "attachments": [],
            "sending_account_id": 42,
        }
        assert "smtp_host" not in published
        assert "smtp_user" not in published
        assert "smtp_password" not in published
        assert "from_address" not in published

    async def test_queues_default_fallback_account_when_id_omitted(self, app: FastAPI, client: AsyncClient) -> None:
        default_account = {
            "id": 7,
            "from_name": "UNQ Default",
            "from_address": "default@unq.edu.ar",
            "smtp_host": "smtp.default.test",
            "smtp_port": 587,
            "smtp_use_tls": True,
            "smtp_user": "default@unq.edu.ar",
            "smtp_password_encrypted": "encrypted-default",
            "is_default": True,
        }
        with patch("unq_cert_email.routes.get_default_sending_account", return_value=default_account):
            resp = await client.post(
                "/v1/email/send",
                json={"to": "alumno@test.com", "subject": "Test", "body": "Hello"},
            )

        assert resp.status_code == 202
        published = json.loads(app.state.publisher.publish.call_args.args[0].decode("utf-8"))
        assert published["sending_account_id"] == 7

    async def test_rejects_unknown_explicit_sending_account(self, client: AsyncClient) -> None:
        with patch("unq_cert_email.routes.get_sending_account", return_value=None):
            resp = await client.post(
                "/v1/email/send",
                json={
                    "to": "alumno@test.com",
                    "subject": "Test",
                    "body": "Hello",
                    "sending_account_id": 999,
                },
            )

        assert resp.status_code == 422
