from __future__ import annotations

from typing import AsyncGenerator
from unittest.mock import MagicMock, patch
import json

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from unq_cert_email import db as _db
from unq_cert_email.crypto import encrypt_password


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
        repository = MagicMock()
        repository.create.return_value = created_account
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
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
        assert repository.create.call_args.kwargs["smtp_password_encrypted"] != "plain-secret"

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
        repository = MagicMock()
        repository.list.return_value = rows
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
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
        repository = MagicMock()
        repository.update.return_value = updated_account
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
            resp = await client.put(
                "/v1/email/sending-accounts/2",
                json={"from_name": "UNQ Updated", "smtp_port": 465},
            )

        assert resp.status_code == 200
        assert resp.json()["smtp_password_set"] is True
        assert repository.update.call_args.kwargs["smtp_password_encrypted"] is None
        assert repository.update.call_args.kwargs["updates"] == {"from_name": "UNQ Updated", "smtp_port": 465}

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
        repository = MagicMock()
        repository.set_default.return_value = default_account
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
            resp = await client.post("/v1/email/sending-accounts/3/default")

        assert resp.status_code == 200
        assert resp.json()["is_default"] is True
        repository.set_default.assert_called_once_with(3)

    async def test_delete_account_returns_no_content_without_replacement_default(self, client: AsyncClient) -> None:
        repository = MagicMock()
        repository.delete.return_value = True
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
            resp = await client.delete("/v1/email/sending-accounts/4")

        assert resp.status_code == 204
        assert resp.content == b""
        repository.delete.assert_called_once_with(4)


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
        repository = MagicMock()
        repository.get.return_value = account
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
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
        repository = MagicMock()
        repository.get_default.return_value = default_account
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
            resp = await client.post(
                "/v1/email/send",
                json={"to": "alumno@test.com", "subject": "Test", "body": "Hello"},
            )

        assert resp.status_code == 202
        published = json.loads(app.state.publisher.publish.call_args.args[0].decode("utf-8"))
        assert published["sending_account_id"] == 7

    async def test_rejects_unknown_explicit_sending_account(self, client: AsyncClient) -> None:
        repository = MagicMock()
        repository.get.return_value = None
        with patch("unq_cert_email.routes.SendingAccountRepository", return_value=repository):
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
