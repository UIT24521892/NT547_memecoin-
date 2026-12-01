"""Test IND-1 wash trading trên dữ liệu giả nhỏ (dữ liệu giả chỉ nằm trong tests/)."""
from __future__ import annotations

import pandas as pd
import pytest

from memecoin.indicators import wash_trading as wt

TH = {
    "screening": {"volume_change_pct_gt": 500, "abs_return_pct_lt": 5.0, "prev_volume_zero": "as_infinite"},
    "zero_risk": {"max_imbalance_pct": 2, "unit": "quote"},
    "circular_volume": {"min_share_pct": 99, "comparison": ">="},
    "coordinated_network": {"min_days": 2},
    "artifact_only_filters": {"max_unique_makers_per_day": 50, "enabled": False},
}
P = "pool1"


def candles(rows: list[tuple[str, float, float]], pool: str = P) -> pd.DataFrame:
    """rows: (ngày, close, volume)."""
    return pd.DataFrame({
        "pool_address": pool, "ts": [f"{d}T00:00:00+00:00" for d, _, _ in rows],
        "close": [c for _, c, _ in rows], "volume_usd": [v for _, _, v in rows],
    })


def swap(day: str, trader: str, side: str, amt: float, hour: int = 10, pool: str = P) -> dict:
    return {"pool_address": pool, "block_time": f"{day}T{hour:02d}:00:00+00:00",
            "trader": trader, "side": side, "amount_quote": amt}


# ------------------------------------------------------------ pha 1
def test_screen_positive() -> None:
    d = wt.screen_daily(candles([("2026-06-01", 1.0, 100), ("2026-06-02", 1.02, 700)]), TH)
    r = d.iloc[1]
    assert r["flagged"] and r["volume_change_pct"] == pytest.approx(600)


def test_screen_negative_price_moves() -> None:
    d = wt.screen_daily(candles([("2026-06-01", 1.0, 100), ("2026-06-02", 1.10, 700)]), TH)
    assert not d.iloc[1]["flagged"]


def test_screen_boundary_volume_exactly_500_not_flagged() -> None:
    d = wt.screen_daily(candles([("2026-06-01", 1.0, 100), ("2026-06-02", 1.0, 600)]), TH)
    assert not d.iloc[1]["flagged"]


def test_screen_missing_previous_day_is_not_zero_volume() -> None:
    d = wt.screen_daily(candles([("2026-06-01", 1.0, 100), ("2026-06-03", 1.0, 900)]), TH)
    assert pd.isna(d.iloc[1]["volume_change_pct"]) and not d.iloc[1]["flagged"]


def test_screen_zero_prev_volume_modes() -> None:
    rows = [("2026-06-01", 1.0, 0), ("2026-06-02", 1.0, 50)]
    skip = {**TH, "screening": {**TH["screening"], "prev_volume_zero": "skip"}}
    assert not wt.screen_daily(candles(rows), skip).iloc[1]["flagged"]
    assert wt.screen_daily(candles(rows), TH).iloc[1]["flagged"]
    bad = {**TH, "screening": {**TH["screening"], "prev_volume_zero": "zero"}}
    with pytest.raises(ValueError):
        wt.screen_daily(candles(rows), bad)


def test_screen_zero_volume_both_days_not_flagged() -> None:
    d = wt.screen_daily(candles([("2026-06-01", 1.0, 0), ("2026-06-02", 1.0, 0)]), TH)
    assert not d.iloc[1]["flagged"]


# ------------------------------------------------------------ zero-risk
def md_of(swaps: list[dict]) -> pd.DataFrame:
    return wt.maker_daily(pd.DataFrame(swaps), "quote")


def test_zero_risk_positive() -> None:
    md = md_of([swap("2026-06-02", "A", "buy", 10), swap("2026-06-02", "A", "sell", 10.1)])
    assert list(wt.zero_risk_makers(md, TH)["maker"]) == ["A"]


def test_zero_risk_negative_imbalanced() -> None:
    md = md_of([swap("2026-06-02", "A", "buy", 10), swap("2026-06-02", "A", "sell", 5)])
    assert wt.zero_risk_makers(md, TH).empty


def test_zero_risk_only_buys_excluded() -> None:
    md = md_of([swap("2026-06-02", "A", "buy", 10)])
    assert wt.zero_risk_makers(md, TH).empty


def test_zero_risk_boundary_exactly_2_pct_included() -> None:
    # |51-49|/(100)*100 = 2 đúng ngưỡng: lấy (<=)
    md = md_of([swap("2026-06-02", "A", "buy", 51), swap("2026-06-02", "A", "sell", 49)])
    assert len(wt.zero_risk_makers(md, TH)) == 1
    md2 = md_of([swap("2026-06-02", "A", "buy", 51.1), swap("2026-06-02", "A", "sell", 48.9)])
    assert wt.zero_risk_makers(md2, TH).empty


# ------------------------------------------------------------ circular
def test_circular_positive_and_share() -> None:
    md = md_of([swap("2026-06-02", "A", "buy", 50), swap("2026-06-02", "A", "sell", 40),
                swap("2026-06-02", "B", "buy", 1), swap("2026-06-02", "B", "sell", 1)])
    c = wt.circular_days(md, TH).iloc[0]
    assert c["is_circular"] and c["circular_share_pct"] == pytest.approx(100)


def test_circular_negative_one_sided_maker_dilutes() -> None:
    md = md_of([swap("2026-06-02", "A", "buy", 50), swap("2026-06-02", "A", "sell", 40),
                swap("2026-06-02", "C", "buy", 5)])  # C chỉ mua
    c = wt.circular_days(md, TH).iloc[0]
    assert not c["is_circular"] and c["circular_share_pct"] == pytest.approx(90 / 95 * 100)


def test_circular_boundary_comparison_modes() -> None:
    # share đúng 99%: ">=" lấy, ">" không lấy
    md = md_of([swap("2026-06-02", "A", "buy", 49.5), swap("2026-06-02", "A", "sell", 49.5),
                swap("2026-06-02", "C", "buy", 1)])
    assert wt.circular_days(md, TH).iloc[0]["is_circular"]
    th2 = {**TH, "circular_volume": {"min_share_pct": 99, "comparison": ">"}}
    assert not wt.circular_days(md, th2).iloc[0]["is_circular"]


def test_circular_zero_volume_day_not_flagged() -> None:
    md = md_of([swap("2026-06-02", "A", "buy", 0), swap("2026-06-02", "A", "sell", 0)])
    assert not wt.circular_days(md, TH).iloc[0]["is_circular"]


# ------------------------------------------------------------ coordinated
def two_day_swaps() -> list[dict]:
    return [swap("2026-06-02", "A", "buy", 10), swap("2026-06-02", "X", "buy", 3),
            swap("2026-06-03", "A", "sell", 7), swap("2026-06-03", "Y", "buy", 2)]


def days_df(*days: str) -> pd.DataFrame:
    return pd.DataFrame({"pool_address": P, "day": pd.to_datetime(list(days), utc=True)})


def test_coordinated_positive_maker_in_all_days() -> None:
    md = md_of(two_day_swaps())
    co = wt.coordinated_makers(md, days_df("2026-06-02", "2026-06-03"), TH)
    assert list(co["maker"]) == ["A"]


def test_coordinated_negative_single_day() -> None:
    md = md_of(two_day_swaps())
    assert wt.coordinated_makers(md, days_df("2026-06-02"), TH).empty


def test_coordinated_negative_no_common_maker() -> None:
    md = md_of([swap("2026-06-02", "X", "buy", 3), swap("2026-06-03", "Y", "buy", 2)])
    assert wt.coordinated_makers(md, days_df("2026-06-02", "2026-06-03"), TH).empty


# ------------------------------------------------------------ pipeline
def test_pipeline_event_and_unverifiable_day() -> None:
    ohlcv = candles([("2026-06-01", 1.0, 100), ("2026-06-02", 1.0, 900),
                     ("2026-06-03", 1.0, 100), ("2026-06-04", 1.0, 900)])
    swaps = pd.DataFrame([swap("2026-06-02", "A", "buy", 10), swap("2026-06-02", "A", "sell", 10)])
    ver = days_df("2026-06-02")  # 06-04 gắn cờ nhưng không có swap -> không xác minh được
    res = wt.run_pipeline(ohlcv, swaps, ver, TH)
    assert len(res["flagged"]) == 2 and res["flagged"]["verifiable"].sum() == 1
    ev = res["events"]
    assert len(ev) == 1 and ev.iloc[0]["is_event"] and ev.iloc[0]["is_zero_risk"]


def test_pipeline_flagged_day_without_manipulation_signal() -> None:
    ohlcv = candles([("2026-06-01", 1.0, 100), ("2026-06-02", 1.0, 900)])
    swaps = pd.DataFrame([swap("2026-06-02", "A", "buy", 10), swap("2026-06-02", "B", "sell", 10)])
    res = wt.run_pipeline(ohlcv, swaps, days_df("2026-06-02"), TH)
    assert not res["events"].iloc[0]["is_event"]


def test_unit_usd_requires_full_column_and_no_silent_switch() -> None:
    s = pd.DataFrame([swap("2026-06-02", "A", "buy", 1), swap("2026-06-02", "A", "sell", 1)])
    s["amount_usd"] = [100.0, 50.0]
    assert list(wt.pick_amount(s, "usd")) == [100.0, 50.0]
    assert list(wt.pick_amount(s, "quote")) == [1.0, 1.0]
    s.loc[0, "amount_usd"] = float("nan")
    with pytest.raises(ValueError):
        wt.pick_amount(s, "usd")
    with pytest.raises(ValueError):
        wt.pick_amount(s, "eur")


def test_artifact_filter_applied_before_coordinated_makers() -> None:
    # ngày 02 có 60 maker (> 50), ngày 03 chỉ A và Y; A có mặt cả hai ngày.
    swaps = [swap("2026-06-02", f"M{i}", "buy", 1) for i in range(59)] + [swap("2026-06-02", "A", "buy", 1)]
    swaps += [swap("2026-06-03", "A", "buy", 1), swap("2026-06-03", "Y", "buy", 1)]
    sw, days = pd.DataFrame(swaps), days_df("2026-06-02", "2026-06-03")
    off = wt.verify_days(days, sw, TH)
    assert off["is_coordinated"].all()  # tắt lọc: A là maker phối hợp ở cả hai ngày
    on_th = {**TH, "artifact_only_filters": {"max_unique_makers_per_day": 50, "enabled": True}}
    on = wt.verify_days(days, sw, on_th)
    assert len(on) == 1 and not on["is_coordinated"].any()  # ngày 02 bị bỏ trước, còn 1 ngày < min_days


def test_sensitivity_runs_and_threshold_changes_result() -> None:
    ohlcv = candles([("2026-06-01", 1.0, 100), ("2026-06-02", 1.0, 500)])  # +400%
    swaps = pd.DataFrame([swap("2026-06-02", "A", "buy", 10), swap("2026-06-02", "A", "sell", 10)])
    cfg = {"wash_trading": TH, "sensitivity": {
        "wash_trading.screening.volume_change_pct_gt": [300, 500, 1000],
        "lpi.screening.return_pct_gt": [50]}}
    t = wt.sensitivity(ohlcv, swaps, days_df("2026-06-02"), cfg)
    by = t[t["param"] == "screening.volume_change_pct_gt"].set_index("value")
    assert by.loc[300, "flagged_days"] == 1 and by.loc[500, "flagged_days"] == 0
    assert not t["param"].str.startswith("lpi").any()
