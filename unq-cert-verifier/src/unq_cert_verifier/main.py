from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from .config import VerifierSettings
from .routes import router

logger = logging.getLogger("unq_cert_verifier")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = VerifierSettings()
    logger.info("Config: rpc_url=%s did_resolver_url=%s", settings.rpc_url, settings.did_resolver_url)

    http_client = httpx.AsyncClient(verify=False, timeout=30.0)
    templates = Jinja2Templates(directory=str(settings.templates_dir))

    app.state.settings = settings
    app.state.http_client = http_client
    app.state.templates = templates

    yield

    await http_client.aclose()


app = FastAPI(
    title="unq-cert-verifier",
    description="Blockcerts v3 certificate verification service for UNQ",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)
app.mount("/static", StaticFiles(directory="templates/static"), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "unq_cert_verifier.main:app",
        host="0.0.0.0",
        port=8006,
        reload=False,
    )
