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
    chain_type: str
    chain_id: int | None = None
    filename: str
    recipient_name: str             # "" si no existe
    status: str


class CertificateListResponse(BaseModel):
    items: list[CertificateSummaryDTO]
    next_cursor: int | None
    limit: int
    current_chain: str  # cadena configurada actualmente, para UI
    current_chain_id: int


class VerifyUrlResponse(BaseModel):
    url: str


class TransactionDetailDTO(BaseModel):
    hash: str
    status: str
    block_number: int | None
    block_hash: str | None
    confirmations: int
    timestamp: int | None
    from_address: str
    to_address: str | None
    value_wei: str
    nonce: int
    transaction_index: int | None
    input: str
    gas_limit: str
    gas_used: str | None
    gas_price: str | None
    effective_gas_price: str | None
    fee_wei: str | None
    chain: str
    chain_id: int


def short_hash(value: str | None) -> str | None:
    """Trunca un hash largo: primeros 6 chars + '...' + últimos 4."""
    if not value or len(value) <= 12:
        return value
    return f"{value[:6]}...{value[-4:]}"
