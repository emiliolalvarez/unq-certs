from __future__ import annotations

import logging

from web3 import Web3
from web3.providers import HTTPProvider

logger = logging.getLogger("unq_cert_issuer.ethereum")


class EthereumConnector:
    """Thin wrapper around web3.py v7+ for Ethereum RPC operations."""

    def __init__(self, rpc_url: str, headers: dict[str, str] | None = None) -> None:
        provider_headers = {"Content-Type": "application/json", **headers} if headers else None
        provider = (
            HTTPProvider(rpc_url, request_kwargs={"headers": provider_headers})
            if provider_headers
            else HTTPProvider(rpc_url)
        )
        self.w3 = Web3(provider)

    def is_connected(self) -> bool:
        return self.w3.is_connected()

    def get_chain_id(self) -> int:
        return self.w3.eth.chain_id

    def get_balance(self, address: str) -> int:
        return self.w3.eth.get_balance(Web3.to_checksum_address(address))

    def get_nonce(self, address: str) -> int:
        return self.w3.eth.get_transaction_count(Web3.to_checksum_address(address))

    def get_gas_price(self) -> int:
        return self.w3.eth.gas_price

    def send_raw_transaction(self, signed_tx_raw: bytes) -> str:
        tx_hash = self.w3.eth.send_raw_transaction(signed_tx_raw)
        return tx_hash.hex()

    def get_transaction_receipt(self, tx_hash: str) -> dict | None:
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return dict(receipt) if receipt else None
        except Exception:
            return None
