from __future__ import annotations

from pathlib import Path

from web3 import Account

from ..pipeline.context import PipelineContext, PipelineError


class SignTransactionAction:
    @property
    def name(self) -> str:
        return "sign_transaction"

    def execute(self, context: PipelineContext) -> PipelineContext:
        if context.unsigned_tx is None:
            context.errors.append(
                PipelineError(action=self.name, message="No unsigned transaction")
            )
            return context

        key_path = Path(context.config.private_key_path)
        private_key = key_path.read_text().strip()
        if not private_key.startswith("0x"):
            private_key = "0x" + private_key

        signed = Account.sign_transaction(context.unsigned_tx, private_key)
        context.signed_tx_raw = signed.raw_transaction

        return context
