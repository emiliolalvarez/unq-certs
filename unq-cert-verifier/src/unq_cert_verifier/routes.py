from __future__ import annotations

import base64
import json
import zlib
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .context import VerificationContext
from .models import VerifyRequest, VerifyResponse
from .verifier import build_verification_pipeline

router = APIRouter()


async def _run_verification(certificate: dict, request: Request) -> VerifyResponse:
    settings = request.app.state.settings
    http_client = request.app.state.http_client

    ctx = VerificationContext(
        certificate=certificate,
        settings=settings,
        http_client=http_client,
    )

    runner = build_verification_pipeline()
    ctx = await runner.run(ctx)

    return VerifyResponse(valid=ctx.all_passed, steps=ctx.steps)


def _decode_cert_param(encoded: str) -> dict:
    """Decode base64 URL-safe + zlib compressed certificate JSON."""
    clean = encoded.strip().rstrip("=")
    padded = clean + "=" * (-len(clean) % 4)
    compressed = base64.urlsafe_b64decode(padded)
    json_str = zlib.decompress(compressed).decode("utf-8")
    return json.loads(json_str)


@router.post("/v1/verify", response_model=VerifyResponse)
async def verify_certificate(body: VerifyRequest, request: Request) -> VerifyResponse:
    return await _run_verification(body.certificate, request)


class VerifyEncodedRequest(BaseModel):
    cert: str


@router.post("/v1/verify-encoded", response_model=VerifyResponse)
async def verify_encoded(body: VerifyEncodedRequest, request: Request) -> VerifyResponse:
    """Verify a certificate from base64 URL-safe + zlib encoded string."""
    certificate = _decode_cert_param(body.cert)
    return await _run_verification(certificate, request)


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    templates = request.app.state.templates
    return templates.TemplateResponse(request=request, name="index.html")


@router.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok"}
