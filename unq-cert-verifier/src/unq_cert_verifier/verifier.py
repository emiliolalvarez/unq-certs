from __future__ import annotations

import logging
import traceback
from dataclasses import dataclass
from typing import Awaitable, Callable

from .context import VerificationContext
from .models import StepResult, StepStatus

logger = logging.getLogger("unq_cert_verifier.verifier")

StepFn = Callable[[VerificationContext], Awaitable[StepResult]]


@dataclass
class StepDefinition:
    name: str
    fn: StepFn
    depends_on: list[str]


class VerificationRunner:
    """Runs verification steps respecting dependencies. Does NOT stop at first error."""

    def __init__(self, step_defs: list[StepDefinition]) -> None:
        self.step_defs = step_defs

    async def run(self, ctx: VerificationContext) -> VerificationContext:
        passed_steps: set[str] = set()

        for step_def in self.step_defs:
            unmet = [d for d in step_def.depends_on if d not in passed_steps]
            ran = not unmet
            if unmet:
                result = StepResult(
                    name=step_def.name,
                    status=StepStatus.SKIP,
                    message=f"Skipped: depends on {', '.join(unmet)}",
                )
                logger.info("Skipping '%s': unmet deps %s", step_def.name, unmet)
            else:
                try:
                    result = await step_def.fn(ctx)
                except Exception as exc:
                    logger.error("Step '%s' raised: %s", step_def.name, exc)
                    result = StepResult(
                        name=step_def.name,
                        status=StepStatus.FAIL,
                        message=str(exc),
                    )

            ctx.steps.append(result)
            # A step that actually ran satisfies its dependents when it passed or
            # when it concluded it did not apply. The SKIP produced above for unmet
            # dependencies is different: that step never ran, so anything downstream
            # lacks the data it would have produced and must stay blocked.
            if ran and result.status in (StepStatus.PASS, StepStatus.SKIP):
                passed_steps.add(step_def.name)

        return ctx


def build_verification_pipeline() -> VerificationRunner:
    from .steps.s01_parse_certificate import parse_certificate
    from .steps.s02_decode_proof import decode_proof
    from .steps.s03_compute_local_hash import compute_local_hash
    from .steps.s04_compare_hashes import compare_hashes
    from .steps.s05_verify_merkle_proof import verify_merkle_proof
    from .steps.s06_fetch_transaction import fetch_transaction
    from .steps.s07_verify_on_chain_anchor import verify_on_chain_anchor
    from .steps.s08_resolve_did import resolve_did
    from .steps.s09_extract_public_key import extract_public_key
    from .steps.s10_derive_ethereum_address import derive_ethereum_address
    from .steps.s11_compare_issuer_address import compare_issuer_address
    from .steps.s12_check_revocation import check_revocation
    from .steps.s13_check_expiration import check_expiration
    from .steps.s14_verify_validity_start import verify_validity_start
    from .steps.s15_ensure_vm_validity import ensure_verification_method_validity

    return VerificationRunner([
        # Parse
        StepDefinition("Parse certificate", parse_certificate, []),
        # Identity + early status gate
        StepDefinition("Resolve DID", resolve_did, ["Parse certificate"]),
        StepDefinition("Check revocation", check_revocation, ["Resolve DID"]),
        # Proof Verification
        StepDefinition("Decode proof", decode_proof, ["Parse certificate"]),
        StepDefinition("Compute local hash", compute_local_hash, ["Parse certificate"]),
        StepDefinition("Compare hashes", compare_hashes, ["Decode proof", "Compute local hash", "Check revocation"]),
        StepDefinition("Verify Merkle proof", verify_merkle_proof, ["Decode proof", "Check revocation"]),
        StepDefinition("Fetch transaction", fetch_transaction, ["Decode proof", "Check revocation"]),
        StepDefinition("Verify on-chain anchor", verify_on_chain_anchor, ["Fetch transaction", "Decode proof", "Check revocation"]),
        # Identity Verification
        StepDefinition("Extract public key", extract_public_key, ["Resolve DID", "Check revocation"]),
        StepDefinition("Derive Ethereum address", derive_ethereum_address, ["Extract public key", "Check revocation"]),
        StepDefinition("Compare issuer address", compare_issuer_address, ["Derive Ethereum address", "Fetch transaction", "Check revocation"]),
        StepDefinition("Ensure verification method validity", ensure_verification_method_validity, ["Resolve DID", "Check revocation"]),
        # Status Check
        StepDefinition("Verify validity start date", verify_validity_start, ["Check revocation"]),
        StepDefinition("Check expiration", check_expiration, ["Check revocation"]),
    ])
