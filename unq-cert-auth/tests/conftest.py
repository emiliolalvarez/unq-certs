from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from passlib.context import CryptContext


class FakeCursor:
    """Pymysql cursor mock. Configure per test by setting class attributes.

    fetchone_results acts as a queue: each call pops the next value.
    Falls back to fetchone_result when the queue is empty.
    """

    fetchone_result: dict | None = None
    fetchone_results: list[dict | None] = []
    fetchall_result: list[dict] = []
    lastrowid_value: int = 1
    rows_affected: int = 1
    executed_sql: str | None = None
    executed_params: tuple | None = None

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, *args: object) -> None:
        pass

    def execute(self, sql: str, params: tuple | None = None) -> int:
        self.__class__.executed_sql = sql
        self.__class__.executed_params = params
        return self.__class__.rows_affected

    def fetchone(self) -> dict | None:
        if self.__class__.fetchone_results:
            return self.__class__.fetchone_results.pop(0)
        return self.__class__.fetchone_result

    def fetchall(self) -> list[dict]:
        return self.__class__.fetchall_result

    @property
    def lastrowid(self) -> int:
        return self.__class__.lastrowid_value


class FakeConn:
    def cursor(self) -> FakeCursor:
        return FakeCursor()

    def __enter__(self) -> "FakeConn":
        return self

    def __exit__(self, *args: object) -> None:
        pass

    def commit(self) -> None:
        pass

    def close(self) -> None:
        pass


def _fake_get_conn() -> FakeConn:
    return FakeConn()


# Shared password hasher matching main.py
_test_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return _test_pwd.hash(password)


def make_user_row(
    *,
    id: int = 1,
    username: str = "admin",
    password: str = "secret",
    is_admin: bool = True,
) -> dict:
    return {
        "id": id,
        "username": username,
        "password_hash": hash_password(password),
        "is_admin": is_admin,
        "created_at": datetime(2026, 1, 1, 12, 0, 0),
    }


def set_logged_in_user(
    *,
    id: int = 1,
    username: str = "admin",
    password: str = "secret",
    is_admin: bool = True,
) -> None:
    """Configure FakeCursor to return a single user for find_by_username/id."""
    row = make_user_row(id=id, username=username, password=password, is_admin=is_admin)
    FakeCursor.fetchone_result = row
    FakeCursor.fetchone_results = []
    FakeCursor.fetchall_result = [row]


def set_no_user() -> None:
    """Configure FakeCursor to simulate user not found."""
    FakeCursor.fetchone_result = None
    FakeCursor.fetchone_results = []
    FakeCursor.fetchall_result = []


def set_users(users: list[dict]) -> None:
    """Configure FakeCursor with a list of users (for list_all)."""
    FakeCursor.fetchall_result = users
    FakeCursor.fetchone_result = users[0] if users else None
    FakeCursor.fetchone_results = []


@pytest.fixture(autouse=True)
def _reset_fake_cursor() -> None:
    """Reset fake cursor state before each test."""
    FakeCursor.fetchone_result = None
    FakeCursor.fetchone_results = []
    FakeCursor.fetchall_result = []
    FakeCursor.lastrowid_value = 1
    FakeCursor.rows_affected = 1
    FakeCursor.executed_sql = None
    FakeCursor.executed_params = None


@pytest.fixture()
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    # Patch DB layer BEFORE importing main (which does `from .db import get_conn, init_db`)
    import unq_cert_auth.db as _db_mod

    monkeypatch.setattr(_db_mod, "init_db", lambda *a, **kw: None)
    monkeypatch.setattr(_db_mod, "get_conn", _fake_get_conn)

    # Set auth secret for token signing
    monkeypatch.setenv("UNQ_MICROSITE_AUTH_AUTH_SECRET", "test-secret")

    # Import app AFTER patches — lifespan will use patched init_db + env var
    from unq_cert_auth.main import app as _app

    return _app


@pytest.fixture()
def client(app: FastAPI) -> TestClient:
    with TestClient(app) as c:
        yield c
