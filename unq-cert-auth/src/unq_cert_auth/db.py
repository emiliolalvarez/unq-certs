from __future__ import annotations

import pymysql
import pymysql.cursors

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
    _create_users_table()
    _create_email_settings_table()


def get_conn() -> pymysql.Connection:
    return pymysql.connect(**_conn_params)


def _create_users_table() -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS users (
        id            INT AUTO_INCREMENT PRIMARY KEY,
        username      VARCHAR(64) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        is_admin      BOOLEAN NOT NULL DEFAULT FALSE,
        created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)
        conn.commit()


def _create_email_settings_table() -> None:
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
