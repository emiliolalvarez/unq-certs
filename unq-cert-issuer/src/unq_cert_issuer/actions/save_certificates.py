from __future__ import annotations

import json
from pathlib import Path

from ..pipeline.context import PipelineContext, PipelineError


class SaveCertificatesAction:
    @property
    def name(self) -> str:
        return "save_certificates"

    def execute(self, context: PipelineContext) -> PipelineContext:
        output_dir = Path(context.config.signed_certs_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        for cert_data in context.certificates:
            if cert_data.signed_certificate is None:
                context.errors.append(
                    PipelineError(
                        action=self.name,
                        message=f"No signed certificate for {cert_data.uid}",
                    )
                )
                return context

            path = output_dir / f"{cert_data.uid}.json"
            with open(path, "w") as f:
                json.dump(cert_data.signed_certificate, f)

        return context
