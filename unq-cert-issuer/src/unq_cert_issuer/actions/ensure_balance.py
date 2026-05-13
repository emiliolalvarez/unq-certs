from __future__ import annotations

from ..pipeline.context import PipelineContext, PipelineError


class EnsureBalanceAction:
    @property
    def name(self) -> str:
        return "ensure_balance"

    def execute(self, context: PipelineContext) -> PipelineContext:
        address = context.config.issuing_address
        min_balance = context.config.min_balance_wei
        balance = context.ethereum.get_balance(address)

        if balance < min_balance:
            context.errors.append(
                PipelineError(
                    action=self.name,
                    message=(
                        f"Insufficient balance for {address}: "
                        f"{balance} wei < {min_balance} wei minimum"
                    ),
                )
            )

        return context
