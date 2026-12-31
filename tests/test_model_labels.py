"""Nhãn kết cục: ca dương và âm tính tay."""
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


# ---------------- extend_candles: nối nến đợt 2 ----------------

def pc(rows: list[tuple[str, str, float]]) -> pd.DataFrame:
    return pd.DataFrame({"pool_address": [r[0] for r in rows], "ts": pd.to_datetime([r[1] for r in rows], utc=True),
                         "close": [r[2] for r in rows]})


def test_extend_appends_new_rows_sorted():
    out = lab.extend_candles(pc([("B", "2026-07-02", 1.0), ("A", "2026-07-01", 1.0)]), pc([("A", "2026-07-03", 0.1)]))
    assert list(zip(out["pool_address"], out["ts"].dt.strftime("%m-%d"))) == [("A", "07-01"), ("A", "07-03"), ("B", "07-02")]
    assert list(out.index) == [0, 1, 2]


def test_extend_duplicate_key_keeps_base():
    out = lab.extend_candles(pc([("A", "2026-07-01", 1.0)]), pc([("A", "2026-07-01", 9.0), ("A", "2026-07-02", 2.0)]))
    assert list(out["close"]) == [1.0, 2.0]


def test_extend_empty_extra_and_inputs_untouched():
    base, extra = pc([("A", "2026-07-02", 1.0), ("A", "2026-07-01", 2.0)]), pc([("A", "2026-07-02", 5.0), ("A", "2026-07-09", 3.0)])
    b0, e0 = base.copy(), extra.copy()
    lab.extend_candles(base, extra)
    pd.testing.assert_frame_equal(base, b0)
    pd.testing.assert_frame_equal(extra, e0)
    out = lab.extend_candles(base, extra.iloc[0:0])
    assert list(out["close"]) == [2.0, 1.0]   # chỉ sắp lại theo ts


def _label(candle_df: pd.DataFrame) -> float:
    cut = pd.Timestamp("2026-10-20", tz="UTC")
    tok = pd.DataFrame({"chain": ["base"], "pool_address": ["A"], "cutoff": [cut]})
    by = {p: g for p, g in candle_df.groupby("pool_address")}
    return float(lab.build_labels(tok, by, set(), 30, 0.80, 14)["label"].iloc[0])


R1 = pc([("A", "2026-10-20", 1.0), ("A", "2026-11-05", 0.9), ("A", "2026-11-11", 0.8)])   # cửa sổ tới 11-19, đợt 1 hết 11-11


def test_crash_in_round2_part_flips_label_only_after_merge():
    r2 = pc([("A", "2026-11-12", 0.5), ("A", "2026-11-15", 0.1)])
    assert _label(R1) == 0.0
    assert _label(lab.extend_candles(R1, r2)) == 1.0


def test_round2_without_crash_keeps_label_zero():
    r2 = pc([("A", "2026-11-12", 0.85), ("A", "2026-11-15", 0.7)])
    assert _label(lab.extend_candles(R1, r2)) == 0.0


def test_window_ending_before_extra_is_unchanged_by_merge():
    cut = pd.Timestamp("2026-09-01", tz="UTC")   # cửa sổ tới 10-01, trước nến đầu của extra
    base = pc([("A", "2026-09-01", 1.0), ("A", "2026-09-10", 0.3)])
    tok = pd.DataFrame({"chain": ["base"], "pool_address": ["A"], "cutoff": [cut]})
    extra = pc([("A", "2026-11-12", 0.001)])
    before = lab.build_labels(tok, {"A": base}, set(), 30, 0.80, 14)
    merged = lab.extend_candles(base, extra)
    after = lab.build_labels(tok, {p: g for p, g in merged.groupby("pool_address")}, set(), 30, 0.80, 14)
    pd.testing.assert_frame_equal(before, after)
