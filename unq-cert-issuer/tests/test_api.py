from __future__ import annotations

from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from unq_cert_issuer.main import app


def test_health_connected():
    mock_eth = MagicMock()
    mock_eth.is_connected.return_value = True
    mock_eth.get_chain_id.return_value = 11155111

    with TestClient(app) as client:
        app.state.ethereum = mock_eth
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["chain_connected"] is True
        assert data["chain_id"] == 11155111
