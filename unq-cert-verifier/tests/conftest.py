from __future__ import annotations

import copy
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from unq_cert_verifier.config import VerifierSettings
from unq_cert_verifier.context import VerificationContext

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def signed_cert() -> dict:
    with open(FIXTURES / "signed_cert.json") as f:
        return json.load(f)


@pytest.fixture()
def cert_without_proof(signed_cert: dict) -> dict:
    c = copy.deepcopy(signed_cert)
    del c["proof"]
    return c


@pytest.fixture()
def proof_object(signed_cert: dict) -> dict:
    return signed_cert["proof"]


@pytest.fixture()
def mock_settings() -> VerifierSettings:
    return VerifierSettings(
        rpc_url="http://fake-rpc",
        explorer_base_url="https://api-sepolia.etherscan.io/api",
        explorer_api_key="TESTKEY",
        explorer_key_param="apikey",
        did_resolver_url="https://fake-resolver/1.0/identifiers",
        context_cache_dir=Path("contexts"),
    )


@pytest.fixture()
def mock_http_client() -> AsyncMock:
    return AsyncMock()


@pytest.fixture()
def base_ctx(signed_cert, mock_settings, mock_http_client) -> VerificationContext:
    """A context with the signed cert loaded, ready for step 1."""
    return VerificationContext(
        certificate=signed_cert,
        settings=mock_settings,
        http_client=mock_http_client,
    )
