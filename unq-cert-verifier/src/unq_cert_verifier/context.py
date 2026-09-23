from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx

from .config import VerifierSettings
from .models import StepResult


@dataclass
class VerificationContext:
    """Shared mutable state flowing through verification steps."""

    # Input
    certificate: dict[str, Any] = field(default_factory=dict)

    # Config + HTTP
    settings: VerifierSettings | None = None
    http_client: httpx.AsyncClient | None = None

    # Step 1: Parse
    proof_object: dict[str, Any] | None = None
    cert_without_proof: dict[str, Any] | None = None

    # Step 2: Decode proof
    merkle_root: str | None = None
    target_hash: str | None = None
    proof_path: list[dict[str, str]] | None = None
    tx_hash: str | None = None
    anchor_chain_id: int | None = None

    # Step 3: Compute hash
    computed_hash: str | None = None

    # Step 6: Fetch transaction
    tx_input: str | None = None
    tx_from: str | None = None

    # Step 8: Resolve DID
    did_document: dict[str, Any] | None = None
    issuer_profile: dict[str, Any] | None = None

    # Step 9: Extract public key
    public_key_jwk: dict[str, Any] | None = None
    public_key_koblitz: str | None = None

    # Step 10: Derive address
    derived_address: str | None = None

    # Results
    steps: list[StepResult] = field(default_factory=list)

    @property
    def all_passed(self) -> bool:
        # Only an outright failure invalidates the certificate. A SKIP is either
        # a step that did not apply, or a step blocked by an earlier FAIL — and in
        # that second case the FAIL itself already makes the verdict false.
        return all(s.status.value != "fail" for s in self.steps)
