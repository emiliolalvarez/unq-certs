from __future__ import annotations

import os
from pathlib import Path
from typing import Any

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


def _tools_yaml_settings() -> dict[str, Any]:
    data = _load_stack_config()
    tools = data.get("tools", {}) or {}
    rabbitmq = data.get("rabbitmq", {}) or {}
    out = {**tools}
    if "url" in rabbitmq:
        out["rabbitmq_url"] = rabbitmq["url"]
    if "certificates_queue" in rabbitmq:
        out["rabbitmq_queue"] = rabbitmq["certificates_queue"]
    return out


class Settings(BaseSettings):
    # Service
    host: str = "0.0.0.0"
    port: int = 8004

    # Issuer (required)
    issuer_id: str = ""

    # Paths
    templates_dir: Path = Path("templates")
    output_dir: Path = Path("/workspace/unsigned_certificates")
    schema_path: Path = Path("schemas/blockcerts-v3.json")

    # Certificate defaults
    nonce: str = "sec:nonce"

    # Validation toggle
    validate_certificates: bool = True

    # RabbitMQ
    rabbitmq_url: str = ""
    rabbitmq_queue: str = "unsigned_certificates"

    model_config = {"env_prefix": "UNQ_", "env_file": ".env", "env_file_encoding": "utf-8"}

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ):
        return init_settings, env_settings, _tools_yaml_settings, dotenv_settings, file_secret_settings
