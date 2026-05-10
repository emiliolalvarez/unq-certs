from __future__ import annotations

from fastapi import APIRouter, Query, Request

from .db.repositories.certificate_repository import CertificateRepository
from .microsite_models import CertificateListResponse, CertificateSummaryDTO, short_hash
from .services.explorer_url import build_tx_explorer_url

router = APIRouter()


@router.get("/v1/microsite/certificates", response_model=CertificateListResponse)
async def list_certificates(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    cursor: int | None = Query(default=None, gt=0),
) -> CertificateListResponse:
    settings = request.app.state.settings
    conn_factory = request.app.state.conn_factory

    repo = CertificateRepository(conn_factory=conn_factory)
    page = repo.list_page(limit=limit, cursor=cursor)

    dtos = [
        CertificateSummaryDTO(
            id=item.id,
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
        )
        for item in page.items
    ]

    return CertificateListResponse(
        items=dtos,
        next_cursor=page.next_cursor,
        limit=limit,
    )
