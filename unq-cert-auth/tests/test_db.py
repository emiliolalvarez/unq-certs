from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_auth import db


def _make_conn(existing_columns: list[str]) -> tuple[MagicMock, MagicMock]:
    cur = MagicMock()
    cur.fetchall.return_value = [{"COLUMN_NAME": name} for name in existing_columns]

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return conn, cur


def test_create_email_settings_table_migrates_legacy_columns(monkeypatch) -> None:
    conn, cur = _make_conn(["id", "from_address", "from_name", "updated_at"])
    monkeypatch.setattr(db, "get_conn", lambda: conn)

    db._create_email_settings_table()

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

    db._create_email_settings_table()

    alter_calls = [c.args[0] for c in cur.execute.call_args_list if "ALTER TABLE" in c.args[0]]
    assert alter_calls == []
