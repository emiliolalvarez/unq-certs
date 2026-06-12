from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_issuer.email_settings_repo import get_email_sender_override


def _make_conn_factory(fetchone_result: dict | None) -> MagicMock:
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_result

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return MagicMock(return_value=conn)


def test_get_email_sender_override_returns_none_when_no_row() -> None:
    conn_factory = _make_conn_factory(None)

    result = get_email_sender_override(conn_factory)

    assert result == (None, None)


def test_get_email_sender_override_returns_row_values() -> None:
    conn_factory = _make_conn_factory({"from_address": "custom@unq.edu.ar", "from_name": "Custom Name"})

    result = get_email_sender_override(conn_factory)

    assert result == ("custom@unq.edu.ar", "Custom Name")
