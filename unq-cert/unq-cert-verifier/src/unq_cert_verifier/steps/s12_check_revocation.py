from __future__ import annotations

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Check revocation"


async def check_revocation(ctx: VerificationContext) -> StepResult:
    status = ctx.certificate.get("credentialStatus")
    if status is None:
        return StepResult(name=STEP_NAME, status=StepStatus.PASS, message="No revocation status defined")
    # Future: implement actual revocation list check
    return StepResult(name=STEP_NAME, status=StepStatus.PASS, message="Revocation check not yet implemented")
