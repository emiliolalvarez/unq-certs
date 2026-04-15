from __future__ import annotations

from ..pipeline.context import PipelineContext

# Contexts to add for DataIntegrityProof support
_DATA_INTEGRITY_V2 = "https://w3id.org/security/data-integrity/v2"
_BLOCKCERTS_V3_1 = "https://w3id.org/blockcerts/v3.1"

# Context to remove (replaced by v3.1)
_BLOCKCERTS_V3 = "https://w3id.org/blockcerts/v3"


class UpdateContextAction:
    @property
    def name(self) -> str:
        return "update_context"

    def execute(self, context: PipelineContext) -> PipelineContext:
        for cert_data in context.certificates:
            cert = cert_data.signed_certificate
            if cert is None:
                continue

            ctx = cert.get("@context", [])
            new_ctx = []

            for item in ctx:
                # Remove old blockcerts/v3 (will be replaced by v3.1)
                if item == _BLOCKCERTS_V3:
                    continue
                new_ctx.append(item)

            # Append new contexts if not already present
            if _DATA_INTEGRITY_V2 not in new_ctx:
                new_ctx.append(_DATA_INTEGRITY_V2)
            if _BLOCKCERTS_V3_1 not in new_ctx:
                new_ctx.append(_BLOCKCERTS_V3_1)

            cert["@context"] = new_ctx

        return context
