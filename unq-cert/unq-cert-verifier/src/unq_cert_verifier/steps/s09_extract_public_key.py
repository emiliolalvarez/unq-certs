from __future__ import annotations

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Extract public key"


async def extract_public_key(ctx: VerificationContext) -> StepResult:
    vm_id = ctx.proof_object.get("verificationMethod", "")
    methods = ctx.did_document.get("verificationMethod", [])

    # Find matching verification method by id or fragment
    match = None
    for method in methods:
        if method.get("id") == vm_id or method.get("id", "").endswith(vm_id.split("#")[-1]):
            match = method
            break

    if match is None:
        return StepResult(
            name=STEP_NAME, status=StepStatus.FAIL,
            message=f"Verification method '{vm_id}' not found in DID document",
        )

    if "publicKeyJwk" in match:
        ctx.public_key_jwk = match["publicKeyJwk"]
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)

    mid = match.get("id", "")
    if "ecdsa-koblitz-pubkey:" in mid:
        ctx.public_key_koblitz = mid
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)

    return StepResult(
        name=STEP_NAME, status=StepStatus.FAIL,
        message="No publicKeyJwk or ecdsa-koblitz-pubkey in verification method",
    )
