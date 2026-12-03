"""Feature pool liquidity: ví dụ tính tay trên pool giả (chỉ dùng trong test)."""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest
import yaml

from memecoin.amm.constant_product import price_change_for_quote_in
from memecoin.features.liquidity import liquidity_features, price_impact_buy, quote_usd_price
from memecoin.features.reserves import v2_quote_reserves

TH = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "thresholds.yaml").read_text(encoding="utf-8"))
CUTOFF = "2026-06-10"
TOKEN, QUOTE = "0xmeme", "0xweth"
UNIT = 10**18


def event(time: str, kind: str, token_units: float = 0, quote_units: float = 0, index: int = 0,
          token0: str = TOKEN) -> dict:
    """Một log V2; với `sync` thì hai số là dự trữ token và dự trữ quote (đơn vị nguyên, 18 chữ số thập phân)."""
    token_raw, quote_raw = int(token_units * UNIT), int(quote_units * UNIT)
    r0, r1 = (token_raw, quote_raw) if token0 == TOKEN else (quote_raw, token_raw)
    return {"block_ts": str(int(pd.Timestamp(time).timestamp())), "event_index": str(index), "type": kind,
            "reserve0_raw": str(r0) if kind == "sync" else "", "reserve1_raw": str(r1) if kind == "sync" else "",
            "token0_address": token0}


# Pool mỏng: 1.000.000 MEME và 0,04 quote; quote giá 2.500 USD → mỗi phía 100 USD.
THIN = pd.DataFrame([
    event("2026-06-03T10:00:00+00:00", "sync", 2_000_000, 0.02), event("2026-06-03T10:00:00+00:00", "mint", index=1),
    event("2026-06-09T00:00:00+00:00", "burn", index=0), event("2026-06-09T00:00:00+00:00", "sync", 1_000_000, 0.04, index=1),
    event("2026-06-11T00:00:00+00:00", "sync", 5, 9, index=0),   # sau cutoff
])
LP = {"lp_status": "reconstructed", "sanity_status": "pass", "burn_share": "0.0", "creator_share": "0.9",
      "top_holder_share": "0.9", "lp_burned_over_minted": "0.5"}


def features(events: pd.DataFrame | None, lp: dict | None = LP, quote_usd: float = 2500.0) -> dict:
    """Đường đi của pool V2 trong script: log `Sync` → chuỗi dự trữ quote → feature."""
    reserves = None if events is None else v2_quote_reserves(events, TOKEN, 18)
    return liquidity_features(reserves, CUTOFF, TH, quote_usd=quote_usd, volume_usd_window=1000.0,
                              events=events, lp_row=lp)


def test_ca_dương_tính_pool_mỏng_tính_tay() -> None:
    f = features(THIN)
    assert f["lq_available"] == 1
    assert f["lq_liquidity_usd"] == pytest.approx(200.0)
    assert f["lq_price_impact_buy"] == pytest.approx(3.0)          # mua 100 USD vào phía 100 USD: giá ×4
    assert f["lq_turnover_7d"] == pytest.approx(5.0)
    assert f["lq_reserve_quote_change"] == pytest.approx(0.04 / 0.02 - 1)
    assert f["lq_n_burn_events_7d"] == 1 and f["lq_n_mint_events_7d"] == 0   # mint 03/06 nằm ngoài cửa sổ 04..10
    assert f["lq_lp_creator_share"] == pytest.approx(0.9) and f["lq_lp_removed_over_minted"] == pytest.approx(0.5)
    assert f["max_input_ts"] == pd.Timestamp("2026-06-09T00:00:00+00:00")


def test_ca_âm_tính_pool_sâu() -> None:
    deep = pd.DataFrame([event("2026-06-03T10:00:00+00:00", "sync", 1_000_000, 400)])
    f = features(deep)                                              # mỗi phía 400 × 2.500 = 1.000.000 USD
    assert f["lq_price_impact_buy"] == pytest.approx((1 + 100 / 1_000_000) ** 2 - 1)
    assert f["lq_price_impact_buy"] < 0.001 and f["lq_n_burn_events_7d"] == 0
    assert f["lq_reserve_quote_change"] == pytest.approx(0.0)       # dự trữ không đổi từ 07/06


def test_token_là_token1_vẫn_đọc_đúng_phía() -> None:
    flipped = pd.DataFrame([event("2026-06-03T10:00:00+00:00", "sync", 1_000_000, 0.04, token0=QUOTE)])
    assert features(flipped)["lq_liquidity_usd"] == pytest.approx(200.0)


def test_không_có_dữ_liệu_dự_trữ_thì_cả_nhóm_để_trống() -> None:
    for events in (None, THIN.iloc[0:0], THIN[THIN["type"] != "sync"]):
        f = features(events)
        assert f["lq_available"] == 0 and math.isnan(f["lq_liquidity_usd"]) and math.isnan(f["lq_price_impact_buy"])


def test_pool_không_phải_v2_chỉ_có_chuỗi_dự_trữ() -> None:
    """V3/V4/PumpSwap: không có log Mint/Burn và LP nên các cột đó để trống, phần còn lại vẫn tính."""
    reserves = pd.DataFrame({"block_ts": [int(pd.Timestamp("2026-06-05", tz="UTC").timestamp()),
                                          int(pd.Timestamp("2026-06-10T12:00", tz="UTC").timestamp())],
                             "seq": [0, 0], "reserve_quote": [0.02, 0.04]})
    f = liquidity_features(reserves, CUTOFF, TH, quote_usd=2500.0, volume_usd_window=1000.0)
    assert f["lq_liquidity_usd"] == pytest.approx(200.0) and f["lq_reserve_quote_change"] == pytest.approx(1.0)
    assert math.isnan(f["lq_n_burn_events_7d"]) and math.isnan(f["lq_lp_burned_share"])


def test_thiếu_giá_hoặc_lp_không_đạt_thì_chỉ_để_trống_phần_đó() -> None:
    f = features(THIN, quote_usd=float("nan"))
    assert math.isnan(f["lq_liquidity_usd"]) and math.isnan(f["lq_price_impact_buy"])
    assert f["lq_reserve_quote_change"] == pytest.approx(1.0)       # không cần giá USD
    assert math.isnan(features(THIN, lp=dict(LP, sanity_status="fail"))["lq_lp_creator_share"])
    assert math.isnan(features(THIN, lp=None)["lq_lp_burned_share"])


def test_sự_kiện_sau_cutoff_không_đổi_kết_quả() -> None:
    assert features(THIN) == features(THIN.iloc[:-1])


def test_pool_bị_rút_sạch_quote_thì_thanh_khoản_gần_0() -> None:
    drained = pd.concat([THIN.iloc[:-1], pd.DataFrame([event("2026-06-10T20:00:00+00:00", "sync", 1_000_000, 1e-18, index=2)])])
    f = features(drained)
    assert f["lq_liquidity_usd"] < 1e-10 and f["lq_reserve_quote_change"] == pytest.approx(-1.0)
    assert f["lq_price_impact_buy"] > 1e20                         # gần như vô hạn, không lỗi chia 0


def test_giá_usd_của_quote_suy_từ_swap_cuối_mỗi_giờ() -> None:
    swaps = pd.DataFrame([
        {"block_time": "2026-06-10T10:05:00+00:00", "amount_token": "1000", "amount_quote": "1"},     # bị swap sau thay
        {"block_time": "2026-06-10T10:50:00+00:00", "amount_token": "1000", "amount_quote": "2"},     # giá 0,002 quote
        {"block_time": "2026-06-10T11:30:00+00:00", "amount_token": "500", "amount_quote": "1"},      # giá 0,002 quote
        {"block_time": "2026-06-11T09:00:00+00:00", "amount_token": "1", "amount_quote": "99"},       # sau cutoff
    ])
    hourly = pd.DataFrame({"ts": ["2026-06-10T10:00:00+00:00", "2026-06-10T11:00:00+00:00", "2026-06-11T09:00:00+00:00"],
                           "close": [5.0, 5.2, 1.0]})
    # giờ 10: 5,0 / 0,002 = 2.500; giờ 11: 5,2 / 0,002 = 2.600 → trung vị 2.550
    assert quote_usd_price(swaps, hourly, CUTOFF, 7) == pytest.approx(2550.0)
    assert math.isnan(quote_usd_price(None, hourly, CUTOFF, 7))
    assert math.isnan(quote_usd_price(swaps, hourly.iloc[0:0], CUTOFF, 7))


def test_công_thức_price_impact_trùng_module_amm() -> None:
    for quote_side, token_reserve in ((100.0, 1e6), (1e6, 3e9), (2500.0, 50.0)):
        assert price_impact_buy(quote_side, 100.0) == pytest.approx(price_change_for_quote_in(quote_side, token_reserve, 100.0))
