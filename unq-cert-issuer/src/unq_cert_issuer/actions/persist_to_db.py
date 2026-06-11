from __future__ import annotations

import logging

from ..db import _get_conn, bind_revocation_slot, insert_certificate, release_revocation_slot
from ..db.repositories.certificate_repository import CertificateRepository
from ..pipeline.context import PipelineContext

logger = logging.getLogger("unq_cert_issuer.persist_to_db")


class PersistToDbAction:
    @property
    def name(self) -> str:
        return "persist_to_db"

    def execute(self, context: PipelineContext) -> PipelineContext:
        cert_repo = CertificateRepository(conn_factory=_get_conn)
        for cert_data in context.certificates:
            if cert_data.signed_certificate is None:
                continue
            filename = f"{cert_data.uid}.json"
            try:
                cert_id = insert_certificate(
                    body=cert_data.signed_certificate,
                    merkle_root=context.merkle_root_hex,
                    tx_hash=context.tx_hash,
                    chain_type=context.config.chain,
                    chain_id=context.config.chain_id,
                    filename=filename,
                )
                if cert_data.revocation_entry_id is not None:
                    bind_revocation_slot(entry_id=cert_data.revocation_entry_id, certificate_id=cert_id)
                cert_repo.update_body_by_id(cert_id=cert_id, body=cert_data.signed_certificate)
            except Exception as exc:
                if cert_data.revocation_entry_id is not None:
                    try:
                        release_revocation_slot(cert_data.revocation_entry_id)
                    except Exception:
                        logger.warning("Failed to release revocation slot for %s", cert_data.uid)
                logger.error("Failed to persist certificate %s: %s", cert_data.uid, exc)
                context.errors.append(f"DB persist failed for {cert_data.uid}: {exc}")
        return context
