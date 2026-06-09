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


def _auth_yaml_settings() -> dict[str, Any]:
    data = _load_stack_config()
    auth = data.get("auth", {}) or {}
    mysql = data.get("mysql", {}) or {}
    out = {**auth}
    for key in ("host", "port", "db", "user", "password"):
        if key in mysql:
            out[f"mysql_{key}"] = mysql[key]
    return out


class AuthSettings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8010

    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_db: str = ""
    mysql_user: str = ""
    mysql_password: str = ""

    auth_secret: str = Field(default="change-me-in-production")

    model_config = {"env_prefix": "UNQ_MICROSITE_AUTH_", "env_file": ".env", "env_file_encoding": "utf-8"}

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ):
        return init_settings, env_settings, _auth_yaml_settings, dotenv_settings, file_secret_settings
