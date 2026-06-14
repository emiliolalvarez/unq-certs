from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_email import db


def _make_conn(existing_columns: list[str]) -> tuple[MagicMock, MagicMock]:
    cur = MagicMock()
    cur.fetchall.return_value = [{"COLUMN_NAME": name} for name in existing_columns]

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return conn, cur


def test_create_email_settings_table_creates_with_current_schema(monkeypatch) -> None:
    conn, cur = _make_conn(["id", "updated_at"])
    monkeypatch.setattr(db, "get_conn", lambda: conn)

    db._ensure_email_settings_table()

    # Verify CREATE TABLE was called
    create_calls = [c.args[0] for c in cur.execute.call_args_list if "CREATE TABLE" in c.args[0]]
    assert len(create_calls) == 1
    assert "email_settings" in create_calls[0]


def test_create_email_settings_table_migrates_legacy_columns(monkeypatch) -> None:
    conn, cur = _make_conn(["id", "from_address", "from_name", "updated_at"])
    monkeypatch.setattr(db, "get_conn", lambda: conn)

    db._ensure_email_settings_table()

    alter_calls = [c.args[0] for c in cur.execute.call_args_list if "ALTER TABLE" in c.args[0]]
    assert len(alter_calls) == 1
    alter_sql = alter_calls[0]
    assert "ADD COLUMN smtp_user VARCHAR(255) NULL" in alter_sql
    assert "ADD COLUMN smtp_password_encrypted TEXT NULL" in alter_sql
    assert "DROP COLUMN from_address" in alter_sql
    assert "DROP COLUMN from_name" in alter_sql


def test_create_email_settings_table_skips_alter_when_already_migrated(monkeypatch) -> None:
    conn, cur = _make_conn(["id", "smtp_user", "smtp_password_encrypted", "updated_at"])
    monkeypatch.setattr(db, "get_conn", lambda: conn)

    db._ensure_email_settings_table()

    alter_calls = [c.args[0] for c in cur.execute.call_args_list if "ALTER TABLE" in c.args[0]]
    assert alter_calls == []


def test_get_smtp_credentials_override_no_row() -> None:
    conn_factory = MagicMock(return_value=_make_conn([])[0])
    conn_factory.return_value.cursor.return_value.__enter__.return_value.fetchone.return_value = None

    user, encrypted = db.get_smtp_credentials_override(conn_factory)

    assert user is None
    assert encrypted is None


def test_get_smtp_credentials_override_with_row() -> None:
    conn_factory = MagicMock()
    conn = _make_conn([])[0]
    conn.cursor.return_value.__enter__.return_value.fetchone.return_value = {
        "smtp_user": "admin@test.com",
        "smtp_password_encrypted": "encrypted-token",
    }
    conn_factory.return_value = conn

    user, encrypted = db.get_smtp_credentials_override(conn_factory)

    assert user == "admin@test.com"
    assert encrypted == "encrypted-token"


def test_upsert_email_settings_with_password(monkeypatch) -> None:
    conn_factory = MagicMock()
    conn = _make_conn([])[0]
    conn.cursor.return_value.__enter__.return_value.fetchone.side_effect = [
        {"smtp_user": "admin@test.com", "smtp_password_encrypted": "encrypted-token"},
    ]
    conn_factory.return_value = conn

    result = db.upsert_email_settings(
        conn_factory, smtp_user="admin@test.com", smtp_password_encrypted="encrypted-token"
    )

    assert result["smtp_user"] == "admin@test.com"
    assert result["smtp_password_encrypted"] == "encrypted-token"


def test_ensure_email_sending_accounts_table_creates_current_schema(monkeypatch) -> None:
    conn, cur = _make_conn([])
    monkeypatch.setattr(db, "get_conn", lambda: conn)

    db._ensure_email_sending_accounts_table()

    create_calls = [c.args[0] for c in cur.execute.call_args_list if "CREATE TABLE" in c.args[0]]
    assert len(create_calls) == 1
    create_sql = create_calls[0]
    assert "email_sending_accounts" in create_sql
    assert "from_name" in create_sql
    assert "from_address" in create_sql
    assert "smtp_password_encrypted" in create_sql
    assert "is_default" in create_sql


def test_create_sending_account_clears_existing_default_before_insert() -> None:
    conn_factory = MagicMock()
    conn = _make_conn([])[0]
    cur = conn.cursor.return_value.__enter__.return_value
    cur.lastrowid = 42
    cur.fetchone.return_value = {
        "id": 42,
        "from_name": "UNQ",
        "from_address": "certs@unq.edu.ar",
        "smtp_host": "smtp.unq.edu.ar",
        "smtp_port": 587,
        "smtp_use_tls": 1,
        "smtp_user": "certs@unq.edu.ar",
        "smtp_password_encrypted": "encrypted-token",
        "is_default": 1,
    }
    conn_factory.return_value = conn

    account = db.create_sending_account(
        conn_factory,
        from_name="UNQ",
        from_address="certs@unq.edu.ar",
        smtp_host="smtp.unq.edu.ar",
        smtp_port=587,
        smtp_use_tls=True,
        smtp_user="certs@unq.edu.ar",
        smtp_password_encrypted="encrypted-token",
        is_default=True,
    )

    executed_sql = [c.args[0] for c in cur.execute.call_args_list]
    assert any("UPDATE email_sending_accounts SET is_default = FALSE" in sql for sql in executed_sql)
    assert account["id"] == 42
    assert account["smtp_password_encrypted"] == "encrypted-token"
    assert account["is_default"] is True


def test_update_sending_account_preserves_password_when_omitted() -> None:
    conn_factory = MagicMock()
    conn = _make_conn([])[0]
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchone.return_value = {
        "id": 7,
        "from_name": "UNQ Certs",
        "from_address": "certs@unq.edu.ar",
        "smtp_host": "smtp.unq.edu.ar",
        "smtp_port": 465,
        "smtp_use_tls": 1,
        "smtp_user": "certs@unq.edu.ar",
        "smtp_password_encrypted": "old-encrypted-token",
        "is_default": 0,
    }
    conn_factory.return_value = conn

    account = db.update_sending_account(
        conn_factory,
        account_id=7,
        updates={"smtp_port": 465},
        smtp_password_encrypted=None,
    )

    update_sql = cur.execute.call_args_list[0].args[0]
    assert "smtp_password_encrypted" not in update_sql
    assert account["smtp_password_encrypted"] == "old-encrypted-token"


def test_get_default_sending_account_falls_back_to_first_account() -> None:
    conn_factory = MagicMock()
    conn = _make_conn([])[0]
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchone.side_effect = [None, {"id": 3, "is_default": 0, "smtp_password_encrypted": "token"}]
    conn_factory.return_value = conn

    account = db.get_default_sending_account(conn_factory)

    executed_sql = [c.args[0] for c in cur.execute.call_args_list]
    assert "WHERE is_default = TRUE" in executed_sql[0]
    assert "ORDER BY id ASC" in executed_sql[1]
    assert account["id"] == 3
    assert account["is_default"] is False


def test_delete_sending_account_does_not_require_replacement_default() -> None:
    conn_factory = MagicMock()
    conn = _make_conn([])[0]
    cur = conn.cursor.return_value.__enter__.return_value
    cur.rowcount = 1
    conn_factory.return_value = conn

    deleted = db.delete_sending_account(conn_factory, account_id=5)

    executed_sql = [c.args[0] for c in cur.execute.call_args_list]
    assert executed_sql == ["DELETE FROM email_sending_accounts WHERE id = %s"]
    assert deleted is True
