"""Memo / brief rendering. Every figure carries its source endpoint."""
from __future__ import annotations

from datetime import datetime, timezone

from .coingecko import CoinGecko
from .scoring import Pool, Verdict, money
from .solana import MintCheck

ATTRIBUTION = "Data by CoinGecko API (https://www.coingecko.com/en/api) · Solana RPC mainnet-beta"


def pool_line(v: Verdict) -> str:
    p = v.pool
    if p.age_hours is None:
        age = "?"
    elif p.age_hours >= 24:
        age = f"{p.age_hours/24:.1f}d"
    elif p.age_hours >= 1:
        age = f"{p.age_hours:.1f}h"
    else:
        age = f"{p.age_hours*60:.0f}m"
    return (f"[{v.grade} {v.score:>3}] {p.symbol:<14} liq {money(p.liquidity_usd):>9} "
            f"vol24 {money(p.volume_24h):>9} 24h {p.change_24h:+7.1f}% age {age:>5} "
            f"dex {p.dex or '-'}")


def memo(v: Verdict, mint: MintCheck | None, cg: CoinGecko) -> str:
    p = v.pool
    lines = [
        f"# Due-diligence memo — {p.name}",
        "",
        f"**Verdict: {v.grade} · score {v.score}/100** (screening aid, not financial advice)",
        "",
        "| Figure | Value | Source |",
        "|---|---|---|",
        f"| Price | ${p.price_usd:.8g} | CoinGecko onchain pool |",
        f"| Liquidity (reserve) | {money(p.liquidity_usd)} | CoinGecko onchain pool |",
        f"| Volume 24h | {money(p.volume_24h)} | CoinGecko onchain pool |",
        f"| FDV | {money(p.fdv_usd)} | CoinGecko onchain pool |",
        f"| Price change 1h / 24h | {p.change_1h:+.1f}% / {p.change_24h:+.1f}% | CoinGecko onchain pool |",
        f"| Buys / sells 24h | {p.buys_24h} / {p.sells_24h} | CoinGecko onchain pool |",
        f"| Unique buyers / sellers 24h | {p.buyers_24h} / {p.sellers_24h} | CoinGecko onchain pool |",
        f"| Pool created | {p.created_at or 'unknown'} | CoinGecko onchain pool |",
        f"| Pool address | `{p.address}` | CoinGecko onchain pool |",
        f"| Base mint | `{p.base_mint}` | CoinGecko onchain pool |",
    ]
    if mint is not None:
        if mint.ok:
            lines += [
                f"| Mint authority | {mint.mint_authority or 'renounced'} | Solana RPC getAccountInfo |",
                f"| Freeze authority | {mint.freeze_authority or 'renounced'} | Solana RPC getAccountInfo |",
                f"| Token program | {mint.program} | Solana RPC getAccountInfo |",
            ]
        else:
            lines.append(f"| Mint check | unavailable: {mint.error} | Solana RPC |")
    lines += ["", "## Why this score", ""]
    lines += [f"- (+) {r}" for r in v.reasons] or ["- (+) no strengths found"]
    lines += [f"- (!) {f}" for f in v.flags] or ["- (!) no risk flags raised"]
    lines += ["", "## Provenance", ""]
    for fetch in cg.provenance:
        status = "ok" if fetch.ok else f"FAILED ({fetch.error})"
        lines.append(f"- `{fetch.endpoint}` @ {fetch.fetched_at} — {status}")
    lines += ["", f"_{ATTRIBUTION}. Generated {datetime.now(timezone.utc).isoformat(timespec='seconds')}._"]
    return "\n".join(lines) + "\n"


def daily_brief(verdicts: list[Verdict], cg: CoinGecko, sol_usd: float | None) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [f"# LongTail Scout — Solana brief {today}", ""]
    if sol_usd:
        lines.append(f"SOL ${sol_usd:,.2f} (CoinGecko simple/price). "
                     f"Screened {len(verdicts)} pools; "
                     f"{sum(1 for v in verdicts if v.grade == 'PASS')} PASS, "
                     f"{sum(1 for v in verdicts if v.grade == 'WATCH')} WATCH, "
                     f"{sum(1 for v in verdicts if v.grade == 'AVOID')} AVOID.")
        lines.append("")
    for grade in ("PASS", "WATCH", "AVOID"):
        group = [v for v in verdicts if v.grade == grade]
        if not group:
            continue
        lines.append(f"## {grade}")
        lines.append("")
        for v in group:
            lines.append(f"- {pool_line(v)}")
            for flag in v.flags[:2]:
                lines.append(f"  - (!) {flag}")
        lines.append("")
    lines.append(f"_{ATTRIBUTION}._")
    return "\n".join(lines) + "\n"
