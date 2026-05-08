from __future__ import annotations

import json
import logging

import pymysql
import pymysql.cursors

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
    _create_table()
    logger.info("Database initialised: %s@%s/%s", user, host, db)


def _get_conn() -> pymysql.Connection:
    return pymysql.connect(**_conn_params)


def _create_table() -> None:
    ddl = """
    CREATE TABLE IF NOT EXISTS issued_certificates (
        id          INT AUTO_INCREMENT PRIMARY KEY,
        body        JSON,
        merkle_root VARCHAR(66),
        tx_hash     VARCHAR(66),
        chain_type  VARCHAR(50),
        filename    VARCHAR(255),
        created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)
        conn.commit()


def insert_certificate(
    body: dict,
    merkle_root: str | None,
    tx_hash: str | None,
    chain_type: str,
    filename: str,
) -> None:
    sql = """
    INSERT INTO issued_certificates (body, merkle_root, tx_hash, chain_type, filename)
    VALUES (%s, %s, %s, %s, %s)
    """
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (json.dumps(body), merkle_root, tx_hash, chain_type, filename))
        conn.commit()
