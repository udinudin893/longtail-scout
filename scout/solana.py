"""Solana mainnet checks via public JSON-RPC (read-only, no wallet needed).

The two checks that matter most for a long-tail token:
- mint authority: if still set, supply can be inflated at will.
- freeze authority: if still set, holders can be frozen out of selling.
Both are read straight from the mint account, not from a third-party label.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import requests

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"


@dataclass
class MintCheck:
    mint: str
    ok: bool
    mint_authority: str | None = None
    freeze_authority: str | None = None
    supply: str | None = None
    decimals: int | None = None
    program: str | None = None  # spl-token or spl-token-2022
    error: str | None = None

    @property
    def renounced(self) -> bool:
        return self.ok and self.mint_authority is None and self.freeze_authority is None


def check_mint(mint: str, rpc: str | None = None, timeout: int = 20) -> MintCheck:
    rpc = rpc or os.environ.get("SOLANA_RPC_URL") or DEFAULT_RPC
    payload = {
        "jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
        "params": [mint, {"encoding": "jsonParsed"}],
    }
    try:
        r = requests.post(rpc, json=payload, timeout=timeout)
        r.raise_for_status()
        value = (r.json().get("result") or {}).get("value")
        if not value:
            return MintCheck(mint, False, error="mint account not found on mainnet")
        parsed = (value.get("data") or {}).get("parsed") or {}
        info = parsed.get("info") or {}
        if parsed.get("type") != "mint":
            return MintCheck(mint, False, error=f"account is not a mint (type={parsed.get('type')!r})")
        return MintCheck(
            mint=mint, ok=True,
            mint_authority=info.get("mintAuthority"),
            freeze_authority=info.get("freezeAuthority"),
            supply=info.get("supply"), decimals=info.get("decimals"),
            program=parsed.get("program") or value.get("owner"),
        )
    except (requests.RequestException, ValueError) as exc:
        return MintCheck(mint, False, error=f"{type(exc).__name__}: {exc}")
