from __future__ import annotations

from ..context import VerificationContext
from ..models import StepResult, StepStatus
from ..pubkey import PublicKeyError, eth_address_from_jwk, eth_address_from_koblitz

STEP_NAME = "Derive Ethereum address"


async def derive_ethereum_address(ctx: VerificationContext) -> StepResult:
    try:
        if ctx.public_key_jwk:
            ctx.derived_address = eth_address_from_jwk(ctx.public_key_jwk)
        elif ctx.public_key_koblitz:
            ctx.derived_address = eth_address_from_koblitz(ctx.public_key_koblitz)
        else:
            return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message="No public key available")
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)
    except PublicKeyError as exc:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=str(exc))
