from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date as date_type
from datetime import datetime
from typing import Any, Callable

import pymysql
import pymysql.cursors

ConnFactory = Callable[[], pymysql.Connection]


@dataclass
class CertificateFilters:
    name: str | None = None
    date_from: date_type | None = None
    date_to: date_type | None = None
    merkle_root: str | None = None


@dataclass
class CertificateSummary:
    id: int
    created_at: datetime
    merkle_root: str | None
    tx_hash: str | None
    chain_type: str
    filename: str
    recipient_name: str  # "" if not present in JSON
    chain_id: int | None = None
    status_code: str = "active"


@dataclass
class CertificatePage:
    items: list[CertificateSummary]
    next_cursor: int | None  # None = last page


class CertificateRepository:
    def __init__(self, conn_factory: ConnFactory) -> None:
        self._conn_factory = conn_factory

    def list_page(self, limit: int, cursor: int | None = None, filters: CertificateFilters | None = None) -> CertificatePage:
        conditions: list[str] = []
        params: list[Any] = []

        if cursor is not None:
            conditions.append("ic.id > %s")
            params.append(cursor)

        if filters:
            if filters.name:
                conditions.append("JSON_UNQUOTE(JSON_EXTRACT(ic.body, '$.credentialSubject.name')) LIKE %s")
                params.append(f"%{filters.name}%")
            if filters.date_from:
                conditions.append("ic.created_at >= %s")
                params.append(filters.date_from)
            if filters.date_to:
                conditions.append("ic.created_at <= %s")
                params.append(filters.date_to)
            if filters.merkle_root:
                conditions.append("ic.merkle_root LIKE %s")
                params.append(f"{filters.merkle_root}%")

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        sql = f"""
        SELECT
            ic.id AS id,
            ic.created_at,
            ic.merkle_root,
            ic.tx_hash,
            ic.chain_type,
            ic.chain_id,
            ic.filename,
            COALESCE(JSON_UNQUOTE(JSON_EXTRACT(ic.body, '$.credentialSubject.name')), '') AS recipient_name,
            COALESCE(csc.code, 'active') AS status_code
        FROM issued_certificates
        AS ic
        LEFT JOIN certificate_status_entries cse ON cse.certificate_id = ic.id
        LEFT JOIN credential_status_catalog csc ON csc.id = cse.status_id
        {where}
        ORDER BY ic.id ASC
        LIMIT %s
        """
        params.append(limit + 1)

        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = cur.fetchall()

        summaries = [self._row_to_summary(r) for r in rows]

        if len(summaries) == limit + 1:
            next_cursor = summaries[limit - 1].id
            return CertificatePage(items=summaries[:limit], next_cursor=next_cursor)

        return CertificatePage(items=summaries, next_cursor=None)

    def get_by_id(self, cert_id: int) -> CertificateSummary | None:
        sql = """
        SELECT
            ic.id,
            ic.created_at,
            ic.merkle_root,
            ic.tx_hash,
            ic.chain_type,
            ic.chain_id,
            ic.filename,
            COALESCE(JSON_UNQUOTE(JSON_EXTRACT(ic.body, '$.credentialSubject.name')), '') AS recipient_name,
            COALESCE(csc.code, 'active') AS status_code
        FROM issued_certificates AS ic
        LEFT JOIN certificate_status_entries cse ON cse.certificate_id = ic.id
        LEFT JOIN credential_status_catalog csc ON csc.id = cse.status_id
        WHERE ic.id = %s
        """
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (cert_id,))
                row = cur.fetchone()

        if row is None:
            return None
        return self._row_to_summary(row)

    def get_body_by_uid(self, uid: str) -> dict | None:
        with self._conn_factory() as conn:
            with conn.cursor(pymysql.cursors.DictCursor) as cur:
                cur.execute(
                    "SELECT body FROM issued_certificates WHERE filename = %s",
                    (f"{uid}.json",),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                body = row["body"]
                if isinstance(body, str):
                    return json.loads(body)
                return body

    def get_body_by_id(self, cert_id: int) -> dict | None:
        with self._conn_factory() as conn:
            with conn.cursor(pymysql.cursors.DictCursor) as cur:
                cur.execute("SELECT body FROM issued_certificates WHERE id = %s", (cert_id,))
                row = cur.fetchone()
                if row is None:
                    return None
                body = row["body"]
                if isinstance(body, str):
                    return json.loads(body)
                return body

    def insert(
        self,
        body: dict,
        merkle_root: str | None,
        tx_hash: str | None,
        chain_type: str,
        filename: str,
        chain_id: int | None = None,
    ) -> int:
        sql = """
        INSERT INTO issued_certificates (body, merkle_root, tx_hash, chain_type, chain_id, filename)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    sql,
                    (json.dumps(body), merkle_root, tx_hash, chain_type, chain_id, filename),
                )
                cert_id = int(cur.lastrowid)
            conn.commit()
        return cert_id

    def update_body_by_id(self, cert_id: int, body: dict) -> None:
        sql = "UPDATE issued_certificates SET body = %s WHERE id = %s"
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (json.dumps(body), cert_id))
            conn.commit()

    @staticmethod
    def _row_to_summary(row: dict) -> CertificateSummary:
        return CertificateSummary(
            id=row["id"],
            created_at=row["created_at"],
            merkle_root=row.get("merkle_root"),
            tx_hash=row.get("tx_hash"),
            chain_type=row["chain_type"],
            chain_id=row.get("chain_id"),
            filename=row["filename"],
            recipient_name=row.get("recipient_name") or "",
            status_code=row.get("status_code") or "active",
        )
