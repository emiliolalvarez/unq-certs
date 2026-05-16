from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings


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
