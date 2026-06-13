from __future__ import annotations

import json
import logging
from typing import Callable

import aio_pika

from .mailer import Attachment, EmailCommand, SmtpSettings, send_email

logger = logging.getLogger(__name__)

ConnFactory = Callable[[], "pymysql.Connection"]  # noqa: F821


class EmailConsumer:
    def __init__(self, amqp_url: str, queue_name: str, conn_factory: ConnFactory | None = None) -> None:
        self._amqp_url = amqp_url
        self._queue_name = queue_name
        self._conn_factory = conn_factory
        self._connection: aio_pika.RobustConnection | None = None
        self._channel: aio_pika.Channel | None = None

    async def start(self) -> None:
        self._connection = await aio_pika.connect_robust(self._amqp_url)
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=1)
        queue = await self._channel.declare_queue(self._queue_name, durable=True)
        await queue.consume(self._on_message)
        logger.info("EmailConsumer started, waiting for messages on %s", self._queue_name)

    async def stop(self) -> None:
        if self._channel and not self._channel.is_closed:
            await self._channel.close()
        if self._connection and not self._connection.is_closed:
            await self._connection.close()

    async def _on_message(self, message: aio_pika.abc.AbstractIncomingMessage) -> None:
        async with message.process(ignore_processed=True):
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
                settings = SmtpSettings(
                    host=data["smtp_host"],
                    port=int(data["smtp_port"]),
                    use_tls=bool(data["smtp_use_tls"]),
                    user=data["smtp_user"],
                    password=data["smtp_password"],
                    from_address=data["smtp_from_address"],
                    from_name=data.get("smtp_from_name", "Universidad Nacional de Quilmes"),
                )

                send_email(settings, command)
                await message.ack()
                logger.info("Email sent successfully to %s", command.to)

            except Exception:
                logger.exception("Failed to send email, rejecting message")
                await message.reject(requeue=True)
