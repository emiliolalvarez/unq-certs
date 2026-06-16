from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource
import yaml


CONTAINER_PRIVATE_KEY_PATH = Path("/workspace/unq-cert-issuer/pk_issuer.txt")


def _config_path() -> Path:
    return Path(os.getenv("UNQ_CONFIG_PATH", "/config/config.yml"))


def _load_stack_config() -> dict[str, Any]:
    path = _config_path()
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


def _resolve_rpc_headers(raw: Any) -> dict[str, str]:
    if raw in (None, ""):
        return {}
    if isinstance(raw, dict):
        raise ValueError("rpc_headers must be a list of {name, env|value} entries")
    if not isinstance(raw, list):
        raise ValueError("rpc_headers must be a list of {name, env|value} entries")
    headers: dict[str, str] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("rpc_headers entries must be objects")
        name = str(item.get("name", "")).strip()
        has_env = "env" in item and str(item.get("env", "")).strip() != ""
        has_value = "value" in item and item.get("value") is not None
        if not name:
            raise ValueError("rpc_headers entries require name")
        if has_env == has_value:
            raise ValueError("rpc_headers entries must define exactly one of env or value")
        if has_env:
            env_name = str(item["env"]).strip()
            headers[name] = os.getenv(env_name, "")
        else:
            headers[name] = str(item["value"])
    return headers


def _is_localhost(domain: str) -> bool:
    return domain.startswith("localhost") or domain.startswith("127.0.0.1")


def _public_domain_with_port(public: dict[str, Any]) -> str:
    domain = str(public.get("domain", ""))
    raw = public.get("port")
    if raw is None or str(raw).strip() == "":
        return domain
    port = int(raw)
    return domain if port == 443 else f"{domain}:{port}"


def _issuer_yaml_settings() -> dict[str, Any]:
    data = _load_stack_config()
    issuer = data.get("issuer", {}) or {}
    if isinstance(issuer, dict):
        issuer = {key: value for key, value in issuer.items() if key != "private_key_path"}
    blockchain = data.get("blockchain", {}) or {}
    rabbitmq = data.get("rabbitmq", {}) or {}
    mysql = data.get("mysql", {}) or {}
    out = {**issuer}

    # Derive public URLs from public: section (if not explicitly set in issuer:)
    public = data.get("public", {}) or {}
    if "verifier_base_url" not in issuer and public:
        scheme = str(public.get("scheme", "https"))
        out["verifier_base_url"] = f"{scheme}://{_public_domain_with_port(public)}/verify"
    if "revocation_base_url" not in issuer and public:
        scheme = str(public.get("scheme", "https"))
        out["revocation_base_url"] = f"{scheme}://{_public_domain_with_port(public)}/status/revocation"

    for key in ("chain", "chain_id", "rpc_url", "issuing_address", "verification_method"):
        if key in blockchain:
            out[key] = blockchain[key]
    if "rpc_headers" in blockchain:
        out["rpc_headers"] = _resolve_rpc_headers(blockchain["rpc_headers"])
    if "url" in rabbitmq:
        out["rabbitmq_url"] = rabbitmq["url"]
    if "certificates_queue" in rabbitmq:
        out["rabbitmq_queue"] = rabbitmq["certificates_queue"]
    for key in ("host", "port", "db", "user", "password"):
        if key in mysql:
            out[f"mysql_{key}"] = mysql[key]
    return out


class IssuerSettings(BaseSettings):
    # Service
    host: str = "0.0.0.0"
    port: int = 8005

    # Ethereum
    chain: str = "ethereum"
    chain_id: int = 11155111
    rpc_url: str = ""
    rpc_headers: dict[str, str] = Field(default_factory=dict)
    issuing_address: str = ""
    verification_method: str = ""

    @property
    def private_key_path(self) -> Path:
        return CONTAINER_PRIVATE_KEY_PATH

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
    verifier_base_url: str = "https://localhost:8006/"

    # RabbitMQ consumer
    rabbitmq_url: str = ""
    rabbitmq_queue: str = "unsigned_certificates"

    @property
    def rabbitmq_failed_queue(self) -> str:
        return f"{self.rabbitmq_queue}_failed"

    batch_size: int = 10
    batch_timeout: float = 30.0

    # MySQL
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_db: str = ""
    mysql_user: str = ""
    mysql_password: str = ""

    # Revocation
    revocation_list_capacity: int = 100000
    revocation_base_url: str = "https://localhost:8005/status/revocation"

    model_config = {"env_prefix": "UNQ_ISSUER_", "env_file": ".env", "env_file_encoding": "utf-8"}

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ):
        return init_settings, env_settings, _issuer_yaml_settings, dotenv_settings, file_secret_settings
