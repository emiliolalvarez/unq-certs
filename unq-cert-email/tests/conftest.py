from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from unq_cert_email.config import EmailServiceSettings


def make_mock_conn(fetchone_result: dict | None = None, fetchall_results: list[dict] | None = None) -> MagicMock:
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_result
    cur.fetchall.return_value = fetchall_results or []

    conn = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__ = MagicMock(return_value=False)
    conn.cursor.return_value.__enter__ = MagicMock(return_value=cur)
    conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

    return conn


def make_conn_factory(fetchone_result: dict | None = None, fetchall_results: list[dict] | None = None) -> MagicMock:
    conn = make_mock_conn(fetchone_result, fetchall_results)
    return MagicMock(return_value=conn)


@pytest.fixture
def mock_publisher() -> MagicMock:
    pub = MagicMock()
    pub.publish = AsyncMock()
    return pub


@pytest.fixture
def app(mock_publisher: MagicMock) -> FastAPI:
    from unq_cert_email.main import app as _app
    from unq_cert_email.routes import router

    settings = EmailServiceSettings()
    _app.state.settings = settings
    _app.state.conn_factory = make_conn_factory(None)
    _app.state.publisher = mock_publisher
    return _app


@pytest.fixture
async def client(app: FastAPI) -> AsyncClient:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
