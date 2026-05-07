from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.templating import Jinja2Templates

from .config import Settings
from .routes import router
from .template_engine import TemplateEngine
from .validator import CertificateValidator

logger = logging.getLogger("unq_cert_tools")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    logger.info("Loading config: issuer_id=%s", settings.issuer_id)

    # Load templates
    engine = TemplateEngine(settings.templates_dir)
    templates = engine.list_templates()
    logger.info("Loaded %d template(s): %s", len(templates), templates)

    # Load validator
    validator = None
    if settings.validate_certificates and settings.schema_path.is_file():
        validator = CertificateValidator(settings.schema_path)
        logger.info("Schema validation enabled: %s", settings.schema_path)
    elif settings.validate_certificates:
        logger.warning(
            "Schema validation enabled but schema not found at %s",
            settings.schema_path,
        )

    app.state.settings = settings
    app.state.engine = engine
    app.state.validator = validator
    app.state.ui_templates = Jinja2Templates(directory=str(settings.ui_dir))

    yield


app = FastAPI(
    title="unq-cert-tools",
    description="Unsigned Blockcerts v3 certificate generation API for UNQ",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "unq_cert_tools.main:app",
        host="0.0.0.0",
        port=8004,
        reload=False,
    )
