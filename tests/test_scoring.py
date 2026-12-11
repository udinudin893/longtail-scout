import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scout.scoring import Pool, score_pool  # noqa: E402


def make_pool(**kw) -> Pool:
    base = dict(
        address="Pool111", name="TEST / SOL", base_mint="Mint111",
        price_usd=0.001, liquidity_usd=200_000, volume_24h=300_000,
        fdv_usd=2_000_000, change_1h=1.0, change_24h=5.0,
        buys_24h=600, sells_24h=550, buyers_24h=500, sellers_24h=450,
        created_at="2026-11-01T00:00:00Z", dex="raydium",
    )
    base.update(kw)
    return Pool(**base)


def test_healthy_pool_passes():
    v = score_pool(make_pool(), mint_renounced=True)
    assert v.grade == "PASS" and v.score >= 65


def test_thin_new_pool_avoids():
    v = score_pool(make_pool(liquidity_usd=800, volume_24h=50_000, fdv_usd=5_000_000,
                             buyers_24h=4, sellers_24h=2, change_24h=420,
                             created_at="2999-01-01T00:00:00Z"))
    assert v.grade == "AVOID"
    assert any("wash" in f for f in v.flags)


def test_live_authority_caps_score():
    v = score_pool(make_pool(), mint_renounced=False)
    assert v.score <= 39 and v.grade == "AVOID"
    assert any("authority" in f for f in v.flags)


def test_every_verdict_explains_itself():
    v = score_pool(make_pool())
    assert v.reasons or v.flags
