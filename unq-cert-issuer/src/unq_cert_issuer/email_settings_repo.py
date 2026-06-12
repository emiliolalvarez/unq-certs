from __future__ import annotations

from typing import Callable

import pymysql

ConnFactory = Callable[[], pymysql.Connection]


def get_smtp_credentials_override(conn_factory: ConnFactory) -> tuple[str | None, str | None]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT smtp_user, smtp_password_encrypted FROM email_settings WHERE id = 1")
            row = cur.fetchone()
    if row is None:
        return None, None
    return row["smtp_user"], row["smtp_password_encrypted"]
