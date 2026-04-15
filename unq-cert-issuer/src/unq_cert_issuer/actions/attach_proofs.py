from __future__ import annotations

import copy

from ..pipeline.context import PipelineContext, PipelineError


class AttachProofsAction:
    @property
    def name(self) -> str:
        return "attach_proofs"

    def execute(self, context: PipelineContext) -> PipelineContext:
        for cert_data in context.certificates:
            if cert_data.proof_object is None:
                context.errors.append(
                    PipelineError(
                        action=self.name,
                        message=f"No proof for cert {cert_data.uid}",
                    )
                )
                return context

            signed = copy.deepcopy(cert_data.unsigned_certificate)
            signed["proof"] = cert_data.proof_object
            cert_data.signed_certificate = signed

        return context
