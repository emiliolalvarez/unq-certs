from __future__ import annotations

from web3 import Web3

from ..pipeline.context import PipelineContext, PipelineError


class CreateTransactionAction:
    @property
    def name(self) -> str:
        return "create_transaction"

    def execute(self, context: PipelineContext) -> PipelineContext:
        if context.merkle_root_hex is None:
            context.errors.append(
                PipelineError(action=self.name, message="No merkle root available")
            )
            return context

        config = context.config
        eth = context.ethereum
        address = Web3.to_checksum_address(config.issuing_address)

        gas_price = (
            config.gas_price_gwei * 10**9
            if config.gas_price_gwei > 0
            else eth.get_gas_price()
        )

        tx = {
            "from": address,
            "to": address,  # self-send
            "value": 0,
            "data": bytes.fromhex(context.merkle_root_hex),
            "gas": config.gas_limit,
            "gasPrice": gas_price,
            "nonce": eth.get_nonce(config.issuing_address),
            "chainId": config.chain_id,
        }

        context.unsigned_tx = tx
        return context
