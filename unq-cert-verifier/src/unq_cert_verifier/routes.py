from __future__ import annotations

import base64
import json
import zlib
from typing import Any

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse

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


@router.post("/v1/verify", response_model=VerifyResponse)
async def verify_certificate(body: VerifyRequest, request: Request) -> VerifyResponse:
    return await _run_verification(body.certificate, request)


@router.get("/v1/verify-encoded", response_model=VerifyResponse)
async def verify_encoded(
    request: Request,
    cert: str = Query(..., description="base64 URL-safe + zlib compressed certificate JSON"),
) -> VerifyResponse:
    """Verify a certificate from QR-encoded parameter (?cert=...)."""
    # Decode: base64 URL-safe → bytes → zlib inflate → JSON
    # Strip any existing padding, then re-pad correctly
    # (padding gets lost in URL encoding/decoding chain)
    clean = cert.rstrip("=")
    padded = clean + "=" * (-len(clean) % 4)
    compressed = base64.urlsafe_b64decode(padded)
    json_str = zlib.decompress(compressed).decode("utf-8")
    certificate = json.loads(json_str)

    return await _run_verification(certificate, request)


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    templates = request.app.state.templates
    return templates.TemplateResponse(request=request, name="index.html")


@router.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok"}
