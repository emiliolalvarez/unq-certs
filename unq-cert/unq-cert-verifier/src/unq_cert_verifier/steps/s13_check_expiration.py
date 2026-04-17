from __future__ import annotations

from datetime import datetime, timezone

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Check expiration"


async def check_expiration(ctx: VerificationContext) -> StepResult:
    expiration = ctx.certificate.get("expirationDate")
    if expiration is None:
        return StepResult(name=STEP_NAME, status=StepStatus.PASS, message="No expiration date")

    try:
        exp_dt = datetime.fromisoformat(expiration.replace("Z", "+00:00"))
        if datetime.now(timezone.utc) > exp_dt:
            return StepResult(
                name=STEP_NAME, status=StepStatus.FAIL,
                message=f"Certificate expired on {expiration}",
            )
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)
    except ValueError:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=f"Invalid date format: {expiration}")
