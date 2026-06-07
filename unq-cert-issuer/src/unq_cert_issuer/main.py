from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import IssuerSettings
from .consumer import CertificateConsumer
from .db import init_db
from .db.connection import _get_conn
from .ethereum import EthereumConnector
from .microsite_routes import router as microsite_router
from .routes import router

logger = logging.getLogger("unq_cert_issuer")


def build_ethereum_connector(settings: IssuerSettings) -> EthereumConnector:
    return EthereumConnector(settings.rpc_url, headers=settings.rpc_headers or None)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = IssuerSettings()
    logger.info(
        "Config: chain=%s issuing_address=%s",
        settings.chain,
        settings.issuing_address,
    )

    ethereum = build_ethereum_connector(settings)
    if ethereum.is_connected():
        logger.info("Connected to Ethereum RPC: chain_id=%d", ethereum.get_chain_id())
    else:
        logger.warning("Cannot connect to Ethereum RPC: %s", settings.rpc_url)

    # Init MySQL (creates table if not exists)
    init_db(
        host=settings.mysql_host,
        port=settings.mysql_port,
        db=settings.mysql_db,
        user=settings.mysql_user,
        password=settings.mysql_password,
    )

    # Start RabbitMQ consumer
    consumer = CertificateConsumer(settings, ethereum)
    await consumer.start()

    app.state.settings = settings
    app.state.ethereum = ethereum
    app.state.conn_factory = _get_conn

    yield


app = FastAPI(
    title="unq-cert-issuer",
    description="Pipeline-based Blockcerts v3 certificate signing and Ethereum anchoring",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)
app.include_router(microsite_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "unq_cert_issuer.main:app",
        host="0.0.0.0",
        port=8005,
        reload=False,
    )
