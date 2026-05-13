from __future__ import annotations

from ..canonicalize import canonicalize_and_hash
from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Compute local hash"


async def compute_local_hash(ctx: VerificationContext) -> StepResult:
    computed = canonicalize_and_hash(ctx.cert_without_proof, ctx.settings.context_cache_dir)
    ctx.computed_hash = computed
    return StepResult(name=STEP_NAME, status=StepStatus.PASS)
