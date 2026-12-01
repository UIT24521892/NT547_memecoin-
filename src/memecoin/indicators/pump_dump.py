"""Quy tắc pump & dump trên nến giờ (paper §6.2, trang in 3942; chi tiết theo mã tác giả).

Thuật toán (khớp notebook `pump_and_dumps_detection.ipynb`, có khác biệt ghi ở docs):
1. Đỉnh ứng viên: RSI(6, Wilder) >= 80 tại nến i.
2. Đáy cục bộ: lùi tối đa 24 giờ, lấy nến có giá đóng cửa thấp nhất (đáy gần đỉnh nhất nếu bằng nhau).
3. Pump: giá tăng >= 50% từ đáy tới đỉnh VÀ volume trung bình pha pump lớn hơn volume trung bình
   pha trước (cùng số nến) ít nhất 500%.
4. Dump: trong 48 giờ sau đỉnh, giá đóng cửa thấp nhất giảm >= 30% so với đỉnh.
5. Volume trung bình `pump_duration` nến sau đáy dump < 50% volume trung bình pha pump.
Đây là NHÃN KẾT CỤC mô tả hình dạng giá/volume, không phải kết luận thao túng.
"""
from __future__ import annotations

from typing import Any

import operator

import numpy as np
import pandas as pd

from .lpi import utc_day

ONE_HOUR = pd.Timedelta(hours=1)
EVENT_COLUMNS = ["pump_start", "pump_peak", "dump_end", "pump_price_increase", "dump_price_decrease",
                 "pump_duration_hours", "dump_duration_hours", "rsi_at_peak", "volume_increase",
                 "avg_volume_before_pump", "avg_volume_during_pump", "avg_volume_post_dump",
                 "volume_dropped_ratio", "has_gaps", "n_detections"]


def rsi_wilder(close: pd.Series | np.ndarray, period: int) -> np.ndarray:
    """RSI Wilder, cùng ngữ nghĩa `talib.RSI(close, timeperiod=period)`.

    Giá trị đầu tiên ở chỉ số `period` = 100·G/(G+L) với G, L là trung bình giản đơn của
    `period` mức tăng/giảm đầu; sau đó làm mượt Wilder: avg = (avg_trước·(period-1) + x)/period.
    Nếu G + L = 0 thì trả 0 (talib trả 0 trong trường hợp này). Các chỉ số trước đó là NaN.
    """
    values = np.asarray(close, dtype=float)
    out = np.full(len(values), np.nan)
    if period < 1 or len(values) <= period:
        return out
    diff = np.diff(values)
    gain, loss = np.maximum(diff, 0.0), np.maximum(-diff, 0.0)
    avg_g, avg_l = gain[:period].mean(), loss[:period].mean()
    out[period] = _rsi_value(avg_g, avg_l)
    for k in range(period, len(diff)):
        avg_g = (avg_g * (period - 1) + gain[k]) / period
        avg_l = (avg_l * (period - 1) + loss[k]) / period
        out[k + 1] = _rsi_value(avg_g, avg_l)
    return out


def _rsi_value(avg_gain: float, avg_loss: float) -> float:
    total = avg_gain + avg_loss
    return 100.0 * avg_gain / total if total != 0 else 0.0


def _hourly(ohlcv: pd.DataFrame) -> pd.DataFrame:
    df = ohlcv[["ts", "close", "volume_usd"]].copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


def _find_pump_start(ts: pd.Series, close: np.ndarray, peak: int, th: dict[str, Any]) -> int:
    """Chỉ số nến đáy trong khoảng lùi từ đỉnh (giá đóng cửa thấp nhất, gần đỉnh nhất nếu bằng nhau).

    `lookback_basis=time`: lùi tối đa `pump_max_duration_hours` giờ theo timestamp.
    `lookback_basis=candles`: như mã tác giả, lùi `lookback_candles_artifact` nến theo vị trí
    (không xét nến đầu chuỗi, đúng hành vi `range(i, max(0, i-24), -1)`)."""
    basis = th["lookback_basis"]
    if basis not in ("time", "candles"):
        raise ValueError(f"lookback_basis không hỗ trợ: {basis!r}")
    start = peak
    if basis == "candles":
        for j in range(peak, max(peak - int(th["lookback_candles_artifact"]), 1) - 1, -1):
            if close[j] < close[start]:
                start = j
        return start
    j = peak
    while j >= 0 and (ts.iloc[peak] - ts.iloc[j]) <= pd.Timedelta(hours=th["pump_max_duration_hours"]):
        if close[j] < close[start]:
            start = j
        j -= 1
    return start


def merge_overlapping(events: pd.DataFrame) -> pd.DataFrame:
    """Gộp các phát hiện có khoảng [pump_start, dump_end] chồng nhau thành một đợt (episode).

    Đại diện của đợt là phát hiện có mức pump lớn nhất; khoảng thời gian mở rộng thành
    [pump_start nhỏ nhất, dump_end lớn nhất]; `n_detections` = số phát hiện đã gộp."""
    if events.empty:
        return events
    ev = events.sort_values("pump_start").reset_index(drop=True)
    groups, current, end = [], [0], ev["dump_end"].iloc[0]
    for k in range(1, len(ev)):
        if ev["pump_start"].iloc[k] <= end:
            current.append(k)
            end = max(end, ev["dump_end"].iloc[k])
        else:
            groups.append(current)
            current, end = [k], ev["dump_end"].iloc[k]
    groups.append(current)
    rows = []
    for idx in groups:
        part = ev.iloc[idx]
        row = part.loc[part["pump_price_increase"].idxmax()].copy()
        row["pump_start"], row["dump_end"] = part["pump_start"].min(), part["dump_end"].max()
        row["has_gaps"] = bool(part["has_gaps"].any())
        row["n_detections"] = len(part)
        rows.append(row)
    return pd.DataFrame(rows, columns=EVENT_COLUMNS).reset_index(drop=True)


def detect_pump_dumps(ohlcv: pd.DataFrame, th: dict[str, Any], merge: bool | None = None) -> pd.DataFrame:
    """Tìm các sự kiện pump & dump thoả mọi tiêu chí; `th` = thresholds["pump_and_dump"].

    Khử trùng theo `pump_start` (giữ đỉnh sau cùng), như notebook tác giả. Sau đó, nếu `merge`
    (mặc định theo `merge_overlapping_events`) thì gộp các phát hiện chồng khoảng pump→dump thành
    một đợt; `merge=False` cho số đếm kiểu tác giả để so sánh.
    `comparison` (`>=` mã tác giả, `>` PDF) áp cho RSI, mức pump, tăng volume và mức dump; volume sau
    dump luôn so `<` ngưỡng như mã tác giả.
    Dùng nến thực có trong dữ liệu (giờ không giao dịch bị GeckoTerminal bỏ qua nên chuỗi có thể
    thưa); thời lượng tính theo timestamp, volume trung bình tính theo số nến. `has_gaps` đánh dấu
    sự kiện trải qua khoảng thiếu nến."""
    if th["comparison"] not in (">=", ">"):
        raise ValueError(f"comparison không hỗ trợ: {th['comparison']!r}")
    ge = operator.ge if th["comparison"] == ">=" else operator.gt
    do_merge = th["merge_overlapping_events"] if merge is None else merge
    df = _hourly(ohlcv)
    if len(df) < 3:
        return pd.DataFrame(columns=EVENT_COLUMNS)
    close, vol = df["close"].to_numpy(float), df["volume_usd"].to_numpy(float)
    rsi = rsi_wilder(close, int(th["rsi_period_hours"]))
    events: list[dict[str, Any]] = []
    for i in range(1, len(df)):
        if np.isnan(rsi[i]) or not ge(rsi[i], th["rsi_min"]):
            continue
        s = _find_pump_start(df["ts"], close, i, th)
        dur = i - s
        if dur <= 0:
            continue
        pump_inc = (close[i] / close[s] - 1) * 100
        during = vol[s:i + 1].mean()
        pre = vol[max(0, s - dur):s]
        before = pre.mean() if len(pre) else 0.0
        vol_inc = (during / before - 1) * 100 if before > 0 else 0.0
        if not (ge(pump_inc, th["pump_min_return_pct"]) and ge(vol_inc, th["pump_min_volume_increase_pct"])):
            continue
        end_time = df["ts"].iloc[i] + pd.Timedelta(hours=th["dump_search_hours"])
        d_end, max_dump = None, 0.0
        j = i + 1
        while j < len(df) and df["ts"].iloc[j] <= end_time:
            drop = (1 - close[j] / close[i]) * 100
            if drop > max_dump:
                max_dump, d_end = drop, j
            j += 1
        if d_end is None or not ge(max_dump, th["dump_min_drop_pct"]):
            continue
        post = vol[d_end + 1:d_end + 1 + dur]
        if len(post) == 0 or during <= 0:
            continue
        ratio = post.mean() / during
        if not ratio < th["post_dump_volume_max_ratio"]:
            continue
        span = df["ts"].iloc[s:d_end + 1]
        events.append({
            "pump_start": df["ts"].iloc[s], "pump_peak": df["ts"].iloc[i], "dump_end": df["ts"].iloc[d_end],
            "pump_price_increase": pump_inc, "dump_price_decrease": max_dump,
            "pump_duration_hours": (df["ts"].iloc[i] - df["ts"].iloc[s]) / ONE_HOUR,
            "dump_duration_hours": (df["ts"].iloc[d_end] - df["ts"].iloc[i]) / ONE_HOUR,
            "rsi_at_peak": rsi[i], "volume_increase": vol_inc, "avg_volume_before_pump": before,
            "avg_volume_during_pump": during, "avg_volume_post_dump": post.mean(),
            "volume_dropped_ratio": ratio, "has_gaps": bool((span.diff().dropna() > ONE_HOUR).any()),
            "n_detections": 1})
    out = pd.DataFrame(events, columns=EVENT_COLUMNS)
    out = out.drop_duplicates("pump_start", keep="last").reset_index(drop=True)
    return merge_overlapping(out) if do_merge else out


def pump_dump_in_window(ohlcv: pd.DataFrame, cutoff: str | pd.Timestamp, horizon_days: int,
                        th: dict[str, Any]) -> pd.DataFrame:
    """Nhãn: sự kiện nằm hẳn trong (cutoff, cutoff + H].

    Cửa sổ = [00:00 UTC ngày sau cutoff, 00:00 UTC ngày cutoff + H + 1). Chỉ dùng nến < hết cửa sổ;
    nến trước cửa sổ chỉ để làm nóng RSI và làm volume tham chiếu cho sự kiện đầu cửa sổ (hàm của dữ liệu
    quá khứ, không phải rò rỉ feature nhưng cần nêu). Giữ sự kiện có pump_start >= đầu cửa sổ."""
    cutoff_day = utc_day(cutoff)
    start = cutoff_day + pd.Timedelta(days=1)
    end = cutoff_day + pd.Timedelta(days=horizon_days + 1)
    ts = pd.to_datetime(ohlcv["ts"], utc=True)
    events = detect_pump_dumps(ohlcv[ts < end], th)
    keep = (events["pump_start"] >= start) & (events["dump_end"] < end)
    return events[keep].reset_index(drop=True)
