from __future__ import annotations

from unittest.mock import MagicMock, patch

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


def test_connector_passes_configured_rpc_headers() -> None:
    settings = MagicMock()
    settings.rpc_url = "http://bfa-node:8545"
    settings.rpc_headers = {"X-Access-Token": "secret-token"}

    with patch("unq_cert_issuer.main.EthereumConnector") as connector_cls:
        build_ethereum_connector(settings)

    connector_cls.assert_called_once_with(
        "http://bfa-node:8545",
        headers={"X-Access-Token": "secret-token"},
    )


def test_connector_omits_empty_rpc_headers() -> None:
    settings = MagicMock()
    settings.rpc_url = "http://bfa-node:8545"
    settings.rpc_headers = {}

    with patch("unq_cert_issuer.main.EthereumConnector") as connector_cls:
        build_ethereum_connector(settings)

    connector_cls.assert_called_once_with("http://bfa-node:8545", headers=None)
