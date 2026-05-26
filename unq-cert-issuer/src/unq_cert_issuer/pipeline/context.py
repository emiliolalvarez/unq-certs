from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PipelineError:
    action: str
    message: str
    detail: str = ""


@dataclass
class CertificateData:
    """Tracks one certificate through the entire pipeline."""

    uid: str
    unsigned_certificate: dict[str, Any]
    canonical_form: bytes | None = None
    certificate_hash: str | None = None
    proof_object: dict[str, Any] | None = None
    signed_certificate: dict[str, Any] | None = None
    revocation_entry_id: int | None = None
    revocation_list_number: int | None = None
    revocation_status_index: int | None = None


@dataclass
class PipelineContext:
    """Shared state that flows through the pipeline actions."""

    # Input
    certificates: list[CertificateData] = field(default_factory=list)
    config: Any = None  # IssuerSettings

    # Merkle tree
    merkle_root_hex: str | None = None
    merkle_tree: Any = None  # MerkleTools instance

    # Ethereum
    unsigned_tx: dict[str, Any] | None = None
    signed_tx_raw: bytes | None = None
    tx_hash: str | None = None
    receipt: dict[str, Any] | None = None

    # Ethereum connector (injected)
    ethereum: Any = None

    # State
    errors: list[PipelineError] = field(default_factory=list)
    completed_actions: list[str] = field(default_factory=list)
