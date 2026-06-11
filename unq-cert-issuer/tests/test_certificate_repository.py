from __future__ import annotations

import json
from datetime import datetime
from unittest.mock import MagicMock, call

import pytest

from datetime import date

from unq_cert_issuer.db.repositories.certificate_repository import (
    CertificateFilters,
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
    chain_id: int | None = 11155111,
    filename: str = "cert.json",
) -> dict:
    return {
        "id": id,
        "created_at": _NOW,
        "merkle_root": merkle_root,
        "tx_hash": tx_hash,
        "chain_type": chain_type,
        "chain_id": chain_id,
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
    db_rows = [_make_row(id=7 + i) for i in range(limit + 1)]  # ids: 7,8,9,10

    conn_factory, cur = _make_conn_factory(db_rows)
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=limit)

    assert len(page.items) == limit
    # next_cursor = id of last item returned (index limit-1 = 2 → id=8)
    assert page.next_cursor == db_rows[limit - 1]["id"]
    assert page.items[0].id == db_rows[0]["id"]


def test_list_page_with_cursor_passes_where_clause():
    """Passing cursor=5 should include WHERE id > 5 in the SQL."""
    limit = 2
    db_rows = [_make_row(id=6), _make_row(id=7)]  # exactly limit rows → no next page

    conn_factory, cur = _make_conn_factory(db_rows)
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=limit, cursor=5)

    # Verify that execute was called with params containing the cursor value
    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: list = execute_args[0][1]

    assert "WHERE ic.id > %s" in sql_str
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


def test_list_page_selects_chain_id():
    """list_page() SQL SELECT includes ic.chain_id column."""
    conn_factory, cur = _make_conn_factory([])
    repo = CertificateRepository(conn_factory=conn_factory)

    repo.list_page(limit=10)

    sql_str: str = cur.execute.call_args[0][0]
    assert "ic.chain_id" in sql_str


def test_list_page_returns_chain_id():
    """list_page() maps chain_id from DB row to CertificateSummary.chain_id."""
    row = _make_row(id=1, chain_id=99118822)
    conn_factory, cur = _make_conn_factory([row])
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=10)

    assert len(page.items) == 1
    assert page.items[0].chain_id == 99118822


def test_list_page_chain_id_can_be_none():
    """list_page() handles NULL chain_id for legacy certificates."""
    row = _make_row(id=1, chain_id=None)
    conn_factory, cur = _make_conn_factory([row])
    repo = CertificateRepository(conn_factory=conn_factory)

    page = repo.list_page(limit=10)

    assert page.items[0].chain_id is None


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
    chain_id = 99118822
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
        chain_id=chain_id,
        filename=filename,
    )

    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: tuple = execute_args[0][1]

    assert "INSERT INTO issued_certificates" in sql_str
    assert "chain_id" in sql_str
    assert params[0] == json.dumps(body)
    assert params[1] == merkle_root
    assert params[2] == tx_hash
    assert params[3] == chain_type
    assert params[4] == chain_id  # non-None chain_id
    assert params[5] == filename
    conn.commit.assert_called_once()


def test_insert_defaults_chain_id_to_none():
    """insert() defaults chain_id to None when not provided."""
    cur = MagicMock()
    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)
    conn_factory = MagicMock(return_value=conn)

    repo = CertificateRepository(conn_factory=conn_factory)
    repo.insert(
        body={},
        merkle_root="0x",
        tx_hash="0x",
        chain_type="test",
        filename="test.json",
    )

    params: tuple = cur.execute.call_args[0][1]
    assert params[4] is None  # chain_id defaults to None


# ---------------------------------------------------------------------------
# list_page filter tests (T-04)
# ---------------------------------------------------------------------------


def test_list_page_filter_name():
    """name filter → SQL contains JSON_EXTRACT and LIKE with %name%."""
    conn_factory, cur = _make_conn_factory([])
    repo = CertificateRepository(conn_factory=conn_factory)

    repo.list_page(limit=10, filters=CertificateFilters(name="Alice"))

    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: list = execute_args[0][1]

    assert "JSON_UNQUOTE(JSON_EXTRACT(ic.body, '$.credentialSubject.name')) LIKE %s" in sql_str
    assert "%Alice%" in params


def test_list_page_filter_date_from():
    """date_from filter → SQL contains created_at >= %s."""
    conn_factory, cur = _make_conn_factory([])
    repo = CertificateRepository(conn_factory=conn_factory)

    from_date = date(2026, 1, 1)
    repo.list_page(limit=10, filters=CertificateFilters(date_from=from_date))

    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: list = execute_args[0][1]

    assert "ic.created_at >= %s" in sql_str
    assert from_date in params


def test_list_page_filter_date_to():
    """date_to filter → SQL contains created_at <= %s."""
    conn_factory, cur = _make_conn_factory([])
    repo = CertificateRepository(conn_factory=conn_factory)

    to_date = date(2026, 12, 31)
    repo.list_page(limit=10, filters=CertificateFilters(date_to=to_date))

    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: list = execute_args[0][1]

    assert "ic.created_at <= %s" in sql_str
    assert to_date in params


def test_list_page_filter_merkle_root():
    """merkle_root filter → SQL contains merkle_root LIKE %s with prefix% value."""
    conn_factory, cur = _make_conn_factory([])
    repo = CertificateRepository(conn_factory=conn_factory)

    repo.list_page(limit=10, filters=CertificateFilters(merkle_root="0xabc"))

    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: list = execute_args[0][1]

    assert "ic.merkle_root LIKE %s" in sql_str
    assert "0xabc%" in params


def test_list_page_filter_all_combined():
    """All filters combined → SQL contains all four conditions."""
    conn_factory, cur = _make_conn_factory([])
    repo = CertificateRepository(conn_factory=conn_factory)

    from_date = date(2026, 1, 1)
    to_date = date(2026, 12, 31)
    repo.list_page(
        limit=10,
        cursor=50,
        filters=CertificateFilters(
            name="Bob",
            date_from=from_date,
            date_to=to_date,
            merkle_root="0xdeadbeef",
        ),
    )

    execute_args = cur.execute.call_args
    sql_str: str = execute_args[0][0]
    params: list = execute_args[0][1]

    assert "ic.id > %s" in sql_str
    assert "JSON_UNQUOTE(JSON_EXTRACT(ic.body, '$.credentialSubject.name')) LIKE %s" in sql_str
    assert "ic.created_at >= %s" in sql_str
    assert "ic.created_at <= %s" in sql_str
    assert "ic.merkle_root LIKE %s" in sql_str
    assert 50 in params
    assert "%Bob%" in params
    assert from_date in params
    assert to_date in params
    assert "0xdeadbeef%" in params


# ---------------------------------------------------------------------------
# get_body_by_id tests (T-04)
# ---------------------------------------------------------------------------


def _make_conn_factory_dict_cursor(row: dict | None) -> tuple[MagicMock, MagicMock]:
    """Return (conn_factory, cursor_mock) for DictCursor-style usage."""
    cur = MagicMock()
    cur.fetchone.return_value = row

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    # cursor() is called with a positional arg (DictCursor), return same mock
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    conn_factory = MagicMock(return_value=conn)
    return conn_factory, cur


def test_get_body_by_id_returns_dict_when_row_exists():
    """get_body_by_id() returns parsed dict when row exists with string body."""
    body_dict = {"credentialSubject": {"name": "Alice"}}
    row = {"body": json.dumps(body_dict)}

    conn_factory, _ = _make_conn_factory_dict_cursor(row)
    repo = CertificateRepository(conn_factory=conn_factory)

    result = repo.get_body_by_id(cert_id=42)

    assert result == body_dict


def test_get_body_by_id_returns_dict_when_body_already_dict():
    """get_body_by_id() returns body as-is when it's already a dict (e.g. MySQL JSON type)."""
    body_dict = {"credentialSubject": {"name": "Bob"}}
    row = {"body": body_dict}

    conn_factory, _ = _make_conn_factory_dict_cursor(row)
    repo = CertificateRepository(conn_factory=conn_factory)

    result = repo.get_body_by_id(cert_id=7)

    assert result == body_dict


def test_get_body_by_id_returns_none_when_not_found():
    """get_body_by_id() returns None when no row is found."""
    conn_factory, _ = _make_conn_factory_dict_cursor(None)
    repo = CertificateRepository(conn_factory=conn_factory)

    result = repo.get_body_by_id(cert_id=999)

    assert result is None
