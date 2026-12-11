"""CoinGecko API client.

Works in two modes:
- Analyst / Pro key (COINGECKO_API_KEY set): pro-api.coingecko.com with
  x-cg-pro-api-key header. Unlocks token info, top holders and megafilter.
- No key: public api.coingecko.com endpoints (trending/new pools, markets).
  Key-gated calls degrade gracefully and are reported as unavailable
  instead of failing the whole run.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import requests


@dataclass
class Fetch:
    """One API call plus its provenance, so every figure can be traced."""

    endpoint: str
    fetched_at: str
    ok: bool
    data: object = None
    error: str | None = None


@dataclass
class CoinGecko:
    api_key: str | None = field(default_factory=lambda: os.environ.get("COINGECKO_API_KEY") or None)
    timeout: int = 25
    _session: requests.Session = field(default_factory=requests.Session, repr=False)
    provenance: list[Fetch] = field(default_factory=list)

    @property
    def base(self) -> str:
        return "https://pro-api.coingecko.com/api/v3" if self.api_key else "https://api.coingecko.com/api/v3"

    @property
    def mode(self) -> str:
        return "Analyst/Pro key" if self.api_key else "public (no key)"

    def get(self, path: str, params: dict | None = None) -> Fetch:
        headers = {"accept": "application/json", "User-Agent": "longtail-scout/1.0"}
        if self.api_key:
            headers["x-cg-pro-api-key"] = self.api_key
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        last_err = None
        for attempt in range(3):
            try:
                r = self._session.get(f"{self.base}{path}", params=params or {}, headers=headers, timeout=self.timeout)
                if r.status_code == 429 or (r.status_code == 401 and not self.api_key and attempt < 2):
                    # Public tier sometimes answers 401 under load; retry before
                    # declaring the endpoint key-gated.
                    last_err = f"HTTP {r.status_code}"
                    time.sleep(2 * (attempt + 1))
                    continue
                if r.status_code >= 400:
                    fetch = Fetch(path, stamp, False, error=f"HTTP {r.status_code}")
                    self.provenance.append(fetch)
                    return fetch
                fetch = Fetch(path, stamp, True, data=r.json())
                self.provenance.append(fetch)
                return fetch
            except requests.RequestException as exc:  # network level
                last_err = f"{type(exc).__name__}: {exc}"
                time.sleep(1 + attempt)
        fetch = Fetch(path, stamp, False, error=last_err or "unknown error")
        self.provenance.append(fetch)
        return fetch

    # --- onchain (Solana) -------------------------------------------------
    def trending_pools(self, page: int = 1) -> Fetch:
        return self.get("/onchain/networks/solana/trending_pools", {"page": page})

    def new_pools(self, page: int = 1) -> Fetch:
        return self.get("/onchain/networks/solana/new_pools", {"page": page})

    def token_info(self, mint: str) -> Fetch:
        """Key-gated on public tier; returns ok=False there."""
        return self.get(f"/onchain/networks/solana/tokens/{mint}/info")

    def token_pools(self, mint: str) -> Fetch:
        return self.get(f"/onchain/networks/solana/tokens/{mint}/pools", {"page": 1})

    def top_holders(self, mint: str) -> Fetch:
        """Analyst-tier endpoint; degrades gracefully without a key."""
        return self.get(f"/onchain/networks/solana/tokens/{mint}/top_holders")

    # --- market context ---------------------------------------------------
    def sol_price(self) -> Fetch:
        return self.get("/simple/price", {"ids": "solana", "vs_currencies": "usd",
                                           "include_24hr_change": "true"})

    def solana_ecosystem(self, per_page: int = 10) -> Fetch:
        return self.get("/coins/markets", {
            "vs_currency": "usd", "category": "solana-ecosystem",
            "order": "market_cap_desc", "per_page": per_page, "page": 1,
            "price_change_percentage": "24h,7d",
        })
