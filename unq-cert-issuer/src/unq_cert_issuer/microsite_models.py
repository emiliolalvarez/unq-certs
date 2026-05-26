from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel


class CertificateSummaryDTO(BaseModel):
    id: int
    uid: str | None
    created_at: datetime
    merkle_root: str | None
    merkle_root_short: str | None   # "0xabc1...ef34" o None
    tx_hash: str | None
    tx_hash_short: str | None       # "0x1a2b...3c4d" o None
    tx_explorer_url: str | None
    chain_type: str
    filename: str
    recipient_name: str             # "" si no existe
    status: str


class CertificateListResponse(BaseModel):
    items: list[CertificateSummaryDTO]
    next_cursor: int | None
    limit: int


class VerifyUrlResponse(BaseModel):
    url: str


def short_hash(value: str | None) -> str | None:
    """Trunca un hash largo: primeros 6 chars + '...' + últimos 4."""
    if not value or len(value) <= 12:
        return value
    return f"{value[:6]}...{value[-4:]}"
