from __future__ import annotations

import json
import logging

import pymysql
import pymysql.cursors

from .migrations import run_migrations

logger = logging.getLogger("unq_cert_issuer.db")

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
    run_migrations(_get_conn)
    logger.info("Database initialised: %s@%s/%s", user, host, db)


def _get_conn() -> pymysql.Connection:
    return pymysql.connect(**_conn_params)


def _insert_raw(
    body: dict,
    merkle_root: str | None,
    tx_hash: str | None,
    chain_type: str,
    filename: str,
    chain_id: int | None = None,
) -> None:
    sql = """
    INSERT INTO issued_certificates (body, merkle_root, tx_hash, chain_type, chain_id, filename)
    VALUES (%s, %s, %s, %s, %s, %s)
    """
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (json.dumps(body), merkle_root, tx_hash, chain_type, chain_id, filename))
        conn.commit()
