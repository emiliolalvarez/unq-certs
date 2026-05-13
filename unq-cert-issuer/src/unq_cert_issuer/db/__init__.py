from __future__ import annotations

from .connection import _get_conn, init_db  # noqa: F401
from .repositories.certificate_repository import CertificateRepository

__all__ = ["init_db", "_get_conn", "insert_certificate"]


def insert_certificate(
    body: dict,
    merkle_root: str | None,
    tx_hash: str | None,
    chain_type: str,
    filename: str,
) -> None:
    """Backward-compatible shim: delegates to CertificateRepository.insert()."""
    repo = CertificateRepository(conn_factory=_get_conn)
    repo.insert(
        body=body,
        merkle_root=merkle_root,
        tx_hash=tx_hash,
        chain_type=chain_type,
        filename=filename,
    )
