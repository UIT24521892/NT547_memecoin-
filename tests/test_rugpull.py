"""Test quy tắc rug pull (nến ngày)."""
import pandas as pd
import pytest

from memecoin.indicators import rugpull

TH = {"return_pct_lt": -99, "window_days": 3, "later_volume_max_ratio": 0.01,
      "volume_reference": "drop_day", "missing_candle_is_zero_volume": False}
TH_ZERO = {**TH, "missing_candle_is_zero_volume": True}


def candles(rows, start="2026-07-01", skip=()):
    ts = pd.date_range(start, periods=len(rows), freq="D", tz="UTC")
    df = pd.DataFrame({"ts": ts, "close": [r[0] for r in rows], "volume_usd": [r[1] for r in rows]})
    return df.drop(index=list(skip)).reset_index(drop=True)


def test_positive_drop_99_9_percent_then_dead_volume():
    df = candles([(1.0, 1e5), (0.0005, 80_000), (0.0004, 100), (0.0004, 0)])
    ev = rugpull.detect_rug_pulls(df, TH)
    assert list(ev["status"]) == ["confirmed"] and str(ev["day"].iloc[0].date()) == "2026-07-02"


def test_negative_drop_only_80_percent():
    df = candles([(1.0, 1e5), (0.2, 80_000), (0.2, 10), (0.2, 10)])
    assert rugpull.detect_rug_pulls(df, TH).empty


def test_negative_price_crash_but_volume_stays_high():
    df = candles([(1.0, 1e5), (0.001, 80_000), (0.001, 40_000), (0.001, 30_000)])
    assert rugpull.detect_rug_pulls(df, TH).empty


def test_exactly_minus_99_is_not_enough():
    df = candles([(1.0, 1e5), (0.01, 80_000), (0.01, 1), (0.01, 1)])
    assert rugpull.detect_rug_pulls(df, TH).empty  # -99% không < -99%


def test_window_only_two_following_days():
    # ngày thứ 3 sau ngày sập volume cao vẫn không ảnh hưởng (window_days = 3)
    df = candles([(1.0, 1e5), (0.001, 80_000), (0.001, 5), (0.001, 5), (0.5, 9e9)])
    assert list(rugpull.detect_rug_pulls(df, TH)["status"]) == ["confirmed"]


def test_missing_later_candle_is_not_zero_volume():
    df = candles([(1.0, 1e5), (0.001, 80_000), (0.001, 5), (0.001, 5)], skip=[3])
    ev = rugpull.detect_rug_pulls(df, TH)
    assert list(ev["status"]) == ["unconfirmed_missing"] and ev["missing_days"].iloc[0] == 1


def test_missing_prev_day_candle_skips_event():
    df = candles([(1.0, 1e5), (0.001, 80_000), (0.001, 5), (0.001, 5)], skip=[0])
    assert rugpull.detect_rug_pulls(df, TH).empty


def test_window_wrapper_leakage_and_range():
    base = [(1.0, 1e5)] * 3  # 07-01..07-03; cutoff = 07-03
    crash_in = candles(base + [(0.001, 8e4), (0.001, 1), (0.001, 1)])  # sập 07-04
    ev = rugpull.rug_pull_in_window(crash_in, "2026-07-03", 30, TH)
    assert list(ev["status"]) == ["confirmed"]
    # sập trước/tại cutoff không tính vào nhãn
    assert rugpull.rug_pull_in_window(crash_in, "2026-07-04", 30, TH).empty
    # dữ liệu sau cutoff + H không được dùng: sập ngày 07-04 với H = 1 -> cửa sổ chỉ có 07-04
    ev1 = rugpull.rug_pull_in_window(crash_in, "2026-07-03", 1, TH)
    assert list(ev1["status"]) == ["unconfirmed_missing"]
    changed = crash_in.copy(); changed.loc[5, "volume_usd"] = 9e9  # chỉ đổi ngày 07-06 (ngoài H=1)
    assert rugpull.rug_pull_in_window(changed, "2026-07-03", 1, TH).equals(ev1)


def test_missing_candle_zero_volume_branch_confirms():
    df = candles([(1.0, 1e5), (0.001, 80_000), (0.001, 5), (0.001, 5)], skip=[3])
    ev = rugpull.detect_rug_pulls(df, TH_ZERO)
    assert list(ev["status"]) == ["confirmed"]
    # không còn nến nào sau ngày sập: cũng confirmed khi coi thiếu = 0, unconfirmed khi không
    df2 = candles([(1.0, 1e5), (0.001, 80_000)])
    assert list(rugpull.detect_rug_pulls(df2, TH_ZERO)["status"]) == ["confirmed"]
    assert list(rugpull.detect_rug_pulls(df2, TH)["status"]) == ["unconfirmed_missing"]


def test_zero_volume_mode_does_not_count_days_beyond_observed_window():
    df = candles([(1.0, 1e5), (0.001, 80_000)])  # 07-02 sập, dữ liệu dừng; H kết thúc đúng 07-02
    ev = rugpull.rug_pull_in_window(df, "2026-07-01", 1, TH_ZERO)
    assert list(ev["status"]) == ["unconfirmed_missing"]


def test_unsupported_volume_reference_raises():
    df = candles([(1.0, 1e5), (0.001, 80_000), (0.001, 5), (0.001, 5)])
    with pytest.raises(ValueError):
        rugpull.detect_rug_pulls(df, {**TH, "volume_reference": "pre_drop_mean"})


def test_token_label_only_confirmed_counts():
    confirmed = rugpull.detect_rug_pulls(candles([(1.0, 1e5), (0.001, 80_000), (0.001, 5), (0.001, 5)]), TH)
    unconf = rugpull.detect_rug_pulls(candles([(1.0, 1e5), (0.001, 80_000)]), TH)
    assert rugpull.token_rug_label(confirmed) and not rugpull.token_rug_unconfirmed(confirmed)
    assert not rugpull.token_rug_label(unconf) and rugpull.token_rug_unconfirmed(unconf)
    assert not rugpull.token_rug_label(rugpull.detect_rug_pulls(candles([(1.0, 1e5)] * 3), TH))


def test_naive_cutoff_treated_as_utc():
    df = candles([(1.0, 1e5)] * 3 + [(0.001, 8e4), (0.001, 1), (0.001, 1)])
    a = rugpull.rug_pull_in_window(df, pd.Timestamp("2026-07-03"), 30, TH)
    assert a.equals(rugpull.rug_pull_in_window(df, "2026-07-03", 30, TH)) and len(a) == 1
