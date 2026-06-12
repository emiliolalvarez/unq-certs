from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable

import pymysql

ConnFactory = Callable[[], pymysql.Connection]


@dataclass
class User:
    id: int
    username: str
    password_hash: str
    is_admin: bool
    created_at: datetime


class UserRepository:
    def __init__(self, conn_factory: ConnFactory) -> None:
        self._conn_factory = conn_factory

    def find_by_username(self, username: str) -> User | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, username, password_hash, is_admin, created_at FROM users WHERE username = %s",
                    (username,),
                )
                row = cur.fetchone()
        return self._from_row(row)

    def find_by_id(self, user_id: int) -> User | None:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, username, password_hash, is_admin, created_at FROM users WHERE id = %s",
                    (user_id,),
                )
                row = cur.fetchone()
        return self._from_row(row)

    def list_all(self) -> list[User]:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, username, password_hash, is_admin, created_at FROM users ORDER BY id ASC")
                rows = cur.fetchall()
        return [self._from_row(row) for row in rows if row is not None]

    def create(self, username: str, password_hash: str, is_admin: bool) -> User:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash, is_admin) VALUES (%s, %s, %s)",
                    (username, password_hash, is_admin),
                )
                user_id = int(cur.lastrowid)
            conn.commit()
        user = self.find_by_id(user_id)
        if user is None:
            raise RuntimeError("Failed to create user")
        return user

    def delete(self, user_id: int) -> bool:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                affected = cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
            conn.commit()
        return affected > 0

    def update_password(self, user_id: int, password_hash: str) -> bool:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                affected = cur.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (password_hash, user_id),
                )
            conn.commit()
        return affected > 0

    @staticmethod
    def _from_row(row: dict | None) -> User | None:
        if row is None:
            return None
        return User(
            id=row["id"],
            username=row["username"],
            password_hash=row["password_hash"],
            is_admin=bool(row["is_admin"]),
            created_at=row["created_at"],
        )


@dataclass
class EmailSettings:
    smtp_user: str | None
    smtp_password_encrypted: str | None


class EmailSettingsRepository:
    def __init__(self, conn_factory: ConnFactory) -> None:
        self._conn_factory = conn_factory

    def get(self) -> EmailSettings:
        with self._conn_factory() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT smtp_user, smtp_password_encrypted FROM email_settings WHERE id = 1")
                row = cur.fetchone()
        if row is None:
            return EmailSettings(smtp_user=None, smtp_password_encrypted=None)
        return EmailSettings(smtp_user=row["smtp_user"], smtp_password_encrypted=row["smtp_password_encrypted"])

    def upsert(self, smtp_user: str, smtp_password_encrypted: str | None) -> EmailSettings:
        with self._conn_factory() as conn:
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
        if smtp_password_encrypted is None:
            existing = self.get()
            return EmailSettings(smtp_user=smtp_user, smtp_password_encrypted=existing.smtp_password_encrypted)
        return EmailSettings(smtp_user=smtp_user, smtp_password_encrypted=smtp_password_encrypted)
