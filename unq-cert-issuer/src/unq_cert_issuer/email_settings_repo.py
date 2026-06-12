from __future__ import annotations

from typing import Callable

import pymysql

ConnFactory = Callable[[], pymysql.Connection]


def get_email_sender_override(conn_factory: ConnFactory) -> tuple[str | None, str | None]:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT from_address, from_name FROM email_settings WHERE id = 1")
            row = cur.fetchone()
    if row is None:
        return None, None
    return row["from_address"], row["from_name"]
