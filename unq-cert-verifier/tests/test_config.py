import pytest

from unq_cert_verifier.config import _resolve_rpc_headers


def test_resolve_rpc_headers_rejects_dict_shape() -> None:
    with pytest.raises(ValueError, match="rpc_headers must be a list"):
        _resolve_rpc_headers({"X-Access-Token": "raw-token"})


def test_resolve_rpc_headers_supports_env_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BLOCKCHAIN_RPC_ACCESS_TOKEN", "secret-token")

    headers = _resolve_rpc_headers([
        {"name": "X-Access-Token", "env": "BLOCKCHAIN_RPC_ACCESS_TOKEN"},
    ])

    assert headers == {"X-Access-Token": "secret-token"}


def test_resolve_rpc_headers_supports_value_entries() -> None:
    headers = _resolve_rpc_headers([
        {"name": "X-Access-Token", "value": "fixed-token"},
    ])

    assert headers == {"X-Access-Token": "fixed-token"}


@pytest.mark.parametrize(
    "entry",
    [
        {"name": "X-Access-Token"},
        {"name": "X-Access-Token", "env": "BLOCKCHAIN_RPC_ACCESS_TOKEN", "value": "fixed-token"},
    ],
)
def test_resolve_rpc_headers_rejects_missing_or_ambiguous_secret_source(entry: dict[str, str]) -> None:
    with pytest.raises(ValueError, match="exactly one of env or value"):
        _resolve_rpc_headers([entry])
