from __future__ import annotations

from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


def test_health_connected():
    import os
    os.environ["UNQ_ISSUER_RPC_URL"] = "http://fake"
    os.environ["UNQ_ISSUER_ISSUING_ADDRESS"] = "0x0000000000000000000000000000000000000000"
    os.environ["UNQ_ISSUER_VERIFICATION_METHOD"] = "did:web:test#key-1"

    from unq_cert_issuer.main import app

    with patch.object(app.state, "ethereum", create=True) as mock_eth:
        mock_eth.is_connected.return_value = True
        mock_eth.get_chain_id.return_value = 11155111

        with TestClient(app) as client:
            resp = client.get("/health")
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "ok"
            assert data["chain_connected"] is True
