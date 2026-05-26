from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from .db import get_revocation_list_summary, revoke_certificate
from .models import SignRequest, SignResponse, SignedCertificateResult
from .pipeline.factory import build_context, build_default_pipeline
from .revocation_status_list import (
    build_unsigned_status_list_credential,
    encode_revocation_bits,
    sign_status_list_credential,
)

router = APIRouter()


@router.post("/v1/certificates/sign", response_model=SignResponse)
async def sign_certificates(
    body: SignRequest,
    request: Request,
    save: bool = Query(default=True, description="Write signed certs to disk"),
    pdf: bool = Query(default=False, description="Generate PDFs"),
) -> SignResponse:
    settings = request.app.state.settings
    ethereum = request.app.state.ethereum

    # Override PDF setting from query param
    if pdf:
        settings = settings.model_copy(update={"generate_pdf": True})
    elif not save:
        settings = settings.model_copy(update={"generate_pdf": False})

    pipeline = build_default_pipeline(settings, save=save)
    context = build_context(body.certificates, settings, ethereum)

    result = pipeline.run(context)

    if result.errors:
        errors = [{"action": e.action, "message": e.message} for e in result.errors]
        raise HTTPException(
            status_code=500,
            detail={
                "message": f"Pipeline failed at action '{result.errors[0].action}'",
                "errors": errors,
                "completed_actions": result.completed_actions,
            },
        )

    certificates = []
    for cert_data in result.certificates:
        certificates.append(
            SignedCertificateResult(
                id=f"urn:uuid:{cert_data.uid}",
                filename=f"{cert_data.uid}.json",
                certificate=cert_data.signed_certificate or {},
                tx_hash=result.tx_hash,
                saved=save,
            )
        )

    return SignResponse(
        merkle_root=result.merkle_root_hex,
        tx_hash=result.tx_hash,
        certificates=certificates,
    )


@router.get("/health")
async def health(request: Request) -> dict[str, Any]:
    ethereum = request.app.state.ethereum
    try:
        connected = ethereum.is_connected()
        chain_id = ethereum.get_chain_id() if connected else None
    except Exception:
        connected = False
        chain_id = None

    return {
        "status": "ok" if connected else "degraded",
        "chain_connected": connected,
        "chain_id": chain_id,
    }


class RevokeRequest(BaseModel):
    reason: str | None = None


@router.post("/v1/certificates/{certificate_id}/revoke")
async def revoke_issued_certificate(certificate_id: int, body: RevokeRequest) -> dict[str, Any]:
    ok = revoke_certificate(certificate_id=certificate_id, reason=body.reason)
    if not ok:
        raise HTTPException(status_code=404, detail="Certificate not found")
    return {"status": "ok", "certificate_id": certificate_id, "revoked": True}


@router.get("/status/revocation/{list_number}")
async def get_revocation_status_list(
    list_number: int,
    request: Request,
) -> dict[str, Any]:
    settings = request.app.state.settings
    summary = get_revocation_list_summary(list_number=list_number)
    if summary is None:
        raise HTTPException(status_code=404, detail="Status list not found")

    list_credential_url = f"{settings.revocation_base_url}/{list_number}"
    encoded_list = encode_revocation_bits(
        capacity=int(summary["capacity"]),
        revoked_indices=[int(i) for i in summary["revoked_indices"]],
    )
    unsigned = build_unsigned_status_list_credential(
        issuer_did=settings.verification_method.split("#", 1)[0],
        list_credential_url=list_credential_url,
        list_number=list_number,
        encoded_list=encoded_list,
    )
    return sign_status_list_credential(
        credential=unsigned,
        private_key_path=settings.private_key_path,
        verification_method=settings.verification_method,
    )
