from __future__ import annotations

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Verify on-chain anchor"


async def verify_on_chain_anchor(ctx: VerificationContext) -> StepResult:
    if ctx.anchor_chain_id != ctx.settings.chain_id:
        return StepResult(
            name=STEP_NAME,
            status=StepStatus.FAIL,
            message=(
                "Proof anchor chain_id mismatch: "
                f"proof={ctx.anchor_chain_id} verifier={ctx.settings.chain_id}"
            ),
        )

    # tx.input is "0x" + merkle_root_hex
    tx_merkle_root = ctx.tx_input[2:] if ctx.tx_input.startswith("0x") else ctx.tx_input

    if tx_merkle_root.lower() == ctx.merkle_root.lower():
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)

    return StepResult(
        name=STEP_NAME, status=StepStatus.FAIL,
        message=f"On-chain merkleRoot mismatch: tx={tx_merkle_root[:16]}... proof={ctx.merkle_root[:16]}...",
    )
