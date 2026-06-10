import pytest

from unq_cert_issuer.config import CONTAINER_PRIVATE_KEY_PATH, IssuerSettings, _resolve_rpc_headers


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
        "rabbitmq:\n  queue: custom_unsigned\n  failed_queue: ignored_custom_failed\n",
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


def test_email_yaml_settings_mapped_to_smtp_fields(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        "email:\n"
        "  smtp_host: smtp.example.com\n"
        "  smtp_port: 2525\n"
        "  smtp_use_tls: false\n"
        "  from_address: no-reply@example.com\n"
        "  from_name: Example University\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    settings = IssuerSettings()

    assert settings.smtp_host == "smtp.example.com"
    assert settings.smtp_port == 2525
    assert settings.smtp_use_tls is False
    assert settings.smtp_from_address == "no-reply@example.com"
    assert settings.smtp_from_name == "Example University"


def test_smtp_defaults_when_no_email_section(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))

    settings = IssuerSettings()

    assert settings.smtp_host == ""
    assert settings.smtp_port == 587
    assert settings.smtp_use_tls is True
    assert settings.smtp_from_name == "Universidad Nacional de Quilmes"
    assert settings.smtp_user == ""
    assert settings.smtp_password == ""


def test_smtp_credentials_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    config_path = tmp_path / "config.yml"
    config_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config_path))
    monkeypatch.setenv("UNQ_ISSUER_SMTP_USER", "smtp-user")
    monkeypatch.setenv("UNQ_ISSUER_SMTP_PASSWORD", "smtp-pass")

    settings = IssuerSettings()

    assert settings.smtp_user == "smtp-user"
    assert settings.smtp_password == "smtp-pass"
