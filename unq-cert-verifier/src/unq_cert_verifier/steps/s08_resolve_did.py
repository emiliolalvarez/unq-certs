from __future__ import annotations

from ..context import VerificationContext
from ..did_resolver import DIDResolutionError, resolve_did_document
from ..models import StepResult, StepStatus

STEP_NAME = "Resolve DID"


async def resolve_did(ctx: VerificationContext) -> StepResult:
    vm = ctx.proof_object.get("verificationMethod", "")
    did = vm.split("#")[0] if "#" in vm else vm

    if not did.startswith("did:"):
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=f"Invalid DID: {did}")

    try:
        doc = await resolve_did_document(ctx.http_client, ctx.settings.did_resolver_url, did)
        ctx.did_document = doc

        # Try to fetch issuer profile from DID service endpoint
        services = doc.get("service", [])
        for svc in services:
            if svc.get("type") == "IssuerProfile":
                profile_url = svc.get("serviceEndpoint", "")
                if profile_url:
                    try:
                        resp = await ctx.http_client.get(profile_url)
                        if resp.status_code == 200:
                            ctx.issuer_profile = resp.json()
                    except Exception:
                        pass  # Non-critical, profile is for display only
                break

        return StepResult(name=STEP_NAME, status=StepStatus.PASS)
    except (DIDResolutionError, Exception) as exc:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=str(exc))
