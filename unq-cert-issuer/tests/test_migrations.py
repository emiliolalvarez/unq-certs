from __future__ import annotations

from unittest.mock import MagicMock

from unq_cert_issuer.db.migrations import run_migrations


def _mock_conn_with_applied(applied_versions: list[str]) -> tuple[MagicMock, MagicMock, MagicMock]:
    cur = MagicMock()
    cur.fetchall.return_value = [{"version": v} for v in applied_versions]

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    conn_factory = MagicMock(return_value=conn)
    return conn_factory, conn, cur


def test_run_migrations_applies_all_when_empty_db() -> None:
    conn_factory, conn, cur = _mock_conn_with_applied([])

    run_migrations(conn_factory)

    assert cur.execute.call_count > 2
    conn.commit.assert_called_once()
    assert any(
        "INSERT INTO schema_migrations" in call_args[0][0]
        for call_args in cur.execute.call_args_list
    )


def test_run_migrations_skips_previously_applied_versions() -> None:
    conn_factory, conn, cur = _mock_conn_with_applied([
        "0001_issued_certificates",
        "0002_revocation_status",
        "0003_revocation_certificate_id_nullable",
        "0004_email_settings",
        "0005_email_settings_smtp_credentials",
    ])

    run_migrations(conn_factory)

    conn.commit.assert_called_once()
    migration_inserts = [
        call_args
        for call_args in cur.execute.call_args_list
        if "INSERT INTO schema_migrations" in call_args[0][0]
    ]
    assert len(migration_inserts) == 1
    assert migration_inserts[0][0][0] == "INSERT INTO schema_migrations (version) VALUES (%s)"
    assert migration_inserts[0][0][1] == ("0004_add_chain_id",)
