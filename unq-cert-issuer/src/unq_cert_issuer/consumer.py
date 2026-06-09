from __future__ import annotations

import asyncio
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

import aio_pika
import aio_pika.abc

from .config import IssuerSettings
from .ethereum import EthereumConnector
from .pipeline.factory import build_context, build_default_pipeline

logger = logging.getLogger("unq_cert_issuer.consumer")

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pipeline")


class CertificateConsumer:
    def __init__(self, settings: IssuerSettings, ethereum: EthereumConnector) -> None:
        self._settings = settings
        self._ethereum = ethereum
        self._queue: asyncio.Queue[tuple[aio_pika.abc.AbstractIncomingMessage, dict]] = asyncio.Queue()
        self._task: asyncio.Task | None = None
        self._channel: aio_pika.abc.AbstractChannel | None = None

    async def start(self) -> None:
        conn = await aio_pika.connect_robust(self._settings.rabbitmq_url)
        channel = await conn.channel()
        self._channel = channel
        await channel.set_qos(prefetch_count=self._settings.batch_size)
        amqp_queue = await channel.declare_queue(self._settings.rabbitmq_queue, durable=True)
        await channel.declare_queue(self._settings.rabbitmq_failed_queue, durable=True)
        await amqp_queue.consume(self._on_message)
        logger.info(
            "Consumer started: queue=%s failed_queue=%s batch_size=%d timeout=%.1fs",
            self._settings.rabbitmq_queue,
            self._settings.rabbitmq_failed_queue,
            self._settings.batch_size,
            self._settings.batch_timeout,
        )
        self._task = asyncio.create_task(self._batch_loop())

    async def _on_message(self, message: aio_pika.abc.AbstractIncomingMessage) -> None:
        try:
            cert = json.loads(message.body)
        except json.JSONDecodeError as exc:
            logger.error("Malformed message, discarding: %s", exc)
            await message.ack()
            return
        await self._queue.put((message, cert))

    async def _batch_loop(self) -> None:
        loop = asyncio.get_running_loop()
        while True:
            batch_msgs: list[aio_pika.abc.AbstractIncomingMessage] = []
            batch_certs: list[dict] = []

            # Wait for first message
            msg, cert = await self._queue.get()
            batch_msgs.append(msg)
            batch_certs.append(cert)

            # Drain up to batch_size within batch_timeout
            deadline = loop.time() + self._settings.batch_timeout
            while len(batch_certs) < self._settings.batch_size:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    break
                try:
                    msg, cert = await asyncio.wait_for(self._queue.get(), timeout=remaining)
                    batch_msgs.append(msg)
                    batch_certs.append(cert)
                except asyncio.TimeoutError:
                    break

            logger.info("Processing batch of %d certificate(s)", len(batch_certs))
            await self._run_pipeline(loop, batch_msgs, batch_certs)

    async def _run_pipeline(
        self,
        loop: asyncio.AbstractEventLoop,
        messages: list[aio_pika.abc.AbstractIncomingMessage],
        certs: list[dict],
    ) -> None:
        settings = self._settings
        ethereum = self._ethereum

        def _sync_pipeline() -> tuple[bool, str | None]:
            context = build_context(certs, settings, ethereum)
            pipeline = build_default_pipeline(settings, save=True)
            result = pipeline.run(context)
            if result.errors:
                return False, _format_failure_reason(result.errors)
            return True, None

        try:
            success, failure_reason = await loop.run_in_executor(_executor, _sync_pipeline)
        except Exception as exc:
            logger.error("Pipeline raised exception: %s", exc, exc_info=True)
            success = False
            failure_reason = str(exc)

        if success:
            for msg in messages:
                await msg.ack()
            logger.info("Batch of %d acked", len(messages))
        else:
            try:
                await self._publish_failed_messages(messages, certs, failure_reason)
            except Exception as exc:
                logger.error("Could not publish failed batch to quarantine queue: %s", exc, exc_info=True)
                return
            for msg in messages:
                await msg.ack()
            logger.warning(
                "Batch of %d moved to failed queue %s and acked",
                len(messages),
                self._settings.rabbitmq_failed_queue,
            )

    async def _publish_failed_messages(
        self,
        messages: list[aio_pika.abc.AbstractIncomingMessage],
        certs: list[dict],
        failure_reason: str | None,
    ) -> None:
        if self._channel is None:
            raise RuntimeError("RabbitMQ channel is not initialized")

        failure = {
            "reason": failure_reason or "Pipeline failed",
            "failed_at": datetime.now(timezone.utc).isoformat(),
            "original_queue": self._settings.rabbitmq_queue,
            "batch_size": len(certs),
        }
        for msg, cert in zip(messages, certs, strict=True):
            body = dict(cert)
            body["_failure"] = failure
            await self._channel.default_exchange.publish(
                aio_pika.Message(
                    body=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                    content_type="application/json",
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                ),
                routing_key=self._settings.rabbitmq_failed_queue,
            )


def _format_failure_reason(errors: Any) -> str:
    if isinstance(errors, (list, tuple)):
        return "; ".join(str(error) for error in errors)
    return str(errors)
