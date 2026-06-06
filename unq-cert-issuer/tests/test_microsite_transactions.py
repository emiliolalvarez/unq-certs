from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from unq_cert_issuer.main import app


TX_HASH = "0x" + "a" * 64


def _client_with_eth(eth: MagicMock, chain: str = "ethereum") -> TestClient:
    app.state.settings = SimpleNamespace(chain=chain)
    app.state.ethereum = eth
    return TestClient(app)


def test_microsite_transaction_detail_confirmed_success():
    eth = MagicMock()
    eth.get_transaction.return_value = {
        "hash": TX_HASH,
        "blockNumber": 100,
        "blockHash": "0x" + "b" * 64,
        "from": "0x1111111111111111111111111111111111111111",
        "to": "0x2222222222222222222222222222222222222222",
        "value": 0,
        "nonce": 7,
        "transactionIndex": 1,
        "input": "0xabcdef",
        "gas": 25000,
        "gasPrice": 10,
    }
    eth.get_transaction_receipt.return_value = {
        "status": 1,
        "blockNumber": 100,
        "blockHash": "0x" + "b" * 64,
        "transactionIndex": 1,
        "gasUsed": 21000,
        "effectiveGasPrice": 12,
    }
    eth.get_block.return_value = {"timestamp": 1_700_000_000}
    eth.get_latest_block_number.return_value = 109
    eth.get_chain_id.return_value = 11155111

    resp = _client_with_eth(eth, chain="ethereum").get(f"/v1/microsite/transactions/{TX_HASH}")

    assert resp.status_code == 200
    data = resp.json()
    assert data["hash"] == TX_HASH
    assert data["status"] == "success"
    assert data["block_number"] == 100
    assert data["confirmations"] == 10
    assert data["timestamp"] == 1_700_000_000
    assert data["gas_limit"] == "25000"
    assert data["gas_used"] == "21000"
    assert data["gas_price"] == "10"
    assert data["effective_gas_price"] == "12"
    assert data["fee_wei"] == "252000"
    assert data["chain"] == "ethereum"
    assert data["chain_id"] == 11155111


def test_microsite_transaction_detail_pending():
    eth = MagicMock()
    eth.get_transaction.return_value = {
        "hash": TX_HASH,
        "blockNumber": None,
        "blockHash": None,
        "from": "0x1111111111111111111111111111111111111111",
        "to": None,
        "value": 5,
        "nonce": 8,
        "transactionIndex": None,
        "input": "0x",
        "gas": 25000,
        "gasPrice": 10,
    }
    eth.get_transaction_receipt.return_value = None
    eth.get_latest_block_number.return_value = 109
    eth.get_chain_id.return_value = 43333

    resp = _client_with_eth(eth, chain="bfa").get(f"/v1/microsite/transactions/{TX_HASH}")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "pending"
    assert data["block_number"] is None
    assert data["confirmations"] == 0
    assert data["timestamp"] is None
    assert data["fee_wei"] is None
    assert data["chain"] == "bfa"
    assert data["chain_id"] == 43333
    eth.get_block.assert_not_called()


def test_microsite_transaction_detail_uses_gas_price_for_legacy_fee():
    eth = MagicMock()
    eth.get_transaction.return_value = {
        "hash": TX_HASH,
        "blockNumber": 100,
        "blockHash": "0x" + "b" * 64,
        "from": "0x1111111111111111111111111111111111111111",
        "to": "0x2222222222222222222222222222222222222222",
        "value": 0,
        "nonce": 7,
        "transactionIndex": 1,
        "input": "0xabcdef",
        "gas": 25000,
        "gasPrice": 10,
    }
    eth.get_transaction_receipt.return_value = {
        "status": 1,
        "blockNumber": 100,
        "blockHash": "0x" + "b" * 64,
        "transactionIndex": 1,
        "gasUsed": 21000,
    }
    eth.get_block.return_value = {"timestamp": 1_700_000_000}
    eth.get_latest_block_number.return_value = 100
    eth.get_chain_id.return_value = 99118822

    resp = _client_with_eth(eth, chain="bfa").get(f"/v1/microsite/transactions/{TX_HASH}")

    assert resp.status_code == 200
    assert resp.json()["fee_wei"] == "210000"


def test_microsite_transaction_detail_missing_and_invalid_hash():
    eth = MagicMock()
    eth.get_transaction.return_value = None
    client = _client_with_eth(eth)

    assert client.get("/v1/microsite/transactions/not-a-hash").status_code == 400
    assert client.get(f"/v1/microsite/transactions/{TX_HASH}").status_code == 404


def test_microsite_transaction_detail_accepts_hash_without_0x():
    eth = MagicMock()
    eth.get_transaction.return_value = None
    client = _client_with_eth(eth)

    resp = client.get(f"/v1/microsite/transactions/{TX_HASH[2:]}")

    assert resp.status_code == 404
    eth.get_transaction.assert_called_once_with(TX_HASH)
