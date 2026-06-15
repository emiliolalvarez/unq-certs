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


def _yaml_settings() -> dict[str, Any]:
    data = _load_stack_config()
    out: dict[str, Any] = {}

    mysql = data.get("mysql", {}) or {}
    for key in ("host", "port", "db", "user", "password"):
        if key in mysql:
            out[f"mysql_{key}"] = mysql[key]

    rabbitmq = data.get("rabbitmq", {}) or {}
    if "email_queue" in rabbitmq:
        out["email_queue"] = rabbitmq["email_queue"]
    if "host" in rabbitmq:
        user = os.environ.get("UNQ_EMAIL_RABBITMQ_USER", os.environ.get("RABBITMQ_USER", "guest"))
        password = os.environ.get("UNQ_EMAIL_RABBITMQ_PASSWORD", os.environ.get("RABBITMQ_PASSWORD", "guest"))
        out["rabbitmq_url"] = f"amqp://{user}:{password}@{rabbitmq['host']}/"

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

    # Shared secret (UNQ_AUTH_SECRET) for Fernet encryption
    auth_secret: str = Field(default="change-me-in-production")

    # RabbitMQ — derived from rabbitmq.host (YAML) + env credentials; override with UNQ_EMAIL_RABBITMQ_URL
    rabbitmq_url: str = ""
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
        return init_settings, env_settings, _yaml_settings, dotenv_settings, file_secret_settings
