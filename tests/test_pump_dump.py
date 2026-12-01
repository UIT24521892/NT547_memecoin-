"""Test RSI Wilder và quy tắc pump & dump (nến giờ)."""
import numpy as np
import pandas as pd
import pytest

from memecoin.indicators import pump_dump as pdm

TH = {"rsi_min": 80, "rsi_period_hours": 6, "pump_min_return_pct": 50, "pump_max_duration_hours": 24,
      "pump_min_volume_increase_pct": 500, "dump_min_drop_pct": 30, "dump_search_hours": 48,
      "post_dump_volume_max_ratio": 0.5, "comparison": ">=", "lookback_basis": "time",
      "lookback_candles_artifact": 23, "merge_overlapping_events": True}

# Ví dụ RSI-14 kinh điển của Wilder/StockCharts (giá trị tham chiếu công bố, làm tròn 2 số)
WILDER = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03,
          45.61, 46.28, 46.28, 46.00, 46.03, 46.41, 46.22, 45.64]
WILDER_RSI = [70.53, 66.32, 66.55, 69.41, 66.36, 57.97]


def hourly(closes, vols, start="2026-07-10 00:00"):
    ts = pd.date_range(start, periods=len(closes), freq="h", tz="UTC")
    return pd.DataFrame({"ts": ts, "close": closes, "volume_usd": vols})


def test_rsi_matches_wilder_reference_values():
    # Bảng StockCharts làm tròn lãi/lỗ 2 số lẻ nên lệch tới ~0,07 so với tính chính xác (70,46...).
    r = pdm.rsi_wilder(WILDER, 14)
    assert np.isnan(r[:14]).all()
    assert r[14:] == pytest.approx(WILDER_RSI, abs=0.1)


def test_rsi_matches_independent_pandas_ewm_implementation():
    # Wilder = EWM alpha=1/period khởi tạo bằng trung bình giản đơn của `period` mức đổi đầu tiên
    rng = np.random.default_rng(0)
    close = pd.Series(100 + rng.normal(0, 1, 200).cumsum())
    period = 6
    d = close.diff()
    gain, loss = d.clip(lower=0), (-d).clip(lower=0)
    ag, al = gain.copy(), loss.copy()
    ag.iloc[period] = gain.iloc[1:period + 1].mean()
    al.iloc[period] = loss.iloc[1:period + 1].mean()
    ag, al = ag.iloc[period:].ewm(alpha=1 / period, adjust=False).mean(), al.iloc[period:].ewm(alpha=1 / period, adjust=False).mean()
    expected = 100 * ag / (ag + al)
    got = pdm.rsi_wilder(close, period)
    assert got[period:] == pytest.approx(expected.to_numpy(), abs=1e-9)


def test_rsi_talib_edge_cases():
    assert pdm.rsi_wilder([1.0] * 10, 6)[6:] == pytest.approx([0.0] * 4)  # talib: 0 khi phẳng
    assert pdm.rsi_wilder(list(range(1, 12)), 6)[6:] == pytest.approx([100.0] * 5)  # chỉ tăng
    assert np.isnan(pdm.rsi_wilder([1.0, 2.0], 6)).all()


def pump_series(post_vol=100.0):
    # 12 giờ phẳng volume thấp, pump 6 giờ (x3 giá, volume lớn), rồi dump -50%
    closes = [1.0] * 12 + [1.0, 1.4, 1.9, 2.4, 2.8, 3.0] + [2.0, 1.5, 1.5, 1.4, 1.4, 1.4, 1.4]
    vols = [100.0] * 12 + [100.0, 5000, 8000, 9000, 9000, 9000] + [post_vol] * 7
    return hourly(closes, vols)


def test_positive_pump_and_dump_detected():
    ev = pdm.detect_pump_dumps(pump_series(), TH)
    assert len(ev) == 1
    e = ev.iloc[0]
    assert e["pump_price_increase"] == pytest.approx(200.0)
    assert e["dump_price_decrease"] == pytest.approx((1 - 1.4 / 3.0) * 100)
    assert e["rsi_at_peak"] >= 80 and e["volume_dropped_ratio"] < 0.5


def test_negative_volume_stays_high_after_dump():
    assert pdm.detect_pump_dumps(pump_series(post_vol=8000.0), TH).empty


def test_negative_pump_without_volume_surge():
    df = pump_series()
    df["volume_usd"] = 100.0
    assert pdm.detect_pump_dumps(df, TH).empty


def test_negative_pump_without_dump():
    df = pump_series()
    df.loc[df.index[18:], "close"] = 3.0  # giá giữ ở đỉnh
    assert pdm.detect_pump_dumps(df, TH).empty


def test_negative_small_pump_below_50_percent():
    closes = [1.0] * 12 + [1.0, 1.05, 1.1, 1.15, 1.2, 1.25] + [0.8] * 7
    vols = [100.0] * 12 + [100.0, 5000, 8000, 9000, 9000, 9000] + [10.0] * 7
    assert pdm.detect_pump_dumps(hourly(closes, vols), TH).empty


def test_window_wrapper_keeps_only_window_events_and_no_future():
    df = pump_series()  # pump bắt đầu 2026-07-10 12:00 UTC
    assert len(pdm.pump_dump_in_window(df, "2026-07-09", 30, TH)) == 1
    # cutoff = ngày pump: cửa sổ bắt đầu 07-11 nên sự kiện ngày 07-10 không thuộc nhãn
    assert pdm.pump_dump_in_window(df, "2026-07-10", 30, TH).empty
    # H = 1 -> cửa sổ chỉ là ngày 07-10
    assert len(pdm.pump_dump_in_window(df, "2026-07-09", 1, TH)) == 1
    assert pdm.pump_dump_in_window(df, "2026-07-09", 0, TH).empty  # cửa sổ rỗng
    # dữ liệu sau cửa sổ không ảnh hưởng: thêm nến ngày 07-12 bất thường
    extra = pd.concat([df, hourly([9.0] * 3, [1e9] * 3, start="2026-07-12 00:00")], ignore_index=True)
    a = pdm.pump_dump_in_window(df, "2026-07-09", 1, TH)
    b = pdm.pump_dump_in_window(extra, "2026-07-09", 1, TH)
    assert a.equals(b)


def test_comparison_switch_at_exact_boundary():
    # đáy 1,0 -> đỉnh 1,5 = đúng +50%; chỉ ">=" bắt được
    closes = [1.0] * 12 + [1.0, 1.1, 1.2, 1.3, 1.4, 1.5] + [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    vols = [100.0] * 12 + [100.0, 5000, 8000, 9000, 9000, 9000] + [10.0] * 7
    df = hourly(closes, vols)
    assert len(pdm.detect_pump_dumps(df, TH)) == 1
    assert pdm.detect_pump_dumps(df, {**TH, "comparison": ">"}).empty
    with pytest.raises(ValueError):
        pdm.detect_pump_dumps(df, {**TH, "comparison": "<"})


def test_lookback_basis_time_vs_candles_on_sparse_series():
    # nến thưa: đáy cách đỉnh 30 GIỜ nhưng chỉ vài nến; theo giờ không thấy đáy, theo nến thì thấy
    ts = list(pd.date_range("2026-07-10 00:00", periods=12, freq="h", tz="UTC"))
    ts += list(pd.date_range("2026-07-11 20:00", periods=6, freq="h", tz="UTC"))
    ts += list(pd.date_range("2026-07-12 02:00", periods=7, freq="h", tz="UTC"))
    closes = [1.0] * 12 + [2.5, 2.8, 3.0, 3.1, 3.2, 3.2] + [2.0] * 7
    vols = [100.0] * 12 + [8000.0] * 6 + [10.0] * 7
    df = pd.DataFrame({"ts": ts, "close": closes, "volume_usd": vols})
    by_time = pdm.detect_pump_dumps(df, TH)
    by_candles = pdm.detect_pump_dumps(df, {**TH, "lookback_basis": "candles"})
    assert len(by_candles) == 1 and by_candles["pump_price_increase"].iloc[0] == pytest.approx(220.0)
    assert by_time.empty  # đáy cách đỉnh > 24 giờ nên theo timestamp không thấy
    with pytest.raises(ValueError):
        pdm.detect_pump_dumps(df, {**TH, "lookback_basis": "weeks"})


def _ev(start, end, inc):
    t = pd.Timestamp
    row = {c: 0.0 for c in pdm.EVENT_COLUMNS}
    row.update(pump_start=t(start, tz="UTC"), dump_end=t(end, tz="UTC"), pump_peak=t(start, tz="UTC"),
               pump_price_increase=inc, has_gaps=False, n_detections=1)
    return row


def test_merge_overlapping_detections_into_one_episode():
    ev = pd.DataFrame([_ev("2026-07-10 10:00", "2026-07-11 02:00", 100.0),
                       _ev("2026-07-10 20:00", "2026-07-11 12:00", 300.0),  # chồng với cái đầu
                       _ev("2026-07-15 00:00", "2026-07-15 10:00", 80.0)], columns=pdm.EVENT_COLUMNS)
    merged = pdm.merge_overlapping(ev)
    assert len(merged) == 2
    first = merged.iloc[0]
    assert first["n_detections"] == 2 and first["pump_price_increase"] == 300.0
    assert first["pump_start"] == pd.Timestamp("2026-07-10 10:00", tz="UTC")
    assert first["dump_end"] == pd.Timestamp("2026-07-11 12:00", tz="UTC")
    assert pdm.merge_overlapping(ev.iloc[0:0]).empty


def test_merged_episodes_never_overlap_and_conserve_detections():
    # kéo dài pump 8 giờ với RSI cao ở nhiều nến -> nhiều phát hiện cùng một đợt
    closes = [1.0] * 12 + [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5] + [2.0] * 9
    vols = [100.0] * 12 + [100.0, 5000, 8000, 9000, 9000, 9000, 9000, 9000] + [100.0] * 9
    df = hourly(closes, vols)
    raw = pdm.detect_pump_dumps(df, TH, merge=False)
    merged = pdm.detect_pump_dumps(df, TH)
    assert 1 <= len(merged) <= len(raw)
    assert merged["n_detections"].sum() == len(raw)
    spans = merged.sort_values("pump_start")
    assert (spans["pump_start"].iloc[1:].to_numpy() > spans["dump_end"].iloc[:-1].to_numpy()).all()


def test_naive_cutoff_treated_as_utc():
    df = pump_series()
    a = pdm.pump_dump_in_window(df, pd.Timestamp("2026-07-09"), 30, TH)
    assert len(a) == 1 and a.equals(pdm.pump_dump_in_window(df, "2026-07-09", 30, TH))
