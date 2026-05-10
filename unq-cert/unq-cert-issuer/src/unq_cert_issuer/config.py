from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import model_validator
from pydantic_settings import BaseSettings


class IssuerSettings(BaseSettings):
    # Service
    host: str = "0.0.0.0"
    port: int = 8005

    # Ethereum
    chain: str = "ethereum_sepolia"
    chain_id: int = 11155111
    rpc_url: str = ""
    issuing_address: str = ""
    verification_method: str = ""

    # Key management
    private_key_path: Path = Path("/workspace/unq-cert-issuer/pk_issuer.txt")

    # Gas
    gas_limit: int = 25000
    gas_price_gwei: int = 0  # 0 = auto from network

    # Transaction
    tx_retries: int = 3
    tx_timeout: int = 120
    min_balance_wei: int = 100_000_000_000_000  # 0.0001 ETH

    # Directories
    unsigned_certs_dir: Path = Path("/workspace/unsigned_certificates")
    signed_certs_dir: Path = Path("/workspace/blockchain_certificates")
    context_cache_dir: Path = Path("contexts")

    # PDF
    generate_pdf: bool = True
    verifier_base_url: str = "https://localhost:8002/index.html"

    # RabbitMQ consumer
    rabbitmq_url: str = ""
    rabbitmq_queue: str = "unsigned_certificates"
    batch_size: int = 10
    batch_timeout: float = 30.0

    # MySQL
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_db: str = ""
    mysql_user: str = ""
    mysql_password: str = ""

    # Blockchain explorer
    explorer_tx_url_template: str = "https://sepolia.etherscan.io/tx/{tx_hash}"

    model_config = {"env_prefix": "UNQ_ISSUER_", "env_file": ".env", "env_file_encoding": "utf-8"}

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
