"""Test IND-2 LPI: pha 1 (nến ngày), pha 2 (swap), as-of."""
import pandas as pd
import pytest

from memecoin.indicators import lpi

SCREEN = {"prev_volume_zero": "as_infinite", "return_pct_gt": 100, "volume_change_pct_le": 20, "low_volume_usd_lt": 1000}
VERIFY = {"min_buy_ratio": 0.90, "comparison": ">=", "max_unique_traders": 10}


def candles(rows, start="2026-07-01"):
    ts = pd.date_range(start, periods=len(rows), freq="D", tz="UTC")
    return pd.DataFrame({"ts": ts, "close": [r[0] for r in rows], "volume_usd": [r[1] for r in rows]})


def flagged_days(df, th=SCREEN):
    return list(lpi.lpi_candidates(df, th)["day"].dt.strftime("%Y-%m-%d"))


def test_phase1_positive_price_doubles_with_flat_volume():
    df = candles([(1.0, 50_000), (2.5, 55_000)])  # +150%, volume +10%
    assert flagged_days(df) == ["2026-07-02"]


def test_phase1_positive_low_absolute_volume_even_if_volume_jumps():
    df = candles([(1.0, 100), (3.0, 900)])  # volume +800% nhưng < $1.000
    assert flagged_days(df) == ["2026-07-02"]


def test_phase1_negative_price_up_with_big_volume():
    df = candles([(1.0, 50_000), (3.0, 500_000)])  # volume +900%, không thấp
    assert flagged_days(df) == []


def test_phase1_negative_price_up_exactly_100_percent_is_not_enough():
    df = candles([(1.0, 50_000), (2.0, 50_000)])  # đúng +100%, ngưỡng là ">"
    assert flagged_days(df) == []


def test_phase1_negative_small_move():
    assert flagged_days(candles([(1.0, 500), (1.3, 400)])) == []


def test_phase1_missing_previous_candle_is_not_zero_and_not_flagged():
    df = candles([(1.0, 50_000), (5.0, 60_000)])
    df.loc[1, "ts"] += pd.Timedelta(days=1)  # thiếu nến ngày giữa
    assert flagged_days(df) == []
    assert lpi.missed_by_gap(df, SCREEN) == 1


def test_phase1_prev_volume_zero_counts_as_infinite_growth():
    df = candles([(1.0, 0.0), (3.0, 5_000)])  # volume hôm trước 0, hôm nay 5.000: không thấp
    assert flagged_days(df) == []


def test_phase1_prev_volume_zero_low_volume_branch_and_skip_mode():
    df = candles([(1.0, 0.0), (3.0, 500)])  # volume hôm nay < $1.000
    assert flagged_days(df) == ["2026-07-02"]  # as_infinite: nhánh low_volume vẫn bắt
    assert flagged_days(df, {**SCREEN, "prev_volume_zero": "skip"}) == []
    with pytest.raises(ValueError):
        flagged_days(df, {**SCREEN, "prev_volume_zero": "zero"})


def test_volume_unit_usd_requires_full_amount_usd():
    df = swaps(3, 95, 5)
    with pytest.raises(ValueError):
        lpi.daily_swap_stats(df, "usd")  # thiếu cột amount_usd
    df["amount_usd"] = 2.0
    st = lpi.daily_swap_stats(df, "usd")
    assert st["buy_ratio"].iloc[0] == pytest.approx(0.95)
    df.loc[0, "amount_usd"] = None
    with pytest.raises(ValueError):
        lpi.daily_swap_stats(df, "usd")
    with pytest.raises(ValueError):
        lpi.daily_swap_stats(swaps(3, 1, 1), "eur")


def test_asof_accepts_naive_cutoff_as_utc():
    df = candles([(1.0, 50_000)] * 5 + [(9.0, 50_000)])
    assert lpi.lpi_asof(df, pd.Timestamp("2026-07-06"), SCREEN).equals(lpi.lpi_asof(df, "2026-07-06", SCREEN))
    assert len(lpi.lpi_asof(df, pd.Timestamp("2026-07-06 00:00:00"), SCREEN)) == 1


def swaps(n_traders, buys, sells, day="2026-07-04"):
    rows = []
    for i in range(buys):
        rows.append({"block_time": f"{day}T10:00:00+00:00", "trader": f"t{i % n_traders}", "side": "buy", "amount_quote": 1.0})
    for i in range(sells):
        rows.append({"block_time": f"{day}T11:00:00+00:00", "trader": f"t{i % n_traders}", "side": "sell", "amount_quote": 1.0})
    return pd.DataFrame(rows)


def verify(df):
    return bool(lpi.verify_days(lpi.daily_swap_stats(df), VERIFY)["confirmed"].iloc[0])


def test_phase2_positive_all_buys_few_traders():
    assert verify(swaps(3, 95, 5))  # 95% mua, 3 trader


def test_phase2_boundary_ratio_exactly_90_passes_with_ge():
    assert verify(swaps(5, 90, 10))


def test_phase2_negative_balanced_flow():
    assert not verify(swaps(3, 50, 50))


def test_phase2_negative_many_traders():
    assert not verify(swaps(30, 95, 5))  # 30 địa chỉ > 10


def test_phase2_unix_seconds_block_time_supported():
    df = swaps(2, 10, 0)
    df["block_time"] = int(pd.Timestamp("2026-07-04T10:00:00Z").timestamp())
    assert verify(df)


def test_verifiable_days_rules():
    days = pd.Series(pd.to_datetime(["2026-06-30", "2026-07-01", "2026-07-03", "2026-07-05"], utc=True))
    start, cut = pd.Timestamp("2026-07-01", tz="UTC"), pd.Timestamp("2026-07-04", tz="UTC")
    assert list(lpi.verifiable_days(days, start, cut, False)) == [False, True, True, False]
    assert not lpi.verifiable_days(days, start, cut, True).any()  # partial, không rõ covered_from
    assert list(lpi.verifiable_days(days, start, cut, True, pd.Timestamp("2026-07-01T05:00Z"))) == [False, False, True, False]


def test_asof_no_leakage_future_spike_ignored():
    base = [(1.0, 50_000)] * 5
    df = candles(base + [(9.0, 50_000)])  # ngày 6 = 2026-07-06 tăng mạnh
    assert flagged_days(df) == ["2026-07-06"]
    out = lpi.lpi_asof(df, "2026-07-05", SCREEN)
    assert out.empty
    out2 = lpi.lpi_asof(df, "2026-07-06", SCREEN)
    assert (out2["day"] <= pd.Timestamp("2026-07-06", tz="UTC")).all() and len(out2) == 1
    # đổi dữ liệu sau cutoff không đổi kết quả
    df2 = df.copy(); df2.loc[5, "close"] = 1.0
    assert lpi.lpi_asof(df, "2026-07-05", SCREEN).equals(lpi.lpi_asof(df2, "2026-07-05", SCREEN))
