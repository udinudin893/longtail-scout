"""LongTail Scout CLI.

  python -m scout scout [--source trending|new|both] [--limit N] [--check-mints]
  python -m scout inspect <MINT> [--out memo.md]
  python -m scout brief [--out brief.md]
  python -m scout serve [--port 8787]
"""
from __future__ import annotations

import argparse
import sys

from .coingecko import CoinGecko
from .report import daily_brief, memo, pool_line
from .scoring import Pool, score_pool
from .solana import check_mint


def _pools(cg: CoinGecko, source: str, limit: int) -> list[Pool]:
    pools: list[Pool] = []
    seen: set[str] = set()
    fetchers = []
    if source in ("trending", "both"):
        fetchers.append(cg.trending_pools)
    if source in ("new", "both"):
        fetchers.append(cg.new_pools)
    for fetch_fn in fetchers:
        result = fetch_fn()
        if not result.ok:
            print(f"warning: {result.endpoint} failed ({result.error})", file=sys.stderr)
            continue
        for item in (result.data or {}).get("data", []):
            pool = Pool.from_api(item)
            if pool.address and pool.address not in seen:
                seen.add(pool.address)
                pools.append(pool)
    return pools[:limit]


def cmd_scout(args) -> int:
    cg = CoinGecko()
    pools = _pools(cg, args.source, args.limit)
    verdicts = []
    for pool in pools:
        renounced = None
        if args.check_mints and pool.base_mint:
            check = check_mint(pool.base_mint)
            renounced = check.renounced if check.ok else None
        verdicts.append(score_pool(pool, renounced))
    verdicts.sort(key=lambda v: v.score, reverse=True)
    print(f"LongTail Scout · CoinGecko {cg.mode} · {len(verdicts)} Solana pools screened")
    print("Data by CoinGecko API\n")
    for v in verdicts:
        print(pool_line(v))
        for flag in v.flags[:2]:
            print(f"      (!) {flag}")
    return 0


def cmd_inspect(args) -> int:
    cg = CoinGecko()
    mint = args.mint.strip()
    pools_fetch = cg.token_pools(mint)
    pool = None
    if pools_fetch.ok:
        items = (pools_fetch.data or {}).get("data", [])
        candidates = [Pool.from_api(i) for i in items]
        candidates = [c for c in candidates if c.base_mint == mint] or candidates
        if candidates:
            pool = max(candidates, key=lambda c: c.liquidity_usd)
    if pool is None:
        # Fall back to scanning trending/new pools for this mint.
        for candidate in _pools(cg, "both", 40):
            if candidate.base_mint == mint:
                pool = candidate
                break
    if pool is None:
        print(f"No Solana pool found for mint {mint} via CoinGecko "
              f"(token/pools: {'ok' if pools_fetch.ok else pools_fetch.error}). "
              "With an Analyst key this lookup covers the full long tail.", file=sys.stderr)
        return 1
    cg.token_info(mint)      # provenance-recorded; key-gated on public tier
    cg.top_holders(mint)     # Analyst tier; degrades gracefully
    check = check_mint(mint)
    verdict = score_pool(pool, check.renounced if check.ok else None)
    text = memo(verdict, check, cg)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"memo written to {args.out} — {verdict.grade} {verdict.score}/100")
    else:
        print(text)
    return 0


def cmd_brief(args) -> int:
    cg = CoinGecko()
    sol = cg.sol_price()
    sol_usd = None
    if sol.ok:
        sol_usd = ((sol.data or {}).get("solana") or {}).get("usd")
    pools = _pools(cg, "both", args.limit)
    verdicts = sorted((score_pool(p) for p in pools), key=lambda v: v.score, reverse=True)
    text = daily_brief(verdicts, cg, sol_usd)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"brief written to {args.out} ({len(verdicts)} pools)")
    else:
        print(text)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="scout", description="Solana long-tail due-diligence agent (CoinGecko data)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scout", help="screen trending/new Solana pools")
    p.add_argument("--source", choices=["trending", "new", "both"], default="both")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--check-mints", action="store_true",
                   help="also verify mint/freeze authority on Solana RPC (slower, stronger)")
    p.set_defaults(fn=cmd_scout)

    p = sub.add_parser("inspect", help="full due-diligence memo for one mint")
    p.add_argument("mint")
    p.add_argument("--out")
    p.set_defaults(fn=cmd_inspect)

    p = sub.add_parser("brief", help="daily markdown brief")
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_brief)

    p = sub.add_parser("serve", help="local web dashboard")
    p.add_argument("--port", type=int, default=8787)
    p.set_defaults(fn=lambda a: __import__("scout.web", fromlist=["serve"]).serve(a.port) or 0)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
