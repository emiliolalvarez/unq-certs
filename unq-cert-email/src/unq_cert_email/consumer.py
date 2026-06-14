from __future__ import annotations

import asyncio
import json
import logging
from typing import Callable

import aio_pika

from . import crypto as _crypto
from .config import EmailServiceSettings
from .db import get_default_sending_account, get_sending_account
from .mailer import Attachment, EmailCommand, SmtpSettings, send_email

logger = logging.getLogger(__name__)

MAX_RETRIES = 3

ConnFactory = Callable[[], "pymysql.Connection"]  # noqa: F821


class SendingAccountUnavailable(RuntimeError):
    """Terminal queue error for a missing/deleted selected account."""


class EmailConsumer:
    def __init__(
        self,
        amqp_url: str,
        queue_name: str,
        settings: EmailServiceSettings,
        conn_factory: ConnFactory,
    ) -> None:
        self._amqp_url = amqp_url
        self._queue_name = queue_name
        self._failed_queue_name = f"{queue_name}_failed"
        self._settings = settings
        self._conn_factory = conn_factory
        self._connection: aio_pika.RobustConnection | None = None
        self._channel: aio_pika.Channel | None = None

    async def start(self) -> None:
        self._connection = await aio_pika.connect_robust(self._amqp_url)
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=1)
        queue = await self._channel.declare_queue(self._queue_name, durable=True)
        self._failed_queue = await self._channel.declare_queue(
            self._failed_queue_name, durable=True,
        )
        await queue.consume(self._on_message)
        logger.info(
            "EmailConsumer started, waiting for messages on %s (failed -> %s)",
            self._queue_name, self._failed_queue_name,
        )

    async def stop(self) -> None:
        if self._channel and not self._channel.is_closed:
            await self._channel.close()
        if self._connection and not self._connection.is_closed:
            await self._connection.close()

    async def _on_message(self, message: aio_pika.abc.AbstractIncomingMessage) -> None:
        async with message.process(ignore_processed=True):
            retry_count = self._get_retry_count(message)
            try:
                data = json.loads(message.body.decode("utf-8"))
                command = EmailCommand(
                    to=data["to"],
                    subject=data["subject"],
                    body=data["body"],
                    attachments=[
                        Attachment(
                            filename=a["filename"],
                            content_base64=a["content_base64"],
                            mime_type=a.get("mime_type", "application/pdf"),
                        )
                        for a in data.get("attachments", [])
                    ] if data.get("attachments") else None,
                )
                settings = self._resolve_smtp_settings(data.get("sending_account_id"))

                if retry_count >= MAX_RETRIES:
                    logger.error("Max retries (%d) reached for email to %s, moving to %s", MAX_RETRIES, command.to, self._failed_queue_name)
                    await self._move_to_failed_queue(message, retry_count)
                    await message.ack()
                    return

                await asyncio.to_thread(send_email, settings, command)
                await message.ack()
                logger.info("Email sent successfully to %s", command.to)

            except SendingAccountUnavailable:
                logger.exception("Sending account is not available; moving directly to %s", self._failed_queue_name)
                await self._move_to_failed_queue(message, retry_count)
                await message.ack()
            except Exception:
                logger.exception("Failed to send email")
                await self._retry_or_move_to_failed_queue(message, retry_count)

    async def _retry_or_move_to_failed_queue(
        self,
        message: aio_pika.abc.AbstractIncomingMessage,
        retry_count: int,
    ) -> None:
        next_retry_count = retry_count + 1
        if next_retry_count >= MAX_RETRIES:
            logger.error(
                "Max retries (%d) reached, moving message to %s",
                MAX_RETRIES,
                self._failed_queue_name,
            )
            await self._move_to_failed_queue(message, next_retry_count)
        else:
            logger.warning(
                "Retrying email message (%d/%d)",
                next_retry_count,
                MAX_RETRIES,
            )
            await self._publish_message(
                message,
                routing_key=self._queue_name,
                retry_count=next_retry_count,
            )
        await message.ack()

    async def _move_to_failed_queue(
        self,
        message: aio_pika.abc.AbstractIncomingMessage,
        retry_count: int,
    ) -> None:
        await self._publish_message(
            message,
            routing_key=self._failed_queue_name,
            retry_count=retry_count,
            extra_headers={"x-original-routing-key": self._queue_name},
        )

    async def _publish_message(
        self,
        message: aio_pika.abc.AbstractIncomingMessage,
        routing_key: str,
        retry_count: int,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        if self._channel is None:
            raise RuntimeError("EmailConsumer channel is not initialized")

        headers = dict(message.headers or {})
        headers["x-retry-count"] = retry_count
        if extra_headers:
            headers.update(extra_headers)

        await self._channel.default_exchange.publish(
            aio_pika.Message(
                body=message.body,
                headers=headers,
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=routing_key,
        )

    def _resolve_smtp_settings(self, sending_account_id: int | None) -> SmtpSettings:
        if sending_account_id is None:
            account = get_default_sending_account(self._conn_factory)
        else:
            account = get_sending_account(self._conn_factory, int(sending_account_id))

        if account is None:
            raise SendingAccountUnavailable("Sending account is not configured")

        smtp_password = _crypto.decrypt_password(
            str(account["smtp_password_encrypted"]),
            self._settings.auth_secret,
        )

        return SmtpSettings(
            host=str(account["smtp_host"]),
            port=int(account["smtp_port"]),
            use_tls=bool(account["smtp_use_tls"]),
            user=str(account["smtp_user"]),
            password=smtp_password,
            from_address=str(account["from_address"]),
            from_name=str(account["from_name"]),
        )

    @staticmethod
    def _get_retry_count(message: aio_pika.abc.AbstractIncomingMessage) -> int:
        headers = message.headers or {}
        retry_count = headers.get("x-retry-count")
        if retry_count is not None:
            return int(retry_count)

        x_death = headers.get("x-death", [])
        if not x_death:
            return 0
        return max(
            (entry.get("count", 0) for entry in x_death),
            default=0,
        )
