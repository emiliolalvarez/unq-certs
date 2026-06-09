import asyncio
import json
from types import SimpleNamespace

import pytest

from unq_cert_issuer import consumer as consumer_module
from unq_cert_issuer.config import IssuerSettings
from unq_cert_issuer.consumer import CertificateConsumer


class FakeMessage:
    def __init__(self) -> None:
        self.acked = False
        self.nacked = False
        self.requeue = None

    async def ack(self) -> None:
        self.acked = True

    async def nack(self, requeue: bool = False) -> None:
        self.nacked = True
        self.requeue = requeue


class FakeExchange:
    def __init__(self) -> None:
        self.published: list[tuple[object, str]] = []

    async def publish(self, message: object, routing_key: str) -> None:
        self.published.append((message, routing_key))


def test_pipeline_failure_moves_messages_to_failed_queue_and_acks(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = IssuerSettings(
        rabbitmq_queue="custom_unsigned",
    )
    certificate = {"id": "cert-1", "name": "Ada"}
    incoming = FakeMessage()
    exchange = FakeExchange()
    consumer = CertificateConsumer(settings, ethereum=object())
    consumer._channel = SimpleNamespace(default_exchange=exchange)  # type: ignore[assignment]

    class FailedPipeline:
        def run(self, context: object) -> object:
            return SimpleNamespace(errors=["missing RPC URL"])

    monkeypatch.setattr(consumer_module, "build_context", lambda certs, settings, ethereum: object())
    monkeypatch.setattr(consumer_module, "build_default_pipeline", lambda settings, save: FailedPipeline())

    async def run() -> None:
        loop = asyncio.get_running_loop()
        await consumer._run_pipeline(loop, [incoming], [certificate])  # type: ignore[list-item]

    asyncio.run(run())

    assert incoming.acked is True
    assert incoming.nacked is False
    assert len(exchange.published) == 1
    published, routing_key = exchange.published[0]
    assert routing_key == "custom_unsigned_failed"
    body = json.loads(published.body.decode("utf-8"))
    assert body["id"] == "cert-1"
    assert body["name"] == "Ada"
    assert body["_failure"]["reason"] == "missing RPC URL"
    assert body["_failure"]["original_queue"] == "custom_unsigned"
    assert body["_failure"]["batch_size"] == 1
    assert "failed_at" in body["_failure"]


def test_pipeline_failure_does_not_ack_when_failed_queue_publish_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = IssuerSettings(rabbitmq_queue="custom_unsigned")
    incoming = FakeMessage()
    consumer = CertificateConsumer(settings, ethereum=object())

    class FailingExchange:
        async def publish(self, message: object, routing_key: str) -> None:
            raise RuntimeError("broker unavailable")

    class FailedPipeline:
        def run(self, context: object) -> object:
            return SimpleNamespace(errors=["boom"])

    consumer._channel = SimpleNamespace(default_exchange=FailingExchange())  # type: ignore[assignment]
    monkeypatch.setattr(consumer_module, "build_context", lambda certs, settings, ethereum: object())
    monkeypatch.setattr(consumer_module, "build_default_pipeline", lambda settings, save: FailedPipeline())

    async def run() -> None:
        loop = asyncio.get_running_loop()
        await consumer._run_pipeline(loop, [incoming], [{"id": "cert-1"}])  # type: ignore[list-item]

    asyncio.run(run())

    assert incoming.acked is False
    assert incoming.nacked is False
