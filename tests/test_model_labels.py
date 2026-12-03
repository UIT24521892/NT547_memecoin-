"""Nhãn kết cục (PLAN 5.2): ca dương và âm tính tay."""
import math

import pandas as pd

from memecoin.model import baselines, labels as lab

CUT = pd.Timestamp("2026-07-01", tz="UTC")


def candles(closes: dict[str, float]) -> pd.DataFrame:
    return pd.DataFrame({"ts": pd.to_datetime(list(closes), utc=True), "close": list(closes.values())})


def test_severe_crash_is_positive():
    c = candles({"2026-07-01": 1.0, "2026-07-05": 0.5, "2026-07-10": 0.15})
    drop, n = lab.window_stats(c, CUT, 30)
    assert n == 2 and abs(drop - (-0.85)) < 1e-9
    assert lab.make_label(drop, n, False, 0.80) == 1.0


def test_mild_drop_is_negative_and_boundary_is_inclusive():
    drop, n = lab.window_stats(candles({"2026-07-01": 1.0, "2026-07-05": 0.7}), CUT, 30)
    assert lab.make_label(drop, n, False, 0.80) == 0.0
    assert lab.make_label(-0.80, 3, False, 0.80) == 1.0   # đúng bằng ngưỡng: dương


def test_rug_confirmed_is_positive_even_without_80pct_drop():
    assert lab.make_label(-0.1, 5, True, 0.80) == 1.0


def test_no_candle_in_window_is_nan_not_negative():
    drop, n = lab.window_stats(candles({"2026-07-01": 1.0}), CUT, 30)
    assert n == 0 and math.isnan(lab.make_label(drop, n, False, 0.80))


def test_candles_after_horizon_are_ignored():
    c = candles({"2026-07-01": 1.0, "2026-07-10": 0.9, "2026-08-15": 0.01})   # 15/8 > cutoff + 30 ngày
    drop, _ = lab.window_stats(c, CUT, 30)
    assert abs(drop - (-0.1)) < 1e-9


def test_build_labels_and_check():
    tokens = pd.DataFrame({"chain": ["base", "base"], "pool_address": ["p1", "p2"], "cutoff": [CUT, CUT]})
    by_pool = {"p1": candles({"2026-07-01": 1.0, "2026-07-02": 0.1}), "p2": candles({"2026-07-01": 1.0, "2026-07-02": 0.95})}
    out = lab.build_labels(tokens, by_pool, set(), 30, 0.80)
    assert out["label"].tolist() == [1.0, 0.0]
    exp = {"total_labeled": 2, "positives": 1, "by_chain": {"base": [1, 2]}}
    assert lab.label_check(out, exp)["ok"]
    assert not lab.label_check(out, {**exp, "positives": 2})["ok"]


def test_naive_baseline_flags_only_above_100pct_and_counts_false_alarms():
    f = pd.DataFrame({"vp_ret_total": [1.5, 0.9, 3.0, None]})
    flag = baselines.naive_flag(f, 1.0)
    assert flag.tolist() == [True, False, True, False]
    res = baselines.naive_false_alarms(flag, pd.Series([1.0, 1.0, 0.0, 0.0]))
    assert res["flagged"] == 2 and res["flagged_positive"] == 1 and res["flagged_not_collapsed"] == 1


def _daily(first: str, last: str, close: float = 1.0) -> dict[str, float]:
    return {d.strftime("%Y-%m-%d"): close for d in pd.date_range(first, last)}


def test_silent14_tail_gap_13_vs_14_days():
    # cửa sổ nhãn = 2026-07-02..2026-07-31 (30 ngày). Nến liên tục tới 07-18 -> im lặng 13 ngày (07-19..07-31): KHÔNG dương
    c13 = candles(_daily("2026-07-01", "2026-07-18"))
    c14 = candles(_daily("2026-07-01", "2026-07-17"))          # im lặng 14 ngày (07-18..07-31): dương
    assert lab.silent_gap_days(c13, CUT, 30) == 13 and lab.silent_gap_days(c14, CUT, 30) == 14
    tokens = pd.DataFrame({"chain": ["base", "base"], "pool_address": ["a", "b"], "cutoff": [CUT, CUT]})
    out = lab.build_labels(tokens, {"a": c13, "b": c14}, set(), 30, 0.80, silent_days=14)
    assert out["label"].tolist() == [0.0, 0.0]                 # nhãn chính không đổi
    assert out["label_silent14"].tolist() == [0.0, 1.0]


def test_silent14_middle_gap_and_continuous_token_negative():
    mid = {**_daily("2026-07-01", "2026-07-05"), **_daily("2026-07-20", "2026-07-31")}   # thiếu 07-06..07-19 = 14 ngày
    cont = _daily("2026-07-01", "2026-07-31")
    assert lab.silent_gap_days(candles(mid), CUT, 30) == 14
    assert lab.silent_gap_days(candles(cont), CUT, 30) == 0


def test_silent14_keeps_main_positive_and_nan_without_candles():
    crash = candles({"2026-07-01": 1.0, "2026-07-03": 0.1, **_daily("2026-07-04", "2026-07-31", 0.1)})   # không im lặng
    tokens = pd.DataFrame({"chain": ["base", "base"], "pool_address": ["a", "z"], "cutoff": [CUT, CUT]})
    out = lab.build_labels(tokens, {"a": crash}, set(), 30, 0.80, silent_days=14)
    assert out["label"].iloc[0] == 1.0 and out["label_silent14"].iloc[0] == 1.0
    assert math.isnan(out["label_silent14"].iloc[1])            # không có nến trong cửa sổ: loại khỏi mẫu số
