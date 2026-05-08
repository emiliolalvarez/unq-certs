from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Service
    host: str = "0.0.0.0"
    port: int = 8004

    # Issuer (required)
    issuer_id: str = ""

    # Paths
    templates_dir: Path = Path("templates")
    ui_dir: Path = Path("ui")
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

    @model_validator(mode="before")
    @classmethod
    def _load_yaml(cls, values: dict[str, Any]) -> dict[str, Any]:
        yaml_path = Path("config.yaml")
        if yaml_path.is_file():
            with open(yaml_path) as f:
                yaml_values = yaml.safe_load(f) or {}
            for k, v in yaml_values.items():
                if k not in values or values[k] is None:
                    values[k] = v
        return values
