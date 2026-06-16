import pytest

from unq_cert_verifier.config import _resolve_rpc_headers, _verifier_yaml_settings


def test_verifier_yaml_settings_backward_compat_uses_explicit_values(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "verifier:\n  did_resolver_url: https://legacy-resolver/1.0/identifiers\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _verifier_yaml_settings()
    assert result["did_resolver_url"] == "https://legacy-resolver/1.0/identifiers"


def test_verifier_yaml_settings_derives_revocation_host_remap_for_localhost(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "public:\n  scheme: https\n  domain: localhost\n  port: 8007\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _verifier_yaml_settings()
    assert result["revocation_host_remap"] == "localhost:8007=unq-cert-microsite:8007"


def test_verifier_yaml_settings_production_domain_has_no_remap(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "public:\n  scheme: https\n  domain: microcredenciales.unq.edu.ar\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _verifier_yaml_settings()
    assert "revocation_host_remap" not in result


def test_verifier_yaml_settings_derives_internal_urls(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "internal:\n  did_resolver: custom-resolver:8080\n  microsite: custom-microsite:8007\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _verifier_yaml_settings()
    assert result["did_resolver_url"] == "https://custom-resolver:8080/1.0/identifiers"
    assert result["microsite_base_url"] == "https://custom-microsite:8007"


def test_verifier_yaml_settings_explicit_wins_over_internal_derivation(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "verifier:\n  did_resolver_url: https://explicit-resolver/1.0/identifiers\ninternal:\n  did_resolver: ignored:8080\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _verifier_yaml_settings()
    assert result["did_resolver_url"] == "https://explicit-resolver/1.0/identifiers"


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
