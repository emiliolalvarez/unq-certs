from __future__ import annotations

from ..blockchain import (
    BlockchainError,
    fetch_transaction_rpc,
)
from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Fetch transaction"


def _rpc_headers(settings) -> dict[str, str] | None:
    if not settings.rpc_headers:
        return None
    return {
        "Content-Type": "application/json",
        **settings.rpc_headers,
    }


async def fetch_transaction(ctx: VerificationContext) -> StepResult:
    settings = ctx.settings
    tx_hash = ctx.tx_hash

    if ctx.anchor_chain_id != settings.chain_id:
        return StepResult(
            name=STEP_NAME,
            status=StepStatus.FAIL,
            message=(
                "Proof anchor chain_id mismatch: "
                f"proof={ctx.anchor_chain_id} verifier={settings.chain_id}"
            ),
        )

    if not settings.rpc_url:
        return StepResult(
            name=STEP_NAME,
            status=StepStatus.FAIL,
            message="No RPC configured for transaction lookup",
        )

    try:
        tx = await fetch_transaction_rpc(
            ctx.http_client,
            settings.rpc_url,
            tx_hash,
            headers=_rpc_headers(settings),
        )
        ctx.tx_input = tx.input_data
        ctx.tx_from = tx.from_address
        return StepResult(name=STEP_NAME, status=StepStatus.PASS)
    except BlockchainError as exc:
        return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=str(exc))
