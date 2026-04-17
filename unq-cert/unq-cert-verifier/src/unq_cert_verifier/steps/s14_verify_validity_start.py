from __future__ import annotations

from datetime import datetime, timezone

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Verify validity start date"


async def verify_validity_start(ctx: VerificationContext) -> StepResult:
    """Check that the certificate's issuanceDate/validFrom is not in the future."""
    cert = ctx.certificate

    # W3C VC v2 uses validFrom, v1 uses issuanceDate
    date_str = cert.get("validFrom") or cert.get("issuanceDate")

    if not date_str:
        return StepResult(name=STEP_NAME, status=StepStatus.PASS, message="No start date defined")

    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        if datetime.now(timezone.utc) < dt:
            return StepResult(
                name=STEP_NAME, status=StepStatus.FAIL,
                message=f"Certificate is not yet valid (starts {date_str})",
            )
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)
    except ValueError:
        return StepResult(
            name=STEP_NAME, status=StepStatus.FAIL,
            message=f"Invalid date format: {date_str}",
        )
