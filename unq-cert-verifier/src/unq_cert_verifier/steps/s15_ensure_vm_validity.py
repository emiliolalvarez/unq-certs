from __future__ import annotations

from datetime import datetime, timezone

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Ensure verification method validity"


async def ensure_verification_method_validity(ctx: VerificationContext) -> StepResult:
    """
    Verify that the verification method referenced in the proof exists in the
    DID document's assertionMethod list, confirming the issuer authorized this
    key for making assertions (signing credentials).
    """
    vm_id = ctx.proof_object.get("verificationMethod", "")

    did_doc = ctx.did_document
    if did_doc is None:
        return StepResult(
            name=STEP_NAME, status=StepStatus.FAIL,
            message="No DID document available",
        )

    # Check that the verificationMethod is listed in assertionMethod
    assertion_methods = did_doc.get("assertionMethod", [])
    fragment = vm_id.split("#")[-1] if "#" in vm_id else ""

    found = False
    for am in assertion_methods:
        # assertionMethod can be a string (reference) or an object
        if isinstance(am, str):
            if am == vm_id or am.endswith(f"#{fragment}"):
                found = True
                break
        elif isinstance(am, dict):
            if am.get("id") == vm_id or am.get("id", "").endswith(f"#{fragment}"):
                found = True
                break

    if not found:
        return StepResult(
            name=STEP_NAME, status=StepStatus.FAIL,
            message=f"Verification method '{vm_id}' is not listed in DID assertionMethod",
        )

    return StepResult(name=STEP_NAME, status=StepStatus.PASS)
