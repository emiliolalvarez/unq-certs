from __future__ import annotations

import hashlib

from ..pipeline.context import PipelineContext, PipelineError


class HashAction:
    @property
    def name(self) -> str:
        return "hash"

    def execute(self, context: PipelineContext) -> PipelineContext:
        for cert_data in context.certificates:
            if cert_data.canonical_form is None:
                context.errors.append(
                    PipelineError(
                        action=self.name,
                        message=f"No canonical form for cert {cert_data.uid}",
                    )
                )
                return context
            cert_data.certificate_hash = hashlib.sha256(
                cert_data.canonical_form
            ).hexdigest()

        return context
