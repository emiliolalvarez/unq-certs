from __future__ import annotations

import base64
import json
import re
import zlib
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

_UID_RE = re.compile(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
)

from .context import VerificationContext
from .models import CertificateInfo, VerifyRequest, VerifyResponse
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

    # Extract certificate info for display
    cert_info = None
    if ctx.all_passed:
        subj = certificate.get("credentialSubject", {})
        tx_hash = ctx.tx_hash or ""
        explorer_url = ""
        if tx_hash:
            tx_id = tx_hash if tx_hash.startswith("0x") else f"0x{tx_hash}"
            # Derive explorer URL from chain_id
            chain_id = ctx.anchor_chain_id or settings.chain_id
            if chain_id == 11155111:
                explorer_url = f"https://sepolia.etherscan.io/tx/{tx_id}"
            elif chain_id == 1:
                explorer_url = f"https://etherscan.io/tx/{tx_id}"
            elif settings.explorer_base_url:
                base = settings.explorer_base_url.rstrip("/").removesuffix("/api")
                explorer_url = f"{base}/tx/{tx_id}"

        # Extract issuer info from profile (fetched during DID resolution)
        profile = ctx.issuer_profile or {}
        issuer_name = profile.get("name", "")
        issuer_image = profile.get("image", "")

        cert_info = CertificateInfo(
            name=certificate.get("name", ""),
            recipient_name=subj.get("name", ""),
            degree=subj.get("educationalCredentialAwarded", ""),
            grade=subj.get("finalGrade", ""),
            institution=subj.get("alumniOf", {}).get("id", "") if isinstance(subj.get("alumniOf"), dict) else str(subj.get("alumniOf", "")),
            issuer=certificate.get("issuer", ""),
            issuer_name=issuer_name,
            issuer_image=issuer_image,
            issuance_date=certificate.get("issuanceDate", ""),
            tx_hash=tx_hash,
            explorer_url=explorer_url,
        )

    return VerifyResponse(valid=ctx.all_passed, steps=ctx.steps, certificate_info=cert_info)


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


@router.get("/v1/cert/{uid}")
async def fetch_cert_by_uid(uid: str, request: Request) -> Response:
    if not _UID_RE.match(uid):
        raise HTTPException(status_code=400, detail="Invalid certificate identifier")
    settings = request.app.state.settings
    url = f"{settings.microsite_base_url}/v1/microsite/certs/{uid}"
    async with httpx.AsyncClient(verify=False) as client:
        try:
            resp = await client.get(url, timeout=10.0)
        except httpx.RequestError:
            raise HTTPException(status_code=502, detail="Could not reach microsite")
    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail="Certificate not found")
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Unexpected response from microsite")
    return Response(content=resp.content, media_type="application/json")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    templates = request.app.state.templates
    return templates.TemplateResponse(request=request, name="index.html")


@router.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok"}
