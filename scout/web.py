"""Zero-dependency web dashboard (stdlib http.server).

Renders the live screen as cards with score bars and risk flags.
Data by CoinGecko API, attributed in the footer per their brand guide.
"""
from __future__ import annotations

import html
from http.server import BaseHTTPRequestHandler, HTTPServer

from .cli import _pools
from .coingecko import CoinGecko
from .scoring import money, score_pool

COLORS = {"PASS": "#16a34a", "WATCH": "#d97706", "AVOID": "#dc2626"}


def render() -> str:
    cg = CoinGecko()
    pools = _pools(cg, "both", 24)
    verdicts = sorted((score_pool(p) for p in pools), key=lambda v: v.score, reverse=True)
    sol = cg.sol_price()
    sol_usd = ((sol.data or {}).get("solana") or {}).get("usd") if sol.ok else None
    cards = []
    for v in verdicts:
        p = v.pool
        flags = "".join(f"<li>⚠ {html.escape(f)}</li>" for f in v.flags[:3])
        reasons = "".join(f"<li>✓ {html.escape(r)}</li>" for r in v.reasons[:2])
        cards.append(f"""
        <article class="card">
          <header><h2>{html.escape(p.symbol)}</h2>
            <span class="grade" style="background:{COLORS[v.grade]}">{v.grade} {v.score}</span></header>
          <div class="bar"><i style="width:{v.score}%;background:{COLORS[v.grade]}"></i></div>
          <p class="meta">{html.escape(p.name)} · {html.escape(p.dex or 'dex ?')}</p>
          <dl>
            <div><dt>Liquidity</dt><dd>{money(p.liquidity_usd)}</dd></div>
            <div><dt>Vol 24h</dt><dd>{money(p.volume_24h)}</dd></div>
            <div><dt>FDV</dt><dd>{money(p.fdv_usd)}</dd></div>
            <div><dt>24h</dt><dd>{p.change_24h:+.1f}%</dd></div>
          </dl>
          <ul>{reasons}{flags}</ul>
          <code>{html.escape(p.base_mint[:16])}…</code>
        </article>""")
    sol_line = f"SOL ${sol_usd:,.2f} · " if sol_usd else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>LongTail Scout — Solana pool due diligence</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
 body{{font-family:system-ui,sans-serif;background:#0b1220;color:#e5e7eb;margin:0;padding:24px}}
 h1{{margin:0 0 4px}} .sub{{color:#94a3b8;margin-bottom:20px}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px}}
 .card{{background:#111a2e;border:1px solid #1e293b;border-radius:14px;padding:16px}}
 .card header{{display:flex;justify-content:space-between;align-items:center}}
 .card h2{{margin:0;font-size:20px}} .grade{{color:#fff;padding:2px 10px;border-radius:999px;font-weight:700}}
 .bar{{height:8px;background:#1e293b;border-radius:99px;margin:10px 0}} .bar i{{display:block;height:100%;border-radius:99px}}
 .meta{{color:#94a3b8;margin:4px 0}} dl{{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:10px 0}}
 dt{{color:#94a3b8;font-size:12px}} dd{{margin:0;font-weight:600}}
 ul{{margin:8px 0;padding-left:18px;color:#cbd5e1;font-size:14px}} code{{color:#64748b;font-size:12px}}
 footer{{color:#64748b;margin-top:24px;font-size:13px}}
</style></head><body>
<h1>🦎 LongTail Scout</h1>
<p class="sub">{sol_line}{len(verdicts)} Solana pools screened · CoinGecko {cg.mode} ·
every score explains itself · screening aid, not financial advice</p>
<div class="grid">{''.join(cards)}</div>
<footer>Data by <a href="https://www.coingecko.com/en/api" style="color:#94a3b8">CoinGecko API</a> ·
mint/freeze authority verified via Solana RPC in <code>inspect</code> mode</footer>
</body></html>"""


def serve(port: int = 8787) -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            body = render().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # keep console clean
            pass

    print(f"LongTail Scout dashboard → http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
