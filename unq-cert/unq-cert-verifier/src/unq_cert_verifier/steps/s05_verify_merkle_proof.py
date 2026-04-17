from __future__ import annotations

from ..context import VerificationContext
from ..merkle import MerkleTree
from ..models import StepResult, StepStatus

STEP_NAME = "Verify Merkle proof"


async def verify_merkle_proof(ctx: VerificationContext) -> StepResult:
    tree = MerkleTree()
    valid = tree.validate_proof(ctx.proof_path, ctx.target_hash, ctx.merkle_root)
    if valid:
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)
    return StepResult(
        name=STEP_NAME, status=StepStatus.FAIL,
        message="Merkle proof reconstruction did not match merkleRoot",
    )
