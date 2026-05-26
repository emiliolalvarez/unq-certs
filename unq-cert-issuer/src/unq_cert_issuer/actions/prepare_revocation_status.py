from __future__ import annotations

import logging

from ..db import reserve_revocation_slot
from ..pipeline.context import PipelineContext

logger = logging.getLogger("unq_cert_issuer.prepare_revocation_status")


class PrepareRevocationStatusAction:
    @property
    def name(self) -> str:
        return "prepare_revocation_status"

    def execute(self, context: PipelineContext) -> PipelineContext:
        for cert_data in context.certificates:
            try:
                entry_id, list_number, status_index = reserve_revocation_slot(
                    capacity=context.config.revocation_list_capacity,
                )
                cert_data.revocation_entry_id = entry_id
                cert_data.revocation_list_number = list_number
                cert_data.revocation_status_index = status_index
                cert_data.unsigned_certificate["credentialStatus"] = {
                    "id": f"{context.config.revocation_base_url}/{list_number}#{status_index}",
                    "type": "StatusList2021Entry",
                    "statusPurpose": "revocation",
                    "statusListIndex": str(status_index),
                    "statusListCredential": f"{context.config.revocation_base_url}/{list_number}",
                }
            except Exception as exc:
                logger.error("Failed to prepare revocation status for %s: %s", cert_data.uid, exc)
                context.errors.append(f"Revocation prepare failed for {cert_data.uid}: {exc}")
        return context
