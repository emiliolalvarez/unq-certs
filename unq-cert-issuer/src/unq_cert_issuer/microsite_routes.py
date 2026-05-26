from __future__ import annotations

import json as _json
import re
import uuid
from datetime import date as date_type
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response

_UID_RE = re.compile(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
)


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

from .db.repositories.certificate_repository import CertificateFilters, CertificateRepository
from .microsite_models import CertificateListResponse, CertificateSummaryDTO, VerifyUrlResponse, short_hash
from .services.explorer_url import build_tx_explorer_url

router = APIRouter()


@router.get("/v1/microsite/certificates", response_model=CertificateListResponse)
async def list_certificates(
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
            tx_explorer_url=build_tx_explorer_url(
                settings.explorer_tx_url_template, item.tx_hash
            ),
            chain_type=item.chain_type,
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
    )


@router.get("/v1/microsite/certs/{uid}")
async def get_certificate_by_uid(uid: str, request: Request):
    _validate_uid(uid)
    repo = CertificateRepository(request.app.state.conn_factory)
    body = repo.get_body_by_uid(uid)
    if body is None:
        raise HTTPException(status_code=404, detail="Certificate not found")
    return Response(
        content=_json.dumps(body, separators=(",", ":"), ensure_ascii=False),
        media_type="application/json",
    )


@router.get("/v1/microsite/certificates/{cert_id}/json")
async def download_certificate_json(cert_id: int, request: Request):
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


@router.get("/v1/microsite/certificates/{cert_id}/pdf")
async def download_certificate_pdf(cert_id: int, request: Request):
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


@router.get("/v1/microsite/certificates/{cert_id}/verify-url", response_model=VerifyUrlResponse)
async def get_verify_url(cert_id: int, request: Request):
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
