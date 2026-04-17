from __future__ import annotations

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Compare issuer address"


async def compare_issuer_address(ctx: VerificationContext) -> StepResult:
    if ctx.derived_address.lower() == ctx.tx_from.lower():
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)

    return StepResult(
        name=STEP_NAME, status=StepStatus.FAIL,
        message=f"Address mismatch: derived={ctx.derived_address} tx.from={ctx.tx_from}",
    )
