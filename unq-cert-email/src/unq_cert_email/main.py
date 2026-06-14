from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import aio_pika
from fastapi import FastAPI

from .config import EmailServiceSettings
from .consumer import EmailConsumer
from .db import get_conn, init_db, migrate_legacy_email_settings_to_sending_account
from .routes import router

logger = logging.getLogger(__name__)


class _Publisher:
    """Thin wrapper around a channel for publishing to the email queue."""

    def __init__(self, channel: aio_pika.abc.AbstractChannel, queue_name: str) -> None:
        self._channel = channel
        self._queue_name = queue_name

    async def publish(self, body: bytes) -> None:
        await self._channel.default_exchange.publish(
            aio_pika.Message(body=body, delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
            routing_key=self._queue_name,
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = EmailServiceSettings()
    logger.info("Starting unq-cert-email service")

    # Init MySQL (creates/migrates email_settings table)
    init_db(
        host=settings.mysql_host,
        port=settings.mysql_port,
        db=settings.mysql_db,
        user=settings.mysql_user,
        password=settings.mysql_password,
    )
    migrate_legacy_email_settings_to_sending_account(
        get_conn,
        from_name=settings.from_name,
        from_address=settings.from_address,
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        smtp_use_tls=settings.smtp_use_tls,
    )
    logger.info("Database initialized")

    # Connect RabbitMQ and start consumer
    consumer = EmailConsumer(
        amqp_url=settings.rabbitmq_url,
        queue_name=settings.email_queue,
        settings=settings,
        conn_factory=get_conn,
    )
    await consumer.start()
    logger.info("RabbitMQ consumer started")

    # Publisher for the send endpoint
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    await channel.declare_queue(settings.email_queue, durable=True)
    publisher = _Publisher(channel, settings.email_queue)

    app.state.settings = settings
    app.state.conn_factory = get_conn
    app.state.publisher = publisher

    yield

    await consumer.stop()


app = FastAPI(
    title="unq-cert-email",
    description="Email sending service for UNQ-Cert",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "unq_cert_email.main:app",
        host="0.0.0.0",
        port=8011,
        reload=False,
    )
