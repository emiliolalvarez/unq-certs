from __future__ import annotations

from pathlib import Path

import pytest


def test_config_reads_from_yaml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AuthSettings reads mysql and auth sections from config.yml."""
    config = tmp_path / "config.yml"
    config.write_text(
        "auth:\n"
        "  host: '127.0.0.1'\n"
        "  port: 9999\n"
        "mysql:\n"
        "  host: 'mysql-test'\n"
        "  port: 3307\n"
        "  db: 'testdb'\n"
        "  user: 'testuser'\n"
        "  password: 'testpass'\n"
    )
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config))
    monkeypatch.delenv("UNQ_MICROSITE_AUTH_AUTH_SECRET", raising=False)

    from unq_cert_auth.config import AuthSettings

    s = AuthSettings()
    assert s.host == "127.0.0.1"
    assert s.port == 9999
    assert s.mysql_host == "mysql-test"
    assert s.mysql_port == 3307
    assert s.mysql_db == "testdb"
    assert s.mysql_user == "testuser"
    assert s.mysql_password == "testpass"


def test_config_defaults_when_no_yaml(monkeypatch: pytest.MonkeyPatch) -> None:
    """AuthSettings uses class defaults when config.yml is missing."""
    monkeypatch.setenv("UNQ_CONFIG_PATH", "/nonexistent/config.yml")
    monkeypatch.delenv("UNQ_MICROSITE_AUTH_AUTH_SECRET", raising=False)

    from unq_cert_auth.config import AuthSettings

    s = AuthSettings()
    assert s.host == "0.0.0.0"
    assert s.port == 8010
    assert s.mysql_host == "localhost"
    assert s.mysql_port == 3306
    assert s.mysql_db == ""


def test_config_env_override_yaml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Env vars take precedence over YAML values."""
    config = tmp_path / "config.yml"
    config.write_text("auth:\n  host: '0.0.0.0'\n  port: 8010\nmysql:\n  host: 'from-yaml'\n  port: 3306\n  db: ''\n  user: ''\n  password: ''\n")
    monkeypatch.setenv("UNQ_CONFIG_PATH", str(config))
    monkeypatch.setenv("UNQ_MICROSITE_AUTH_MYSQL_HOST", "from-env")
    monkeypatch.delenv("UNQ_MICROSITE_AUTH_AUTH_SECRET", raising=False)

    from unq_cert_auth.config import AuthSettings

    s = AuthSettings()
    assert s.mysql_host == "from-env"


def test_config_auth_secret_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """auth_secret reads from UNQ_MICROSITE_AUTH_AUTH_SECRET env var."""
    monkeypatch.setenv("UNQ_MICROSITE_AUTH_AUTH_SECRET", "custom-secret")

    from unq_cert_auth.config import AuthSettings

    s = AuthSettings()
    assert s.auth_secret == "custom-secret"
