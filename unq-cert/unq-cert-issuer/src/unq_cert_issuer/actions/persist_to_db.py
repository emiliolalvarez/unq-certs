from __future__ import annotations

import logging

from ..db import insert_certificate
from ..pipeline.context import PipelineContext

logger = logging.getLogger("unq_cert_issuer.persist_to_db")


class PersistToDbAction:
    @property
    def name(self) -> str:
        return "persist_to_db"

    def execute(self, context: PipelineContext) -> PipelineContext:
        for cert_data in context.certificates:
            if cert_data.signed_certificate is None:
                continue
            filename = f"{cert_data.uid}.json"
            try:
                insert_certificate(
                    body=cert_data.signed_certificate,
                    merkle_root=context.merkle_root_hex,
                    tx_hash=context.tx_hash,
                    chain_type=context.config.chain,
                    filename=filename,
                )
            except Exception as exc:
                logger.error("Failed to persist certificate %s: %s", cert_data.uid, exc)
                context.errors.append(f"DB persist failed for {cert_data.uid}: {exc}")
        return context
