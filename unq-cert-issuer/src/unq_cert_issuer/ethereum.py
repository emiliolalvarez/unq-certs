from __future__ import annotations

import logging

from web3 import Web3
from web3.providers import HTTPProvider

logger = logging.getLogger("unq_cert_issuer.ethereum")


class EthereumConnector:
    """Thin wrapper around web3.py v7+ for Ethereum RPC operations."""

    def __init__(self, rpc_url: str) -> None:
        self.w3 = Web3(HTTPProvider(rpc_url))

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
