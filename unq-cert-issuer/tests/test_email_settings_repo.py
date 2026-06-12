from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_issuer.email_settings_repo import get_smtp_credentials_override


def _make_conn_factory(fetchone_result: dict | None) -> MagicMock:
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_result

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return MagicMock(return_value=conn)


def test_get_smtp_credentials_override_returns_none_when_no_row() -> None:
    conn_factory = _make_conn_factory(None)

    result = get_smtp_credentials_override(conn_factory)

    assert result == (None, None)


def test_get_smtp_credentials_override_returns_row_values() -> None:
    conn_factory = _make_conn_factory(
        {"smtp_user": "custom@unq.edu.ar", "smtp_password_encrypted": "encrypted-token"}
    )

    result = get_smtp_credentials_override(conn_factory)

    assert result == ("custom@unq.edu.ar", "encrypted-token")
