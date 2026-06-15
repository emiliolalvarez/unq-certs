from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from unq_cert_email.config import EmailServiceSettings
from unq_cert_email.consumer import EmailConsumer
from unq_cert_email.crypto import encrypt_password


class FakeMessage:
    def __init__(self, body: dict, headers: dict | None = None) -> None:
        self.body = json.dumps(body).encode("utf-8")
        self.headers = headers or {}
        self.ack = AsyncMock()

    def process(self, ignore_processed: bool = False):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


def _consumer(settings: EmailServiceSettings | None = None) -> EmailConsumer:
    consumer = EmailConsumer(
        amqp_url="amqp://guest:guest@localhost:5672/",
        queue_name="email_send",
        settings=settings or EmailServiceSettings(auth_secret="test-secret"),
        conn_factory=MagicMock(),
    )
    channel = MagicMock()
    channel.default_exchange.publish = AsyncMock()
    consumer._channel = channel
    return consumer


@pytest.mark.asyncio
async def test_consumer_sends_with_selected_account_runtime_settings() -> None:
    settings = EmailServiceSettings(auth_secret="test-secret")
    account = {
        "id": 42,
        "from_name": "UNQ Certs",
        "from_address": "certs@unq.edu.ar",
        "smtp_host": "smtp.unq.edu.ar",
        "smtp_port": 465,
        "smtp_use_tls": True,
        "smtp_user": "certs@unq.edu.ar",
        "smtp_password_encrypted": encrypt_password("plain-secret", settings.auth_secret),
        "is_default": False,
    }
    consumer = _consumer(settings)
    message = FakeMessage({"to": "alumno@test.com", "subject": "Test", "body": "Hello", "sending_account_id": 42})

    repository = MagicMock()
    repository.get.return_value = account
    with patch("unq_cert_email.consumer.SendingAccountRepository", return_value=repository), patch(
        "unq_cert_email.consumer.send_email"
    ) as send:
        await consumer._on_message(message)

    smtp_settings = send.call_args.args[0]
    assert smtp_settings.host == "smtp.unq.edu.ar"
    assert smtp_settings.port == 465
    assert smtp_settings.user == "certs@unq.edu.ar"
    assert smtp_settings.password == "plain-secret"
    assert smtp_settings.from_address == "certs@unq.edu.ar"
    assert smtp_settings.from_name == "UNQ Certs"
    message.ack.assert_awaited_once()
    consumer._channel.default_exchange.publish.assert_not_awaited()


@pytest.mark.asyncio
async def test_consumer_uses_default_account_when_message_has_no_account_id() -> None:
    settings = EmailServiceSettings(auth_secret="test-secret")
    account = {
        "id": 7,
        "from_name": "UNQ Default",
        "from_address": "default@unq.edu.ar",
        "smtp_host": "smtp.default.test",
        "smtp_port": 587,
        "smtp_use_tls": False,
        "smtp_user": "default@unq.edu.ar",
        "smtp_password_encrypted": encrypt_password("default-secret", settings.auth_secret),
        "is_default": True,
    }
    consumer = _consumer(settings)
    message = FakeMessage({"to": "alumno@test.com", "subject": "Test", "body": "Hello"})

    repository = MagicMock()
    repository.get_default.return_value = account
    with patch("unq_cert_email.consumer.SendingAccountRepository", return_value=repository), patch(
        "unq_cert_email.consumer.send_email"
    ) as send:
        await consumer._on_message(message)

    smtp_settings = send.call_args.args[0]
    assert smtp_settings.host == "smtp.default.test"
    assert smtp_settings.use_tls is False
    assert smtp_settings.password == "default-secret"


@pytest.mark.asyncio
async def test_consumer_moves_deleted_referenced_account_to_failed_without_retry() -> None:
    consumer = _consumer()
    message = FakeMessage({"to": "alumno@test.com", "subject": "Test", "body": "Hello", "sending_account_id": 999})

    repository = MagicMock()
    repository.get.return_value = None
    with patch("unq_cert_email.consumer.SendingAccountRepository", return_value=repository), patch(
        "unq_cert_email.consumer.send_email"
    ) as send:
        await consumer._on_message(message)

    send.assert_not_called()
    consumer._channel.default_exchange.publish.assert_awaited_once()
    _, kwargs = consumer._channel.default_exchange.publish.await_args
    assert kwargs["routing_key"] == "email_send_failed"
    failed_message = consumer._channel.default_exchange.publish.await_args.args[0]
    assert failed_message.headers["x-retry-count"] == 0
    assert failed_message.headers["x-original-routing-key"] == "email_send"
    message.ack.assert_awaited_once()
