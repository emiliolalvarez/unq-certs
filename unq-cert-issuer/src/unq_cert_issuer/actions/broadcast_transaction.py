from __future__ import annotations

import logging
import time

from ..pipeline.context import PipelineContext, PipelineError

logger = logging.getLogger("unq_cert_issuer.actions.broadcast")


class BroadcastTransactionAction:
    @property
    def name(self) -> str:
        return "broadcast_transaction"

    def execute(self, context: PipelineContext) -> PipelineContext:
        if context.signed_tx_raw is None:
            context.errors.append(
                PipelineError(action=self.name, message="No signed transaction")
            )
            return context

        retries = context.config.tx_retries
        last_error: Exception | None = None

        for attempt in range(1, retries + 1):
            try:
                tx_hash = context.ethereum.send_raw_transaction(context.signed_tx_raw)
                context.tx_hash = tx_hash
                logger.info("Transaction broadcast: %s (attempt %d)", tx_hash, attempt)
                return context
            except Exception as exc:
                last_error = exc
                logger.warning("Broadcast attempt %d failed: %s", attempt, exc)
                if attempt < retries:
                    time.sleep(2**attempt)

        context.errors.append(
            PipelineError(
                action=self.name,
                message=f"All {retries} broadcast attempts failed: {last_error}",
            )
        )
        return context
