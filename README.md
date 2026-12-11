# 🦎 LongTail Scout

**A due-diligence agent for Solana's long tail, grounded in CoinGecko data.**

Thousands of new Solana pools appear every day. Most are traps: thin
liquidity, wash-traded volume, a mint authority that can inflate supply, a
freeze authority that can lock you out of selling. LongTail Scout screens
trending and brand-new pools, scores each one 0–100 with **every point
explained by the figure behind it**, verifies mint/freeze authority
directly on Solana mainnet, and writes memos in which **every number
carries its source endpoint and fetch time**. No invented figures, ever.

Built for the CoinGecko × Superteam *Long Tail: AI Agents with CoinGecko
Data* track (Dec 2026).

▶️ **Watch the demo:** https://youtu.be/xzRw2NAUdQ8

![Dashboard](docs/dashboard.png)
![Terminal screen](docs/terminal.png)
![Memo](docs/memo.png)

## Quick start

```bash
git clone https://github.com/udinudin893/longtail-scout.git
cd longtail-scout
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # optional: add your CoinGecko Analyst key
```

No key? It still runs on CoinGecko's public endpoints. With an Analyst
key (`COINGECKO_API_KEY` in `.env`, loaded via your shell or
`export $(grep -v '^#' .env | xargs)`), token-info, top-holders and
arbitrary-mint pool lookups unlock across the full long tail.

```bash
# Screen trending + new Solana pools (PASS / WATCH / AVOID)
python -m scout scout --limit 20

# Same, plus on-chain mint/freeze authority verification per pool
python -m scout scout --source trending --check-mints

# Full due-diligence memo for one mint
python -m scout inspect <MINT_ADDRESS> --out memo.md

# Daily markdown brief (post it to Telegram/Discord/X)
python -m scout brief --out brief.md

# Web dashboard
python -m scout serve --port 8787   # → http://127.0.0.1:8787
```

Sample outputs from live data: [`examples/sample-memo.md`](examples/sample-memo.md),
[`examples/sample-brief.md`](examples/sample-brief.md).

## How the score works

Seven components, 100 points, all explainable (`scout/scoring.py`):

| Component | Pts | What it catches |
|---|---:|---|
| Liquidity depth (log scale) | 25 | exits that exist only on paper |
| Volume ÷ liquidity | 20 | dead pools *and* wash trading (>8×) |
| Unique traders 24h | 15 | one-wallet puppet shows |
| Buy/sell balance | 10 | distribution into hype |
| FDV ÷ liquidity | 10 | billion-dollar FDV on $3k of depth |
| Pool age | 10 | born-an-hour-ago risk |
| Momentum sanity | 10 | parabolic late-entry traps |

Plus **hard caps** hype cannot override: liquidity < $5k caps at 49,
pool younger than 1h caps at 59, a >300% day caps at 64, and a **live
mint or freeze authority caps at 39 (AVOID)**. Grades: PASS ≥ 65,
WATCH 40–64, AVOID < 40. It is a screening aid, not financial advice.

## How CoinGecko API is used

CoinGecko data is the product's core, not decoration:

- `GET /onchain/networks/solana/trending_pools` and `.../new_pools` —
  the screen itself: price, reserve (liquidity), 24h volume, FDV,
  price-change windows, buy/sell and unique-trader counts, pool age, DEX.
- `GET /onchain/networks/solana/tokens/{mint}/pools` — deepest pool for
  an arbitrary mint (Analyst key).
- `GET /onchain/networks/solana/tokens/{mint}/info` and
  `.../top_holders` — token metadata and holder concentration (Analyst
  key; recorded in provenance, degrades gracefully without one).
- `GET /simple/price` — SOL context line in the daily brief.
- Every call is logged with endpoint + UTC timestamp into the memo's
  **Provenance** section, including failures — a judge can re-run any
  figure. Data is attributed ("Data by CoinGecko API") in CLI, brief,
  memo and dashboard footer.

## How Solana is used

- The screened universe is Solana onchain pools (Raydium, Orca, Meteora,
  PumpSwap, Pump.fun…) via CoinGecko's `solana` network.
- **Mint/freeze authority is verified on Solana mainnet itself**
  (`getAccountInfo`, jsonParsed) — not trusted from a label. Renounced
  is a strength; live authority is an automatic AVOID cap. Works for
  both SPL Token and Token-2022 mints, read-only, no wallet required.
- Bring your own RPC via `SOLANA_RPC_URL`.

## Tests

```bash
python -m pytest tests -q     # or run the test functions directly
```

## Project layout

```
scout/coingecko.py   API client + provenance log (public & Analyst modes)
scout/solana.py      mint/freeze authority checks via Solana RPC
scout/scoring.py     explainable 0–100 scoring + hard caps
scout/report.py      memo & daily-brief rendering
scout/cli.py         scout / inspect / brief / serve
scout/web.py         zero-dependency dashboard (stdlib http.server)
```

## Demo video

▶️ **94-second walkthrough on YouTube: https://youtu.be/xzRw2NAUdQ8**

Also in-repo: [`docs/demo.mp4`](docs/demo.mp4).

MIT License. Data by [CoinGecko API](https://www.coingecko.com/en/api).
