from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class VerifierSettings(BaseSettings):
    # Service
    host: str = "0.0.0.0"
    port: int = 8006

    # Blockchain
    chain: str = "ethereum"
    chain_id: int = 11155111  # Sepolia
    rpc_url: str = ""
    rpc_headers: dict[str, str] = Field(default_factory=dict)

    # Explorer API (fallback)
    explorer_service: str = "etherscan"
    explorer_base_url: str = "https://api-sepolia.etherscan.io/api"
    explorer_api_key: str = ""
    explorer_key_param: str = "apikey"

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
