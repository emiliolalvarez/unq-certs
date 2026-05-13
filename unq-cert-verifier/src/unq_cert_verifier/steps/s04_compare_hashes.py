from __future__ import annotations

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Compare hashes"


async def compare_hashes(ctx: VerificationContext) -> StepResult:
    if ctx.computed_hash == ctx.target_hash:
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)
    return StepResult(
        name=STEP_NAME, status=StepStatus.FAIL,
        message=f"Hash mismatch: computed={ctx.computed_hash[:16]}... expected={ctx.target_hash[:16]}...",
    )
