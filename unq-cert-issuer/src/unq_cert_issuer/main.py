from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import IssuerSettings
from .ethereum import EthereumConnector
from .routes import router

logger = logging.getLogger("unq_cert_issuer")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = IssuerSettings()
    logger.info(
        "Config: chain=%s issuing_address=%s",
        settings.chain,
        settings.issuing_address,
    )

    ethereum = EthereumConnector(settings.rpc_url)
    if ethereum.is_connected():
        logger.info("Connected to Ethereum RPC: chain_id=%d", ethereum.get_chain_id())
    else:
        logger.warning("Cannot connect to Ethereum RPC: %s", settings.rpc_url)

    app.state.settings = settings
    app.state.ethereum = ethereum

    yield


app = FastAPI(
    title="unq-cert-issuer",
    description="Pipeline-based Blockcerts v3 certificate signing and Ethereum anchoring",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "unq_cert_issuer.main:app",
        host="0.0.0.0",
        port=8005,
        reload=False,
    )
