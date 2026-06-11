from __future__ import annotations

from .connection import _get_conn, init_db  # noqa: F401
from .repositories.certificate_repository import CertificateRepository
from .repositories.revocation_repository import RevocationRepository

__all__ = [
    "init_db",
    "_get_conn",
    "insert_certificate",
    "reserve_revocation_slot",
    "bind_revocation_slot",
    "release_revocation_slot",
    "get_revocation_state",
    "get_revocation_state_by_list_index",
    "get_revocation_list_summary",
    "revoke_certificate",
]


def insert_certificate(
    body: dict,
    merkle_root: str | None,
    tx_hash: str | None,
    chain_type: str,
    filename: str,
    chain_id: int | None = None,
    ) -> int:
    """Backward-compatible shim: delegates to CertificateRepository.insert()."""
    repo = CertificateRepository(conn_factory=_get_conn)
    return repo.insert(
        body=body,
        merkle_root=merkle_root,
        tx_hash=tx_hash,
        chain_type=chain_type,
        filename=filename,
        chain_id=chain_id,
    )


def reserve_revocation_slot(capacity: int) -> tuple[int, int, int]:
    repo = RevocationRepository(conn_factory=_get_conn)
    slot = repo.reserve_slot(capacity=capacity)
    return slot.entry_id, slot.list_number, slot.status_index


def bind_revocation_slot(entry_id: int, certificate_id: int) -> None:
    repo = RevocationRepository(conn_factory=_get_conn)
    repo.bind_certificate(entry_id=entry_id, certificate_id=certificate_id)


def release_revocation_slot(entry_id: int) -> None:
    repo = RevocationRepository(conn_factory=_get_conn)
    repo.release_slot(entry_id=entry_id)


def get_revocation_state(certificate_id: int) -> dict | None:
    repo = RevocationRepository(conn_factory=_get_conn)
    state = repo.get_state(certificate_id=certificate_id)
    if state is None:
        return None
    return {
        "certificate_id": state.certificate_id,
        "list_number": state.list_number,
        "status_index": state.status_index,
        "status_id": state.status_id,
        "revoked_reason": state.revoked_reason,
    }


def revoke_certificate(certificate_id: int, reason: str | None = None) -> bool:
    repo = RevocationRepository(conn_factory=_get_conn)
    return repo.revoke(certificate_id=certificate_id, reason=reason)


def get_revocation_state_by_list_index(list_number: int, status_index: int) -> dict | None:
    repo = RevocationRepository(conn_factory=_get_conn)
    state = repo.get_state_by_list_index(list_number=list_number, status_index=status_index)
    if state is None:
        return None
    return {
        "certificate_id": state.certificate_id,
        "list_number": state.list_number,
        "status_index": state.status_index,
        "status_id": state.status_id,
        "revoked_reason": state.revoked_reason,
    }


def get_revocation_list_summary(list_number: int) -> dict | None:
    repo = RevocationRepository(conn_factory=_get_conn)
    summary = repo.get_list_summary(list_number=list_number)
    if summary is None:
        return None
    return {
        "list_number": summary.list_number,
        "capacity": summary.capacity,
        "next_index": summary.next_index,
        "version": summary.version,
        "revoked_indices": summary.revoked_indices,
    }
