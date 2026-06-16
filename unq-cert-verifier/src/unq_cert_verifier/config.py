from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource
import yaml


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
        headers[name] = os.getenv(str(item["env"]).strip(), "") if has_env else str(item["value"])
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


def _verifier_yaml_settings() -> dict[str, Any]:
    data = _load_stack_config()
    verifier = data.get("verifier", {}) or {}
    blockchain = data.get("blockchain", {}) or {}
    public = data.get("public", {}) or {}
    internal = data.get("internal", {}) or {}
    out = {**verifier}

    # Derive revocation_host_remap from public: (only for localhost, if not explicitly set)
    if "revocation_host_remap" not in verifier and public:
        domain = str(public.get("domain", ""))
        if _is_localhost(domain):
            out["revocation_host_remap"] = f"{_public_domain_with_port(public)}=unq-cert-microsite:8007"

    # Derive did_resolver_url from internal: (if not explicitly set)
    # internal.did_resolver already includes port (e.g. "unq-did-resolver:8080")
    if "did_resolver_url" not in verifier and internal:
        resolver = str(internal.get("did_resolver", "unq-did-resolver:8080"))
        out["did_resolver_url"] = f"https://{resolver}/1.0/identifiers"

    # Derive microsite_base_url from internal: (if not explicitly set)
    # internal.microsite already includes port (e.g. "unq-cert-microsite:8007")
    if "microsite_base_url" not in verifier and internal:
        microsite = str(internal.get("microsite", "unq-cert-microsite:8007"))
        out["microsite_base_url"] = f"https://{microsite}"

    for key in ("chain", "chain_id", "rpc_url"):
        if key in blockchain:
            out[key] = blockchain[key]
    if "rpc_headers" in blockchain:
        out["rpc_headers"] = _resolve_rpc_headers(blockchain["rpc_headers"])
    return out


class VerifierSettings(BaseSettings):
    # Service
    host: str = "0.0.0.0"
    port: int = 8006

    # Blockchain
    chain: str = "ethereum"
    chain_id: int = 11155111  # Sepolia
    rpc_url: str = ""
    rpc_headers: dict[str, str] = Field(default_factory=dict)

    # DID resolver
    did_resolver_url: str = "https://did-resolver:8080/1.0/identifiers"

    # Microsite (to fetch cert JSON by UID)
    microsite_base_url: str = "https://localhost:8007"

    # Paths
    context_cache_dir: Path = Path("contexts")
    templates_dir: Path = Path("templates")

    # Revocation
    revocation_timeout_seconds: float = 10.0
    revocation_host_remap: str = ""

    model_config = {"env_prefix": "UNQ_VERIFIER_"}

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ):
        return init_settings, env_settings, _verifier_yaml_settings, dotenv_settings, file_secret_settings
