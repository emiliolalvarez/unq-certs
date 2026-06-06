from __future__ import annotations

from ..blockchain import (
    BlockchainError,
    fetch_transaction_explorer,
    fetch_transaction_rpc,
)
from ..context import VerificationContext
from ..models import StepResult, StepStatus

STEP_NAME = "Fetch transaction"


def _rpc_headers(settings) -> dict[str, str] | None:
    if settings.chain.lower() != "bfa":
        return None
    return {
        "Content-Type": "application/json",
        "X-Access-Token": settings.bfa_access_token,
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

    if settings.chain.lower() == "bfa" and not settings.bfa_access_token:
        return StepResult(
            name=STEP_NAME,
            status=StepStatus.FAIL,
            message="BFA RPC requires UNQ_VERIFIER_BFA_ACCESS_TOKEN",
        )

    # Try RPC first
    if settings.rpc_url:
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
        except BlockchainError:
            pass  # fallback to explorer

    # Try explorer API
    if settings.explorer_base_url and settings.explorer_api_key:
        try:
            tx = await fetch_transaction_explorer(
                ctx.http_client,
                settings.explorer_base_url,
                settings.explorer_api_key,
                settings.explorer_key_param,
                tx_hash,
            )
            ctx.tx_input = tx.input_data
            ctx.tx_from = tx.from_address
            return StepResult(name=STEP_NAME, status=StepStatus.PASS)
        except BlockchainError as exc:
            return StepResult(name=STEP_NAME, status=StepStatus.FAIL, message=str(exc))

    return StepResult(
        name=STEP_NAME, status=StepStatus.FAIL,
        message="No RPC or explorer API configured for transaction lookup",
    )
