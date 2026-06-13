from __future__ import annotations

from typing import Callable

import pymysql
import pymysql.cursors

ConnFactory = Callable[[], pymysql.Connection]

_conn_params: dict = {}


def init_db(host: str, port: int, db: str, user: str, password: str) -> None:
    global _conn_params
    _conn_params = {
        "host": host,
        "port": port,
        "db": db,
        "user": user,
        "password": password,
        "charset": "utf8mb4",
        "cursorclass": pymysql.cursors.DictCursor,
    }
    _ensure_email_settings_table()


def get_conn() -> pymysql.Connection:
    return pymysql.connect(**_conn_params)


def _ensure_email_settings_table() -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS email_settings (
        id                      TINYINT PRIMARY KEY DEFAULT 1,
        smtp_user               VARCHAR(255) NULL,
        smtp_password_encrypted TEXT NULL,
        updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)
            cur.execute(
                "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'email_settings'"
            )
            existing_columns = {row["COLUMN_NAME"] for row in cur.fetchall()}

            clauses = []
            if "smtp_user" not in existing_columns:
                clauses.append("ADD COLUMN smtp_user VARCHAR(255) NULL")
            if "smtp_password_encrypted" not in existing_columns:
                clauses.append("ADD COLUMN smtp_password_encrypted TEXT NULL")
            if "from_address" in existing_columns:
                clauses.append("DROP COLUMN from_address")
            if "from_name" in existing_columns:
                clauses.append("DROP COLUMN from_name")

            if clauses:
                cur.execute("ALTER TABLE email_settings " + ", ".join(clauses))
        conn.commit()


def get_smtp_credentials_override(conn_factory: ConnFactory) -> tuple[str | None, str | None]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT smtp_user, smtp_password_encrypted FROM email_settings WHERE id = 1")
            row = cur.fetchone()
    if row is None:
        return None, None
    return row["smtp_user"], row["smtp_password_encrypted"]


def upsert_email_settings(
    conn_factory: ConnFactory,
    smtp_user: str,
    smtp_password_encrypted: str | None,
) -> dict[str, object]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            if smtp_password_encrypted is None:
                cur.execute(
                    """
                    INSERT INTO email_settings (id, smtp_user, smtp_password_encrypted)
                    VALUES (1, %s, NULL)
                    ON DUPLICATE KEY UPDATE
                        smtp_user = VALUES(smtp_user)
                    """,
                    (smtp_user,),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO email_settings (id, smtp_user, smtp_password_encrypted)
                    VALUES (1, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        smtp_user = VALUES(smtp_user),
                        smtp_password_encrypted = VALUES(smtp_password_encrypted)
                    """,
                    (smtp_user, smtp_password_encrypted),
                )
        conn.commit()

    existing = get_smtp_credentials_override(conn_factory)
    return {
        "smtp_user": existing[0],
        "smtp_password_encrypted": existing[1],
    }
