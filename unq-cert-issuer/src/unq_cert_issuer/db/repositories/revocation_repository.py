from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Callable

import pymysql

ConnFactory = Callable[[], pymysql.Connection]


@dataclass
class AllocatedStatusSlot:
    entry_id: int
    list_number: int
    status_index: int


@dataclass
class CertificateRevocationState:
    certificate_id: int
    list_number: int
    status_index: int
    status_id: int
    revoked_reason: str | None


@dataclass
class StatusListSummary:
    list_number: int
    capacity: int
    next_index: int
    version: int
    revoked_indices: list[int]


class RevocationRepository:
    def __init__(self, conn_factory: ConnFactory) -> None:
        self._conn_factory = conn_factory

    def reserve_slot(self, capacity: int) -> AllocatedStatusSlot:
        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            try:
                with self._conn_factory() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            SELECT id, list_number, capacity, next_index
                            FROM status_lists
                            WHERE purpose = 'revocation' AND is_active = 1
                            ORDER BY list_number DESC
                            LIMIT 1
                            FOR UPDATE
                            """
                        )
                        active = cur.fetchone()

                        if active is None:
                            cur.execute(
                                """
                                INSERT INTO status_lists (purpose, list_number, capacity, next_index, is_active, version)
                                VALUES ('revocation', 1, %s, 0, 1, 1)
                                """,
                                (capacity,),
                            )
                            status_list_id = int(cur.lastrowid)
                            list_number = 1
                            next_index = 0
                        else:
                            status_list_id = int(active["id"])
                            list_number = int(active["list_number"])
                            list_capacity = int(active["capacity"])
                            next_index = int(active["next_index"])
                            if next_index >= list_capacity:
                                cur.execute(
                                    "UPDATE status_lists SET is_active = 0 WHERE id = %s",
                                    (status_list_id,),
                                )
                                list_number += 1
                                cur.execute(
                                    """
                                    INSERT INTO status_lists (purpose, list_number, capacity, next_index, is_active, version)
                                    VALUES ('revocation', %s, %s, 0, 1, 1)
                                    """,
                                    (list_number, capacity),
                                )
                                status_list_id = int(cur.lastrowid)
                                next_index = 0

                        cur.execute(
                            "UPDATE status_lists SET next_index = %s WHERE id = %s",
                            (next_index + 1, status_list_id),
                        )
                        cur.execute(
                            """
                            INSERT INTO certificate_status_entries
                            (certificate_id, status_list_id, status_index, status_id)
                            VALUES (NULL, %s, %s, 0)
                            """,
                            (status_list_id, next_index),
                        )
                        entry_id = int(cur.lastrowid)
                    conn.commit()
                return AllocatedStatusSlot(entry_id=entry_id, list_number=list_number, status_index=next_index)
            except (pymysql.err.IntegrityError, pymysql.err.OperationalError) as exc:
                code = int(exc.args[0]) if exc.args else -1
                retriable = code in {1062, 1205, 1213}
                if not retriable or attempt == max_attempts:
                    raise
                time.sleep(0.05 * attempt)

    def bind_certificate(self, entry_id: int, certificate_id: int) -> None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE certificate_status_entries SET certificate_id = %s WHERE id = %s",
                    (certificate_id, entry_id),
                )
            conn.commit()

    def release_slot(self, entry_id: int) -> None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM certificate_status_entries WHERE id = %s AND certificate_id IS NULL",
                    (entry_id,),
                )
            conn.commit()

    def revoke(self, certificate_id: int, reason: str | None = None) -> bool:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT status_id, status_list_id
                    FROM certificate_status_entries
                    WHERE certificate_id = %s
                    FOR UPDATE
                    """,
                    (certificate_id,),
                )
                row = cur.fetchone()
                if row is None:
                    conn.commit()
                    return False

                if int(row["status_id"]) == 1:
                    conn.commit()
                    return True

                cur.execute(
                    """
                    UPDATE certificate_status_entries
                    SET status_id = 1, revoked_at = NOW(), revoked_reason = %s
                    WHERE certificate_id = %s
                    """,
                    (reason, certificate_id),
                )
                cur.execute(
                    "UPDATE status_lists SET version = version + 1 WHERE id = %s",
                    (int(row["status_list_id"]),),
                )
            conn.commit()
        return True

    def get_state(self, certificate_id: int) -> CertificateRevocationState | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        cse.certificate_id,
                        cse.status_index,
                        cse.status_id,
                        cse.revoked_reason,
                        sl.list_number
                    FROM certificate_status_entries cse
                    INNER JOIN status_lists sl ON sl.id = cse.status_list_id
                    WHERE cse.certificate_id = %s
                    """,
                    (certificate_id,),
                )
                row = cur.fetchone()
        if row is None:
            return None
        return CertificateRevocationState(
            certificate_id=int(row["certificate_id"]),
            list_number=int(row["list_number"]),
            status_index=int(row["status_index"]),
            status_id=int(row["status_id"]),
            revoked_reason=row.get("revoked_reason"),
        )

    def get_state_by_list_index(self, list_number: int, status_index: int) -> CertificateRevocationState | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        cse.certificate_id,
                        cse.status_index,
                        cse.status_id,
                        cse.revoked_reason,
                        sl.list_number
                    FROM certificate_status_entries cse
                    INNER JOIN status_lists sl ON sl.id = cse.status_list_id
                    WHERE sl.purpose = 'revocation' AND sl.list_number = %s AND cse.status_index = %s
                    """,
                    (list_number, status_index),
                )
                row = cur.fetchone()
        if row is None:
            return None
        return CertificateRevocationState(
            certificate_id=int(row["certificate_id"]),
            list_number=int(row["list_number"]),
            status_index=int(row["status_index"]),
            status_id=int(row["status_id"]),
            revoked_reason=row.get("revoked_reason"),
        )

    def get_list_summary(self, list_number: int) -> StatusListSummary | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, list_number, capacity, next_index, version
                    FROM status_lists
                    WHERE purpose = 'revocation' AND list_number = %s
                    """,
                    (list_number,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                status_list_id = int(row["id"])
                cur.execute(
                    """
                    SELECT status_index
                    FROM certificate_status_entries
                    WHERE status_list_id = %s AND status_id = 1
                    ORDER BY status_index ASC
                    """,
                    (status_list_id,),
                )
                revoked_rows = cur.fetchall()
        return StatusListSummary(
            list_number=int(row["list_number"]),
            capacity=int(row["capacity"]),
            next_index=int(row["next_index"]),
            version=int(row["version"]),
            revoked_indices=[int(r["status_index"]) for r in revoked_rows],
        )
