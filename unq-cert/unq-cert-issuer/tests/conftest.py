from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def sample_unsigned_cert() -> dict:
    with open(FIXTURES / "sample_unsigned_cert.json") as f:
        return json.load(f)


@pytest.fixture()
def golden_signed_cert() -> dict:
    with open(FIXTURES / "golden_signed_cert.json") as f:
        return json.load(f)


@pytest.fixture()
def mock_settings():
    settings = MagicMock()
    settings.chain = "ethereum_sepolia"
    settings.chain_id = 11155111
    settings.rpc_url = "http://localhost:8545"
    settings.issuing_address = "0x8f64f436d9c0806a7662df1541a47e5ff3e36923"
    settings.verification_method = "did:web:emiliolalvarez.github.io#key-1"
    settings.private_key_path = "/tmp/pk_test.txt"
    settings.gas_limit = 25000
    settings.gas_price_gwei = 20
    settings.tx_retries = 1
    settings.tx_timeout = 10
    settings.min_balance_wei = 100_000_000_000_000
    settings.signed_certs_dir = "/tmp/test_certs"
    settings.context_cache_dir = "contexts"
    settings.generate_pdf = False
    settings.verifier_base_url = "https://localhost:8002/index.html"
    return settings


@pytest.fixture()
def mock_ethereum():
    eth = MagicMock()
    eth.is_connected.return_value = True
    eth.get_chain_id.return_value = 11155111
    eth.get_balance.return_value = 1_000_000_000_000_000_000  # 1 ETH
    eth.get_nonce.return_value = 42
    eth.get_gas_price.return_value = 20_000_000_000
    eth.send_raw_transaction.return_value = "0xabc123"
    eth.get_transaction_receipt.return_value = {"status": 1, "blockNumber": 12345}
    return eth
