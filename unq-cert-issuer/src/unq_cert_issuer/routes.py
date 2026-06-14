    from __future__ import annotations

import base64
import json as _json
import logging
import re
import uuid
from datetime import date as date_type
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, EmailStr

from .db import get_revocation_list_summary, revoke_certificate
from .db.repositories.certificate_repository import CertificateFilters, CertificateRepository
from .microsite_models import (
    CertificateListResponse,
    CertificateSummaryDTO,
    TransactionDetailDTO,
    VerifyUrlResponse,
    short_hash,
)
from .models import SignRequest, SignResponse, SignedCertificateResult
from .pipeline.factory import build_context, build_default_pipeline
from .revocation_status_list import (
    build_unsigned_status_list_credential,
    encode_revocation_bits,
    sign_status_list_credential,
)

logger = logging.getLogger(__name__)
router = APIRouter()

_UID_RE = re.compile(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{12}$'
)
_TX_HASH_RE = re.compile(r"^(0x)?[0-9a-fA-F]{64}$")


def _normalize_uuid_v4(value: str) -> str | None:
    raw = value.strip()
    if raw.startswith("urn:uuid:"):
        raw = raw[len("urn:uuid:") :]
    try:
        parsed = uuid.UUID(raw)
    except ValueError:
        return None
    if parsed.version != 4:
        return None
    return str(parsed)


def _validate_uid(uid: str) -> str:
    normalized = _normalize_uuid_v4(uid)
    if normalized is None:
        raise HTTPException(status_code=400, detail="Invalid certificate identifier")
    return normalized


def _extract_uid_from_cert_body(body: dict) -> str | None:
    if not isinstance(body, dict):
        return None
    raw_id = body.get("id")
    if not isinstance(raw_id, str):
        return None
    return _normalize_uuid_v4(raw_id)


def _normalize_tx_hash(tx_hash: str) -> str:
    return tx_hash if tx_hash.startswith("0x") else f"0x{tx_hash}"


def _hex(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, bytes):
        return "0x" + value.hex()
    if hasattr(value, "hex"):
        raw = value.hex()
        return raw if raw.startswith("0x") else f"0x{raw}"
    return str(value)


def _int_or_none(value) -> int | None:
    if value is None:
        return None
    return int(value)


def _decimal_str(value: int | None) -> str | None:
    return str(value) if value is not None else None


def _normalize_tx_detail(tx: dict, receipt: dict | None, block: dict | None, latest_block: int, chain: str, chain_id: int) -> TransactionDetailDTO:
    tx_block_number = _int_or_none(tx.get("blockNumber"))
    receipt_block_number = _int_or_none(receipt.get("blockNumber")) if receipt else None
    block_number = receipt_block_number if receipt_block_number is not None else tx_block_number
    gas_used = _int_or_none(receipt.get("gasUsed")) if receipt else None
    effective_gas_price = _int_or_none(receipt.get("effectiveGasPrice")) if receipt else None
    gas_price = _int_or_none(tx.get("gasPrice"))
    fee_gas_price = effective_gas_price if effective_gas_price is not None else gas_price
    fee_wei = gas_used * fee_gas_price if gas_used is not None and fee_gas_price is not None else None
    status = "pending"
    if receipt is not None:
        status = "success" if int(receipt.get("status", 0)) == 1 else "failed"
    return TransactionDetailDTO(
        hash=_hex(tx.get("hash")) or "",
        status=status,
        block_number=block_number,
        block_hash=_hex((receipt or tx).get("blockHash")),
        confirmations=max(latest_block - block_number + 1, 0) if block_number is not None else 0,
        timestamp=_int_or_none(block.get("timestamp")) if block else None,
        from_address=str(tx.get("from")),
        to_address=tx.get("to"),
        value_wei=str(int(tx.get("value", 0))),
        nonce=int(tx.get("nonce", 0)),
        transaction_index=_int_or_none((receipt or tx).get("transactionIndex")),
        input=_hex(tx.get("input")) or "0x",
        gas_limit=str(int(tx.get("gas", 0))),
        gas_used=_decimal_str(gas_used),
        gas_price=_decimal_str(gas_price),
        effective_gas_price=_decimal_str(effective_gas_price),
        fee_wei=_decimal_str(fee_wei),
        chain=chain,
        chain_id=chain_id,
    )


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


@router.get("/v1/certificates/issued", response_model=CertificateListResponse)
async def list_issued_certificates(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    cursor: int | None = Query(default=None, gt=0),
    name: str | None = Query(default=None),
    date_from: date_type | None = Query(default=None),
    date_to: date_type | None = Query(default=None),
    merkle_root: str | None = Query(default=None),
) -> CertificateListResponse:
    settings = request.app.state.settings
    conn_factory = request.app.state.conn_factory

    filters = CertificateFilters(name=name, date_from=date_from, date_to=date_to, merkle_root=merkle_root)
    active_filters = filters if any([name, date_from, date_to, merkle_root]) else None

    repo = CertificateRepository(conn_factory=conn_factory)
    page = repo.list_page(limit=limit, cursor=cursor, filters=active_filters)

    dtos = [
        CertificateSummaryDTO(
            id=item.id,
            uid=_normalize_uuid_v4(item.filename.replace(".json", "")),
            created_at=item.created_at,
            merkle_root=item.merkle_root,
            merkle_root_short=short_hash(item.merkle_root),
            tx_hash=item.tx_hash,
            tx_hash_short=short_hash(item.tx_hash),
            chain_type=item.chain_type,
            chain_id=item.chain_id,
            filename=item.filename,
            recipient_name=item.recipient_name,
            status=item.status_code,
        )
        for item in page.items
    ]

    return CertificateListResponse(
        items=dtos,
        next_cursor=page.next_cursor,
        limit=limit,
        current_chain=settings.chain,
        current_chain_id=settings.chain_id,
    )


@router.get("/v1/transactions/{tx_hash}", response_model=TransactionDetailDTO)
async def get_transaction_detail(tx_hash: str, request: Request) -> TransactionDetailDTO:
    if not _TX_HASH_RE.match(tx_hash):
        raise HTTPException(status_code=400, detail="Invalid transaction hash")

    settings = request.app.state.settings
    ethereum = request.app.state.ethereum
    normalized_tx_hash = _normalize_tx_hash(tx_hash)
    tx = ethereum.get_transaction(normalized_tx_hash)
    if tx is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    receipt = ethereum.get_transaction_receipt(normalized_tx_hash)
    block_number = _int_or_none((receipt or tx).get("blockNumber"))
    block = ethereum.get_block(block_number) if block_number is not None else None
    latest_block = ethereum.get_latest_block_number()
    chain_id = ethereum.get_chain_id()

    return _normalize_tx_detail(
        tx=tx,
        receipt=receipt,
        block=block,
        latest_block=latest_block,
        chain=settings.chain,
        chain_id=chain_id,
    )


@router.get("/v1/certificates/issued/by-uid/{uid}")
async def get_issued_certificate_by_uid(uid: str, request: Request):
    _validate_uid(uid)
    repo = CertificateRepository(request.app.state.conn_factory)
    body = repo.get_body_by_uid(uid)
    if body is None:
        raise HTTPException(status_code=404, detail="Certificate not found")
    return Response(
        content=_json.dumps(body, separators=(",", ":"), ensure_ascii=False),
        media_type="application/json",
    )


@router.get("/v1/certificates/issued/{cert_id}/json")
async def download_issued_certificate_json(cert_id: int, request: Request):
    repo = CertificateRepository(request.app.state.conn_factory)
    cert = repo.get_by_id(cert_id)
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found")
    body = repo.get_body_by_id(cert_id)
    if body is None:
        raise HTTPException(status_code=404, detail="Certificate body not found")
    uid = cert.filename.replace(".json", "")
    return Response(
        content=_json.dumps(body, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{uid}.json"'},
    )


@router.get("/v1/certificates/issued/{cert_id}/pdf")
async def download_issued_certificate_pdf(cert_id: int, request: Request):
    settings = request.app.state.settings
    repo = CertificateRepository(request.app.state.conn_factory)
    cert = repo.get_by_id(cert_id)
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found")
    uid = cert.filename.replace(".json", "")
    pdf_path = Path(settings.signed_certs_dir) / f"{uid}.pdf"
    if not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(path=str(pdf_path), media_type="application/pdf", filename=f"{uid}.pdf")


@router.get("/v1/certificates/issued/{cert_id}/verify-url", response_model=VerifyUrlResponse)
async def get_issued_certificate_verify_url(cert_id: int, request: Request):
    settings = request.app.state.settings
    repo = CertificateRepository(request.app.state.conn_factory)
    cert = repo.get_by_id(cert_id)
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found")
    uid = cert.filename.replace(".json", "")
    if _normalize_uuid_v4(uid) is None:
        body = repo.get_body_by_id(cert_id)
        if body is None:
            raise HTTPException(status_code=404, detail="Certificate body not found")
        uid_from_body = _extract_uid_from_cert_body(body)
        if uid_from_body is None:
            raise HTTPException(
                status_code=422,
                detail="Certificate does not contain a valid UUID for verifier link",
            )
        uid = uid_from_body
    url = f"{settings.verifier_base_url}?uid={uid}"
    return VerifyUrlResponse(url=url)


class SendEmailRequest(BaseModel):
    email: EmailStr
    sending_account_id: int | None = None


@router.post("/v1/certificates/issued/{cert_id}/send-email")
async def send_issued_certificate_email(cert_id: int, body: SendEmailRequest, request: Request):
    repo = CertificateRepository(request.app.state.conn_factory)
    cert = repo.get_by_id(cert_id)
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found")

    uid = cert.filename.replace(".json", "")
    pdf_path = Path(request.app.state.settings.signed_certs_dir) / f"{uid}.pdf"
    if not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="PDF not found")

    cert_body = repo.get_body_by_id(cert_id)
    if cert_body is None:
        raise HTTPException(status_code=404, detail="Certificate body not found")

    verify_uid = _normalize_uuid_v4(uid)
    if verify_uid is None:
        verify_uid = _extract_uid_from_cert_body(cert_body)
        if verify_uid is None:
            raise HTTPException(
                status_code=422,
                detail="Certificate does not contain a valid UUID for verifier link",
            )

    verify_url = f"{request.app.state.settings.verifier_base_url}?uid={verify_uid}"
    recipient_name = cert_body.get("credentialSubject", {}).get("name", "")
    degree_name = cert_body.get("name", "")
    degree_name_safe = degree_name.replace("\r\n", " ").replace("\n", " ").strip()
    greeting = f"Hola {recipient_name}," if recipient_name else "Hola,"
    intro = (
        f"Adjuntamos tu certificado: {degree_name_safe}."
        if degree_name_safe
        else "Adjuntamos tu certificado."
    )
    email_body = "\n".join([
        greeting,
        "",
        intro,
        "",
        "Podes verificar su autenticidad en el siguiente enlace:",
        verify_url,
    ])

    pdf_bytes = pdf_path.read_bytes()
    pdf_base64 = base64.b64encode(pdf_bytes).decode("ascii")

    email_service_url = "http://unq-cert-email:8011/v1/email/send"
    payload = {
        "to": str(body.email),
        "subject": f"Tu certificado: {degree_name_safe}" if degree_name_safe else "Tu certificado",
        "body": email_body,
        "attachments": [
            {"filename": f"{uid}.pdf", "content_base64": pdf_base64, "mime_type": "application/pdf"}
        ],
    }
    if body.sending_account_id is not None:
        payload["sending_account_id"] = body.sending_account_id

    async with httpx.AsyncClient() as client:
        resp = await client.post(email_service_url, json=payload, timeout=10.0)

    if resp.status_code == 503:
        raise HTTPException(status_code=503, detail="Email sending is not configured")
    if resp.is_error:
        logger.error("Email service returned %s: %s", resp.status_code, resp.text)
        raise HTTPException(status_code=502, detail="Could not send email")

    return {"status": "ok", "sent_to": str(body.email)}
