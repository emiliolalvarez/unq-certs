from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_auth.repository import EmailSettingsRepository


def _make_conn_factory(fetchone_result: dict | None) -> MagicMock:
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_result

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return MagicMock(return_value=conn)


def test_get_returns_none_values_when_no_row() -> None:
    repo = EmailSettingsRepository(conn_factory=_make_conn_factory(None))

    result = repo.get()

    assert result.smtp_user is None
    assert result.smtp_password_encrypted is None


def test_get_returns_row_values() -> None:
    repo = EmailSettingsRepository(
        conn_factory=_make_conn_factory({"smtp_user": "matias@unq.edu.ar", "smtp_password_encrypted": "enc-token"})
    )

    result = repo.get()

    assert result.smtp_user == "matias@unq.edu.ar"
    assert result.smtp_password_encrypted == "enc-token"


def test_upsert_with_password_returns_provided_values() -> None:
    repo = EmailSettingsRepository(conn_factory=_make_conn_factory(None))

    result = repo.upsert(smtp_user="matias@unq.edu.ar", smtp_password_encrypted="enc-token")

    assert result.smtp_user == "matias@unq.edu.ar"
    assert result.smtp_password_encrypted == "enc-token"


def test_upsert_without_password_keeps_existing_encrypted_password() -> None:
    repo = EmailSettingsRepository(
        conn_factory=_make_conn_factory({"smtp_user": "old@unq.edu.ar", "smtp_password_encrypted": "existing-token"})
    )

    result = repo.upsert(smtp_user="new@unq.edu.ar", smtp_password_encrypted=None)

    assert result.smtp_user == "new@unq.edu.ar"
    assert result.smtp_password_encrypted == "existing-token"
