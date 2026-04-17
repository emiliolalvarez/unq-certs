from __future__ import annotations

from ..context import VerificationContext
from ..models import StepResult, StepStatus
from ..proof_decoder import decode_proof_value, ProofDecodeError

STEP_NAME = "Decode proof"


async def decode_proof(ctx: VerificationContext) -> StepResult:
    try:
        decoded = decode_proof_value(ctx.proof_object["proofValue"])
    except ProofDecodeError as exc:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=str(exc))

    ctx.merkle_root = decoded.merkle_root
    ctx.target_hash = decoded.target_hash
    ctx.proof_path = decoded.path
    ctx.tx_hash = decoded.tx_hash
    ctx.anchor_chain_id = decoded.chain_id

    return StepResult(name=STEP_NAME, status=StepStatus.PASS)
