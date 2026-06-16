import pytest

from unq_cert_issuer.config import CONTAINER_PRIVATE_KEY_PATH, IssuerSettings, _issuer_yaml_settings, _public_domain_with_port, _resolve_rpc_headers


def test_public_domain_with_port_handles_none_and_empty() -> None:
    assert _public_domain_with_port({"domain": "example.com", "port": None}) == "example.com"
    assert _public_domain_with_port({"domain": "example.com", "port": ""}) == "example.com"


def test_public_domain_with_port_443_omitted() -> None:
    assert _public_domain_with_port({"domain": "example.com", "port": 443}) == "example.com"


def test_public_domain_with_port_non_443_included() -> None:
    assert _public_domain_with_port({"domain": "localhost", "port": 8005}) == "localhost:8005"


def test_issuer_yaml_settings_backward_compat_no_public(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text("blockchain:\n  rpc_url: https://example.com\n", encoding="utf-8")
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _issuer_yaml_settings()
    assert "verifier_base_url" not in result
    assert "revocation_base_url" not in result


def test_issuer_yaml_settings_derives_from_public(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "public:\n  scheme: https\n  domain: microcredenciales.unq.edu.ar\n  port: 443\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _issuer_yaml_settings()
    assert result["verifier_base_url"] == "https://microcredenciales.unq.edu.ar/verify"
    assert result["revocation_base_url"] == "https://microcredenciales.unq.edu.ar/status/revocation"


def test_issuer_yaml_settings_explicit_wins_over_derivation(monkeypatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "public:\n  scheme: https\n  domain: example.com\nissuer:\n  verifier_base_url: https://custom.example/verify\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    result = _issuer_yaml_settings()
    # Explicit verifier_base_url wins over derivation
    assert result["verifier_base_url"] == "https://custom.example/verify"
    # revocation_base_url not explicitly set, falls back to derivation from public:
    assert result["revocation_base_url"] == "https://example.com/status/revocation"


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


def test_private_key_path_is_fixed_container_path(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "issuer:\n  private_key_path: /user/configured/path.txt\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))
    monkeypatch.setenv("UNQ_ISSUER_PRIVATE_KEY_PATH", "/env/configured/path.txt")

    settings = IssuerSettings()

    assert settings.private_key_path == CONTAINER_PRIVATE_KEY_PATH


def test_rabbitmq_failed_queue_is_derived_from_main_queue(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "rabbitmq:\n  certificates_queue: custom_unsigned\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    settings = IssuerSettings()

    assert settings.rabbitmq_queue == "custom_unsigned"
    assert settings.rabbitmq_failed_queue == "custom_unsigned_failed"


def test_rabbitmq_failed_queue_has_default(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    settings = IssuerSettings()

    assert settings.rabbitmq_failed_queue == "unsigned_certificates_failed"

