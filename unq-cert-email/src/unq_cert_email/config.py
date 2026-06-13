from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource
import yaml


def _load_stack_config() -> dict[str, Any]:
    path = Path(os.getenv("UNQ_CONFIG_PATH", "/config/config.yml"))
    if not path.exists():
        fallback = Path("config.yml")
        if not fallback.exists():
            return {}
        path = fallback
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"YAML config must be an object: {path}")
    return data


def _email_yaml_settings() -> dict[str, Any]:
    data = _load_stack_config()
    email = data.get("email", {}) or {}
    mysql = data.get("mysql", {}) or {}
    out = {**email}
    for key in ("host", "port", "db", "user", "password"):
        if key in mysql:
            out[f"mysql_{key}"] = mysql[key]
    return out


class EmailServiceSettings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8011

    # MySQL
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_db: str = ""
    mysql_user: str = ""
    mysql_password: str = ""

    # SMTP config defaults (used when DB override is absent)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_use_tls: bool = True
    from_address: str = ""
    from_name: str = "Universidad Nacional de Quilmes"
    smtp_user: str = ""
    smtp_password: str = ""

    # Shared secret (UNQ_AUTH_SECRET) for Fernet encryption
    auth_secret: str = Field(default="change-me-in-production")

    # RabbitMQ
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    email_queue: str = "email_send"

    model_config = {"env_prefix": "UNQ_EMAIL_", "env_file": ".env", "env_file_encoding": "utf-8"}

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ):
        return init_settings, env_settings, _email_yaml_settings, dotenv_settings, file_secret_settings
