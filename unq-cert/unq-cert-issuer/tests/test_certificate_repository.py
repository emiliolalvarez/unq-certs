from __future__ import annotations

import json
from datetime import datetime
from unittest.mock import MagicMock, call

import pytest

from unq_cert_issuer.db.repositories.certificate_repository import (
    CertificatePage,
    CertificateRepository,
    CertificateSummary,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_NOW = datetime(2026, 5, 10, 12, 0, 0)


def _make_row(
    id: int,
    recipient_name: str = "Alice",
    merkle_root: str | None = "0xabc",
    tx_hash: str | None = "0xdef",
    chain_type: str = "ethereum_sepolia",
    filename: str = "cert.json",
) -> dict:
    return {
        "id": id,
        "created_at": _NOW,
        "merkle_root": merkle_root,
        "tx_hash": tx_hash,
        "chain_type": chain_type,
        "filename": filename,
        "recipient_name": recipient_name,
    }


def _make_conn_factory(rows: list[dict]) -> tuple[MagicMock, MagicMock]:
    """Return (conn_factory, cursor_mock).

    The conn_factory is callable and acts as a context manager that yields *conn*.
    conn has a cursor() context manager that yields *cur*.
    cur.fetchall() returns *rows*.
    """
    cur = MagicMock()
    cur.fetchall.return_value = rows

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    conn_factory = MagicMock(return_value=conn)
    return conn_factory, cur


def _make_conn_factory_fetchone(row: dict | None) -> tuple[MagicMock, MagicMock]:
    cur = MagicMock()
    cur.fetchone.return_value = row

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    conn_factory = MagicMock(return_value=conn)
    return conn_factory, cur


# ---------------------------------------------------------------------------
# list_page tests
# ---------------------------------------------------------------------------


def test_list_page_no_cursor_returns_next_cursor_when_more_rows():
    """First page: mock returns limit+1 rows → next_cursor = id of row at index limit-1."""
    limit = 3
    # DB returns 4 rows (limit+1)
    db_rows = [_make_row(id=10 - i) for i in range(limit + 1)]  # ids: 10,9,8,7

    conn_factory, cur = _make_conn_factory(db_rows)
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=limit)

    assert len(page.items) == limit
    # next_cursor = id of last item returned (index limit-1 = 2 → id=8)
    assert page.next_cursor == db_rows[limit - 1]["id"]
    assert page.items[0].id == db_rows[0]["id"]


def test_list_page_with_cursor_passes_where_clause():
    """Passing cursor=5 should include WHERE id < 5 in the SQL."""
    limit = 2
    db_rows = [_make_row(id=4), _make_row(id=3)]  # exactly limit rows → no next page

    conn_factory, cur = _make_conn_factory(db_rows)
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=limit, cursor=5)

    # Verify that execute was called with params containing the cursor value
    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: list = execute_args[0][1]

    assert "WHERE id < %s" in sql_str
    assert params[0] == 5  # cursor is first param


def test_list_page_exactly_limit_rows_no_next_cursor():
    """When DB returns exactly *limit* rows there are no more pages."""
    limit = 3
    db_rows = [_make_row(id=i) for i in range(limit)]

    conn_factory, _ = _make_conn_factory(db_rows)
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=limit)

    assert len(page.items) == limit
    assert page.next_cursor is None


def test_list_page_empty_result():
    """Empty DB table → items=[], next_cursor=None."""
    conn_factory, _ = _make_conn_factory([])
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=10)

    assert page.items == []
    assert page.next_cursor is None


# ---------------------------------------------------------------------------
# insert tests
# ---------------------------------------------------------------------------


def test_insert_executes_correct_sql():
    """insert() should run INSERT with JSON-serialised body and all other fields."""
    body = {"credentialSubject": {"name": "Bob"}}
    merkle_root = "0x111"
    tx_hash = "0x222"
    chain_type = "ethereum_mainnet"
    filename = "bob_cert.json"

    cur = MagicMock()
    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
    conn_factory = MagicMock(return_value=conn)

    repo = CertificateRepository(conn_factory=conn_factory)
    repo.insert(
        body=body,
        merkle_root=merkle_root,
        tx_hash=tx_hash,
        chain_type=chain_type,
        filename=filename,
    )

    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: tuple = execute_args[0][1]

    assert "INSERT INTO issued_certificates" in sql_str
    assert params[0] == json.dumps(body)
    assert params[1] == merkle_root
    assert params[2] == tx_hash
    assert params[3] == chain_type
    assert params[4] == filename
    conn.commit.assert_called_once()
