from __future__ import annotations


def build_tx_explorer_url(template: str, tx_hash: str | None) -> str | None:
    """Construye la URL del explorer para una transacción.

    Retorna None si tx_hash es None o si template está vacío.
    Usa str.format(tx_hash=tx_hash) — el placeholder es {tx_hash}.
    """
    if not tx_hash or not template:
        return None
    try:
        return template.format(tx_hash=tx_hash)
    except (KeyError, ValueError):
        return None
