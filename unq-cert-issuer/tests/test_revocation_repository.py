from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_issuer.db.repositories.revocation_repository import RevocationRepository


def _mock_conn(fetchone_values: list[dict | None]) -> tuple[MagicMock, MagicMock, MagicMock]:
    cur = MagicMock()
    cur.fetchone.side_effect = fetchone_values

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    conn_factory = MagicMock(return_value=conn)
    return conn_factory, conn, cur


def test_reserve_slot_creates_first_list_when_none_exists() -> None:
    conn_factory, conn, cur = _mock_conn([None])
    cur.lastrowid = 99

    repo = RevocationRepository(conn_factory=conn_factory)
    slot = repo.reserve_slot(capacity=100000)

    assert slot.list_number == 1
    assert slot.status_index == 0
    assert slot.entry_id == 99
    conn.commit.assert_called_once()


def test_revoke_is_idempotent_when_already_revoked() -> None:
    conn_factory, conn, _ = _mock_conn([{"status_id": 1, "status_list_id": 5}])

    repo = RevocationRepository(conn_factory=conn_factory)
    result = repo.revoke(certificate_id=10, reason="duplicate")

    assert result is True
    conn.commit.assert_called_once()


def test_get_state_returns_none_when_not_found() -> None:
    conn_factory, _, _ = _mock_conn([None])
    repo = RevocationRepository(conn_factory=conn_factory)

    assert repo.get_state(certificate_id=999) is None
