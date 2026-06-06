from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from unq_cert_issuer.ethereum import EthereumConnector
from unq_cert_issuer.main import build_ethereum_connector


def test_ethereum_connector_uses_plain_http_provider_without_headers() -> None:
    with (
        patch("unq_cert_issuer.ethereum.HTTPProvider") as provider_cls,
        patch("unq_cert_issuer.ethereum.Web3"),
    ):
        EthereumConnector("https://example.test/rpc")

    provider_cls.assert_called_once_with("https://example.test/rpc")


def test_ethereum_connector_passes_custom_headers_to_http_provider() -> None:
    headers = {"X-Access-Token": "secret"}

    with (
        patch("unq_cert_issuer.ethereum.HTTPProvider") as provider_cls,
        patch("unq_cert_issuer.ethereum.Web3"),
    ):
        EthereumConnector("http://bfa-node:8545", headers=headers)

    provider_cls.assert_called_once_with(
        "http://bfa-node:8545",
        request_kwargs={"headers": {"Content-Type": "application/json", **headers}},
    )


def test_bfa_connector_adds_access_token_header() -> None:
    settings = MagicMock()
    settings.chain = "bfa"
    settings.rpc_url = "http://bfa-node:8545"
    settings.bfa_access_token = "secret-token"

    with patch("unq_cert_issuer.main.EthereumConnector") as connector_cls:
        build_ethereum_connector(settings)

    connector_cls.assert_called_once_with(
        "http://bfa-node:8545",
        headers={"X-Access-Token": "secret-token"},
    )


def test_bfa_connector_requires_access_token() -> None:
    settings = MagicMock()
    settings.chain = "bfa"
    settings.rpc_url = "http://bfa-node:8545"
    settings.bfa_access_token = ""

    with pytest.raises(RuntimeError, match="BFA_ACCESS_TOKEN"):
        build_ethereum_connector(settings)
