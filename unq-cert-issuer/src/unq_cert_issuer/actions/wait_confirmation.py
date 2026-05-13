from __future__ import annotations

import logging
import time

from ..pipeline.context import PipelineContext, PipelineError

logger = logging.getLogger("unq_cert_issuer.actions.wait_confirmation")


class WaitConfirmationAction:
    @property
    def name(self) -> str:
        return "wait_confirmation"

    def execute(self, context: PipelineContext) -> PipelineContext:
        if context.tx_hash is None:
            context.errors.append(
                PipelineError(action=self.name, message="No transaction hash")
            )
            return context

        timeout = context.config.tx_timeout
        start = time.time()

        while time.time() - start < timeout:
            receipt = context.ethereum.get_transaction_receipt(context.tx_hash)
            if receipt is not None:
                status = receipt.get("status", 0)
                if status == 1:
                    context.receipt = receipt
                    logger.info("Transaction confirmed: %s", context.tx_hash)
                    return context
                else:
                    context.errors.append(
                        PipelineError(
                            action=self.name,
                            message=f"Transaction reverted: {context.tx_hash}",
                        )
                    )
                    return context
            time.sleep(5)

        context.errors.append(
            PipelineError(
                action=self.name,
                message=f"Transaction not confirmed after {timeout}s: {context.tx_hash}",
            )
        )
        return context
