from __future__ import annotations

from typing import Any, Callable

import pymysql
import pymysql.cursors

ConnFactory = Callable[[], pymysql.Connection]
SendingAccountRow = dict[str, Any]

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
    _ensure_email_sending_accounts_table()


def get_conn() -> pymysql.Connection:
    return pymysql.connect(**_conn_params)


def _ensure_email_sending_accounts_table() -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS email_sending_accounts (
        id                      BIGINT PRIMARY KEY AUTO_INCREMENT,
        from_name               VARCHAR(255) NOT NULL,
        from_address            VARCHAR(255) NOT NULL,
        smtp_host               VARCHAR(255) NOT NULL,
        smtp_port               INT NOT NULL,
        smtp_use_tls            BOOLEAN NOT NULL DEFAULT TRUE,
        smtp_user               VARCHAR(255) NOT NULL,
        smtp_password_encrypted TEXT NOT NULL,
        is_default              BOOLEAN NOT NULL DEFAULT FALSE,
        created_at              DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)
        conn.commit()


def _normalize_account(row: SendingAccountRow | None) -> SendingAccountRow | None:
    if row is None:
        return None
    normalized = dict(row)
    if "smtp_use_tls" in normalized:
        normalized["smtp_use_tls"] = bool(normalized["smtp_use_tls"])
    if "is_default" in normalized:
        normalized["is_default"] = bool(normalized["is_default"])
    return normalized


def _select_account_by_id(cur: pymysql.cursors.DictCursor, account_id: int) -> SendingAccountRow | None:
    cur.execute(
        """
        SELECT id, from_name, from_address, smtp_host, smtp_port, smtp_use_tls,
               smtp_user, smtp_password_encrypted, is_default
        FROM email_sending_accounts
        WHERE id = %s
        """,
        (account_id,),
    )
    return _normalize_account(cur.fetchone())


class SendingAccountRepository:
    def __init__(self, conn_factory: ConnFactory) -> None:
        self._conn_factory = conn_factory

    def list(self) -> list[SendingAccountRow]:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, from_name, from_address, smtp_host, smtp_port, smtp_use_tls,
                           smtp_user, smtp_password_encrypted, is_default
                    FROM email_sending_accounts
                    ORDER BY id ASC
                    """
                )
                rows = cur.fetchall()
        return [account for row in rows if (account := _normalize_account(row)) is not None]

    def get(self, account_id: int) -> SendingAccountRow | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                return _select_account_by_id(cur, account_id)

    def get_default(self) -> SendingAccountRow | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, from_name, from_address, smtp_host, smtp_port, smtp_use_tls,
                           smtp_user, smtp_password_encrypted, is_default
                    FROM email_sending_accounts
                    WHERE is_default = TRUE
                    ORDER BY id ASC
                    LIMIT 1
                    """
                )
                row = cur.fetchone()
                if row is None:
                    cur.execute(
                        """
                        SELECT id, from_name, from_address, smtp_host, smtp_port, smtp_use_tls,
                               smtp_user, smtp_password_encrypted, is_default
                        FROM email_sending_accounts
                        ORDER BY id ASC
                        LIMIT 1
                        """
                    )
                    row = cur.fetchone()
        return _normalize_account(row)

    def create(
        self,
        *,
        from_name: str,
        from_address: str,
        smtp_host: str,
        smtp_port: int,
        smtp_use_tls: bool,
        smtp_user: str,
        smtp_password_encrypted: str,
        is_default: bool,
    ) -> SendingAccountRow:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                if is_default:
                    cur.execute("UPDATE email_sending_accounts SET is_default = FALSE")
                cur.execute(
                    """
                    INSERT INTO email_sending_accounts (
                        from_name, from_address, smtp_host, smtp_port, smtp_use_tls,
                        smtp_user, smtp_password_encrypted, is_default
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        from_name,
                        from_address,
                        smtp_host,
                        smtp_port,
                        smtp_use_tls,
                        smtp_user,
                        smtp_password_encrypted,
                        is_default,
                    ),
                )
                account_id = cur.lastrowid
                account = _select_account_by_id(cur, account_id)
            conn.commit()
        if account is None:
            raise RuntimeError("created sending account could not be loaded")
        return account

    def update(
        self,
        *,
        account_id: int,
        updates: dict[str, object],
        smtp_password_encrypted: str | None = None,
    ) -> SendingAccountRow | None:
        allowed_fields = {
            "from_name",
            "from_address",
            "smtp_host",
            "smtp_port",
            "smtp_use_tls",
            "smtp_user",
            "is_default",
        }
        set_values = {key: value for key, value in updates.items() if key in allowed_fields}
        if smtp_password_encrypted is not None:
            set_values["smtp_password_encrypted"] = smtp_password_encrypted

        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                if set_values.get("is_default") is True:
                    cur.execute("UPDATE email_sending_accounts SET is_default = FALSE")
                if set_values:
                    assignments = ", ".join(f"{key} = %s" for key in set_values)
                    cur.execute(
                        f"UPDATE email_sending_accounts SET {assignments} WHERE id = %s",
                        (*set_values.values(), account_id),
                    )
                account = _select_account_by_id(cur, account_id)
            conn.commit()
        return account

    def set_default(self, account_id: int) -> SendingAccountRow | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                account = _select_account_by_id(cur, account_id)
                if account is None:
                    return None
                cur.execute("UPDATE email_sending_accounts SET is_default = FALSE")
                cur.execute("UPDATE email_sending_accounts SET is_default = TRUE WHERE id = %s", (account_id,))
                account = _select_account_by_id(cur, account_id)
            conn.commit()
        return account

    def delete(self, account_id: int) -> bool:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM email_sending_accounts WHERE id = %s", (account_id,))
                deleted = cur.rowcount > 0
            conn.commit()
        return deleted


