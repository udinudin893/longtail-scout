# Due-diligence memo — CATE / SOL

**Verdict: PASS · score 99/100** (screening aid, not financial advice)

| Figure | Value | Source |
|---|---|---|
| Price | $0.018349783 | CoinGecko onchain pool |
| Liquidity (reserve) | $1.20M | CoinGecko onchain pool |
| Volume 24h | $429.2k | CoinGecko onchain pool |
| FDV | $17.69M | CoinGecko onchain pool |
| Price change 1h / 24h | -0.1% / -7.1% | CoinGecko onchain pool |
| Buys / sells 24h | 1434 / 1275 | CoinGecko onchain pool |
| Unique buyers / sellers 24h | 497 / 591 | CoinGecko onchain pool |
| Pool created | 2026-07-26T16:32:43Z | CoinGecko onchain pool |
| Pool address | `HMzvsEEmtzHhvZNw9uwbaG85HCTmFnkbhzUx16cy7ca3` | CoinGecko onchain pool |
| Base mint | `Ai66LHZG9MCzg1WKdawwqduVAXpNDUuV8M3uyq5ppump` | CoinGecko onchain pool |
| Mint authority | renounced | Solana RPC getAccountInfo |
| Freeze authority | renounced | Solana RPC getAccountInfo |
| Token program | TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb | Solana RPC getAccountInfo |

## Why this score

- (+) liquidity $1.20M — exits are realistic
- (+) 24h volume $429.2k = 0.4x liquidity (organic range)
- (+) 1088 unique traders in 24h — broad participation
- (+) pool age 138d — survived its first week
- (+) mint + freeze authority renounced (verified via Solana RPC)
- (!) no risk flags raised

## Provenance

- `/onchain/networks/solana/tokens/Ai66LHZG9MCzg1WKdawwqduVAXpNDUuV8M3uyq5ppump/pools` @ 2026-12-11T08:41:49+00:00 — FAILED (HTTP 401)
- `/onchain/networks/solana/trending_pools` @ 2026-12-11T08:41:50+00:00 — ok
- `/onchain/networks/solana/new_pools` @ 2026-12-11T08:41:50+00:00 — FAILED (HTTP 401)
- `/onchain/networks/solana/tokens/Ai66LHZG9MCzg1WKdawwqduVAXpNDUuV8M3uyq5ppump/info` @ 2026-12-11T08:41:51+00:00 — FAILED (HTTP 401)
- `/onchain/networks/solana/tokens/Ai66LHZG9MCzg1WKdawwqduVAXpNDUuV8M3uyq5ppump/top_holders` @ 2026-12-11T08:41:51+00:00 — FAILED (HTTP 429 rate limited)

_Data by CoinGecko API (https://www.coingecko.com/en/api) · Solana RPC mainnet-beta. Generated 2026-12-11T08:42:05+00:00._
