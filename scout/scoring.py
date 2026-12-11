"""Explainable risk scoring for Solana long-tail pools.

Every point is earned or lost for a stated reason with the raw figure
attached, so a memo never contains a number the reader cannot trace.
Score is 0-100 (higher = healthier). It is a screening tool, not advice.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _f(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def money(v: float) -> str:
    if v >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if v >= 1_000:
        return f"${v/1_000:.1f}k"
    return f"${v:.2f}"


@dataclass
class Pool:
    address: str
    name: str
    base_mint: str
    price_usd: float
    liquidity_usd: float
    volume_24h: float
    fdv_usd: float
    change_1h: float
    change_24h: float
    buys_24h: int
    sells_24h: int
    buyers_24h: int
    sellers_24h: int
    created_at: str | None
    dex: str = ""

    @property
    def symbol(self) -> str:
        return self.name.split("/")[0].strip() if "/" in self.name else self.name

    @property
    def age_hours(self) -> float | None:
        if not self.created_at:
            return None
        try:
            born = datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
            return max(0.0, (datetime.now(timezone.utc) - born).total_seconds() / 3600)
        except ValueError:
            return None

    @classmethod
    def from_api(cls, item: dict) -> "Pool":
        a = item.get("attributes") or {}
        rel = item.get("relationships") or {}
        base_id = ((rel.get("base_token") or {}).get("data") or {}).get("id", "")
        mint = base_id.split("_", 1)[1] if "_" in base_id else ""
        dex_id = ((rel.get("dex") or {}).get("data") or {}).get("id", "")
        tx = (a.get("transactions") or {}).get("h24") or {}
        chg = a.get("price_change_percentage") or {}
        vol = a.get("volume_usd") or {}
        return cls(
            address=a.get("address", ""), name=a.get("name", "?"), base_mint=mint,
            price_usd=_f(a.get("base_token_price_usd")),
            liquidity_usd=_f(a.get("reserve_in_usd")),
            volume_24h=_f(vol.get("h24")), fdv_usd=_f(a.get("fdv_usd")),
            change_1h=_f(chg.get("h1")), change_24h=_f(chg.get("h24")),
            buys_24h=int(tx.get("buys") or 0), sells_24h=int(tx.get("sells") or 0),
            buyers_24h=int(tx.get("buyers") or 0), sellers_24h=int(tx.get("sellers") or 0),
            created_at=a.get("pool_created_at"), dex=dex_id,
        )


@dataclass
class Verdict:
    pool: Pool
    score: int
    grade: str            # PASS / WATCH / AVOID
    reasons: list[str] = field(default_factory=list)   # (+) strengths
    flags: list[str] = field(default_factory=list)     # (!) risks


def score_pool(pool: Pool, mint_renounced: bool | None = None) -> Verdict:
    """mint_renounced: True/False from Solana RPC, None if not checked."""
    pts = 0.0
    reasons: list[str] = []
    flags: list[str] = []

    # Liquidity depth (25 pts, log scale: $1k->0, $50k->~14, $1M->25)
    liq = pool.liquidity_usd
    liq_pts = 25 * min(1.0, max(0.0, (math.log10(max(liq, 1)) - 3) / 3)) if liq > 0 else 0
    pts += liq_pts
    if liq >= 50_000:
        reasons.append(f"liquidity {money(liq)} — exits are realistic")
    elif liq >= 20_000:
        pass  # workable depth; no flag, no bragging
    elif liq >= 5_000:
        flags.append(f"liquidity only {money(liq)} — slippage will hurt")
    else:
        flags.append(f"liquidity {money(liq)} — effectively trapped size")

    # Organic activity: volume relative to liquidity (20 pts).
    # Too low = dead. Absurdly high vs liquidity = wash-trading smell.
    ratio = pool.volume_24h / liq if liq > 0 else 0
    if 0.3 <= ratio <= 8:
        pts += 20
        reasons.append(f"24h volume {money(pool.volume_24h)} = {ratio:.1f}x liquidity (organic range)")
    elif ratio > 8:
        pts += 6
        flags.append(f"24h volume is {ratio:.0f}x liquidity — wash-trading pattern")
    elif ratio > 0:
        pts += 20 * (ratio / 0.3)
        flags.append(f"24h volume {money(pool.volume_24h)} is thin vs liquidity")
    else:
        flags.append("no 24h volume reported")

    # Trader breadth (15 pts): many unique buyers beats a few whales.
    traders = pool.buyers_24h + pool.sellers_24h
    pts += 15 * min(1.0, math.log10(max(traders, 1)) / 3)  # 1000 traders -> full
    if traders >= 300:
        reasons.append(f"{traders} unique traders in 24h — broad participation")
    elif traders < 30:
        flags.append(f"only {traders} unique traders in 24h — easy to manipulate")

    # Buy/sell balance (10 pts)
    total_tx = pool.buys_24h + pool.sells_24h
    if total_tx:
        buy_share = pool.buys_24h / total_tx
        pts += 10 * (1 - abs(buy_share - 0.5) * 2)
        if buy_share < 0.35:
            flags.append(f"sell pressure: {pool.sells_24h} sells vs {pool.buys_24h} buys (24h)")
        elif buy_share > 0.65:
            reasons.append(f"buy pressure: {pool.buys_24h} buys vs {pool.sells_24h} sells (24h)")

    # FDV vs liquidity (10 pts): huge FDV on thin liquidity = exit illusion.
    if liq > 0 and pool.fdv_usd > 0:
        fdv_ratio = pool.fdv_usd / liq
        if fdv_ratio <= 20:
            pts += 10
        elif fdv_ratio <= 100:
            pts += 5
            flags.append(f"FDV {money(pool.fdv_usd)} is {fdv_ratio:.0f}x liquidity")
        else:
            flags.append(f"FDV {money(pool.fdv_usd)} is {fdv_ratio:.0f}x liquidity — valuation is fiction at size")

    # Age (10 pts): survived > 7 days beats born an hour ago.
    age = pool.age_hours
    if age is not None:
        pts += 10 * min(1.0, age / (24 * 7))
        if age < 6:
            shown = f"{age*60:.0f}m" if age < 1 else f"{age:.1f}h"
            flags.append(f"pool is {shown} old — no track record yet")
        elif age >= 24 * 7:
            reasons.append(f"pool age {age/24:.0f}d — survived its first week")

    # Momentum sanity (10 pts): vertical moves usually end vertically.
    move = abs(pool.change_24h)
    if move <= 50:
        pts += 10
    elif move <= 150:
        pts += 5
        flags.append(f"24h move {pool.change_24h:+.0f}% — extended")
    else:
        flags.append(f"24h move {pool.change_24h:+.0f}% — parabolic, late-entry risk")

    # Hard gates (caps, not points): no amount of hype offsets these.
    cap = 100
    if liq < 5_000:
        cap = min(cap, 49)   # cannot PASS on trapped liquidity
    elif liq < 20_000:
        cap = min(cap, 64)
    if age is not None and age < 1:
        cap = min(cap, 59)   # born within the hour: unproven by definition
    if move > 300:
        cap = min(cap, 64)   # parabolic day: cannot PASS, however deep
    if mint_renounced is False:
        cap = 39
        flags.append("mint/freeze authority still live on Solana — supply or exits can be controlled")
    elif mint_renounced is True:
        reasons.append("mint + freeze authority renounced (verified via Solana RPC)")

    score = int(round(min(pts, cap)))
    grade = "PASS" if score >= 65 else "WATCH" if score >= 40 else "AVOID"
    return Verdict(pool=pool, score=score, grade=grade, reasons=reasons, flags=flags)
