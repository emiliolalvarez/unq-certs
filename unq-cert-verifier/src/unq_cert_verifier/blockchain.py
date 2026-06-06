from __future__ import annotations

from dataclasses import dataclass

import httpx


class BlockchainError(Exception):
    pass


@dataclass
class TransactionData:
    tx_hash: str
    from_address: str
    input_data: str  # "0x..." hex
    block_number: int | None = None


async def fetch_transaction_rpc(
    client: httpx.AsyncClient,
    rpc_url: str,
    tx_hash: str,
    headers: dict[str, str] | None = None,
) -> TransactionData:
    """Fetch transaction via JSON-RPC eth_getTransactionByHash."""
    payload = {
        "jsonrpc": "2.0",
        "method": "eth_getTransactionByHash",
        "params": [tx_hash if tx_hash.startswith("0x") else f"0x{tx_hash}"],
        "id": 1,
    }
    request_kwargs = {"json": payload}
    if headers is not None:
        request_kwargs["headers"] = headers
    response = await client.post(rpc_url, **request_kwargs)
    response.raise_for_status()
    result = response.json()

    if "error" in result:
        raise BlockchainError(f"RPC error: {result['error']}")

    tx = result.get("result")
    if tx is None:
        raise BlockchainError(f"Transaction not found: {tx_hash}")

    return TransactionData(
        tx_hash=tx["hash"],
        from_address=tx["from"].lower(),
        input_data=tx.get("input", "0x"),
        block_number=int(tx["blockNumber"], 16) if tx.get("blockNumber") else None,
    )


async def fetch_transaction_explorer(
    client: httpx.AsyncClient,
    base_url: str,
    api_key: str,
    key_param: str,
    tx_hash: str,
) -> TransactionData:
    """Fetch transaction via Etherscan-compatible API."""
    params = {
        "module": "proxy",
        "action": "eth_getTransactionByHash",
        "txhash": tx_hash if tx_hash.startswith("0x") else f"0x{tx_hash}",
        key_param: api_key,
    }
    response = await client.get(base_url, params=params)
    response.raise_for_status()
    data = response.json()

    tx = data.get("result")
    if tx is None or isinstance(tx, str):
        raise BlockchainError(f"Explorer returned no transaction: {data}")

    return TransactionData(
        tx_hash=tx["hash"],
        from_address=tx["from"].lower(),
        input_data=tx.get("input", "0x"),
        block_number=int(tx["blockNumber"], 16) if tx.get("blockNumber") else None,
    )
