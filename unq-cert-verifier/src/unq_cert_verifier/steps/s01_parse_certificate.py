from __future__ import annotations

import copy

from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Parse certificate"


async def parse_certificate(ctx: VerificationContext) -> StepResult:
    cert = ctx.certificate

    proof = cert.get("proof")
    if proof is None:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="Certificate has no proof")

    proof_type = proof.get("type", "")
    if proof_type != "DataIntegrityProof":
        return StepResult(
            name=STEP_NAME, status=StepStatus.FAIL,
            message=f"Invalid proof type: {proof_type}. Expected DataIntegrityProof",
        )

    cryptosuite = proof.get("cryptosuite", "")
    if cryptosuite != "merkle-proof-2019":
        return StepResult(
            name=STEP_NAME, status=StepStatus.FAIL,
            message=f"Unsupported cryptosuite: {cryptosuite}",
        )

    if not proof.get("proofValue"):
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="Missing proofValue")

    proof_purpose = proof.get("proofPurpose", "")
    if proof_purpose != "assertionMethod":
        return StepResult(
            name=STEP_NAME, status=StepStatus.FAIL,
            message=f"Invalid proofPurpose: {proof_purpose}. Expected assertionMethod",
        )

    ctx.proof_object = proof
    cert_copy = copy.deepcopy(cert)
    del cert_copy["proof"]
    ctx.cert_without_proof = cert_copy

    return StepResult(name=STEP_NAME, status=StepStatus.PASS)
