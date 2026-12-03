"""Nhóm feature volume–price (tiền tố `vp_`), tính từ nến ngày và nến giờ của MỘT pool tại cutoff.

Module làm gì: biến chuỗi nến của một pool thành 13 con số mô tả giá và volume trước cutoff (đà giá, độ
biến động, mức giảm sâu nhất, RSI, Amihud, số ngày đạt bộ lọc wash/LPI, số đợt pump & dump đã xong).
Vì sao cần: đây là nhóm feature duy nhất có đủ cho cả 3 chuỗi và cả nhóm C (docs/FEATURES.md Mục 2).

Quy tắc thời điểm: chỉ dùng nến có ngày <= ngày cutoff (UTC). Hàm lọc đầu vào rồi `assert_as_of` lại, và
trả `max_input_ts` để bảng đầu ra tự kiểm được. Tham số đọc từ `th["features"]` và các mục indicator của
configs/thresholds.yaml; không có ngưỡng nào hard-code ở đây.

Ngày không có nến: volume của ngày đó = 0 (GeckoTerminal không trả nến cho ngày không có giao dịch), giá
giữ giá đóng cửa gần nhất trước đó. Riêng các bộ lọc wash/LPI dùng lại nguyên quy ước của indicator (thiếu
nến hôm trước thì không gắn cờ).
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from ..indicators import lpi as lpi_rules
from ..indicators import wash_trading as wt
from ..indicators.pump_dump import detect_pump_dumps, rsi_wilder

ONE_DAY = pd.Timedelta(days=1)
ONE_HOUR = pd.Timedelta(hours=1)
NAN = float("nan")


def _as_of(ohlcv: pd.DataFrame, cutoff: Any) -> pd.DataFrame:
    """Giữ nến <= cutoff, đổi `ts` sang UTC, bỏ trùng, sắp theo thời gian."""
    kept = wt.filter_as_of(ohlcv[["ts", "close", "volume_usd"]], "ts", cutoff).copy()
    wt.assert_as_of(kept, "ts", cutoff)
    kept["ts"] = wt.to_utc_ts(kept["ts"])
    return kept.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


def price_as_of(daily: pd.DataFrame, day: pd.Timestamp) -> float:
    """Giá đóng cửa của nến ngày gần nhất có ngày <= `day`; chưa có nến nào thì NaN."""
    past = daily[daily["ts"] <= day]
    return float(past["close"].iloc[-1]) if len(past) else NAN


def _ratio_minus_one(now: float, before: float) -> float:
    if math.isnan(now) or math.isnan(before) or before <= 0:
        return NAN
    return now / before - 1


def _consecutive_days(daily: pd.DataFrame) -> pd.DataFrame:
    """Các cặp (hôm trước, hôm nay) là hai ngày lịch liền nhau; cột prev_close, prev_volume."""
    pairs = daily.assign(prev_close=daily["close"].shift(1), prev_volume=daily["volume_usd"].shift(1),
                         gap=daily["ts"].diff())
    return pairs[pairs["gap"] == ONE_DAY]


def max_drawdown(close: pd.Series) -> float:
    """Mức giảm sâu nhất từ đỉnh trước đó, dạng tỷ lệ 0..1 (0,6 = từng giảm 60% từ đỉnh)."""
    if close.empty:
        return NAN
    return float((1 - close / close.cummax()).max())


def hourly_volatility(hourly: pd.DataFrame, window_start: pd.Timestamp, min_returns: int) -> float:
    """Độ lệch chuẩn của log return giữa hai nến giờ liền nhau, tính từ `window_start`."""
    inside = hourly[hourly["ts"] >= window_start]
    step = inside["ts"].diff() == ONE_HOUR
    returns = np.log(inside["close"] / inside["close"].shift(1))[step]
    returns = returns[np.isfinite(returns)]
    return float(returns.std(ddof=1)) if len(returns) >= min_returns else NAN


def volume_price_features(ohlcv_day: pd.DataFrame, ohlcv_hour: pd.DataFrame, cutoff: Any,
                          th: dict[str, Any], first_close: float | None = None) -> dict[str, Any]:
    """Feature `vp_` của một pool tại `cutoff`.

    `ohlcv_day`, `ohlcv_hour`: nến của đúng một pool, cột `ts, close, volume_usd`.
    `first_close`: giá đóng cửa của ngày giao dịch đầy đủ đầu tiên (cột `first_close` của bảng chọn mẫu),
    để `vp_ret_total` trùng tiêu chí nhóm A. Bỏ trống thì dùng nến ngày sớm nhất có trong dữ liệu.
    """
    params = th["features"]
    window, recent = int(params["window_days"]), int(params["recent_days"])
    cutoff_day = lpi_rules.utc_day(cutoff)
    window_start = cutoff_day - (window - 1) * ONE_DAY
    daily, hourly = _as_of(ohlcv_day, cutoff), _as_of(ohlcv_hour, cutoff)
    out: dict[str, Any] = {"vp_available": int(len(daily) > 0)}
    close_now = price_as_of(daily, cutoff_day)
    base = float(first_close) if first_close is not None else (float(daily["close"].iloc[0]) if len(daily) else NAN)
    out["vp_ret_total"] = _ratio_minus_one(close_now, base)
    out["vp_ret_1d"] = _ratio_minus_one(close_now, price_as_of(daily, cutoff_day - ONE_DAY))
    out[f"vp_ret_{recent}d"] = _ratio_minus_one(close_now, price_as_of(daily, cutoff_day - recent * ONE_DAY))

    in_window = daily[daily["ts"] >= window_start]
    out["vp_log_volume_7d"] = math.log1p(float(in_window["volume_usd"].sum()) / window) if len(daily) else NAN
    pairs = _consecutive_days(daily)
    growth = pairs[pairs["prev_volume"] > 0]
    out["vp_volume_change_max"] = float((growth["volume_usd"] / growth["prev_volume"] - 1).max()) if len(growth) else NAN
    out["vp_volatility_1h_7d"] = hourly_volatility(hourly, window_start, int(params["min_hourly_returns"]))
    out["vp_max_drawdown"] = max_drawdown(daily["close"])
    rsi = rsi_wilder(hourly["close"], int(th["pump_and_dump"]["rsi_period_hours"]))
    out["vp_rsi_at_cutoff"] = float(rsi[-1]) if len(rsi) else NAN
    liquid = pairs[(pairs["ts"] >= window_start) & (pairs["volume_usd"] > 0) & (pairs["prev_close"] > 0)]
    amihud = (liquid["close"] / liquid["prev_close"] - 1).abs() / liquid["volume_usd"]
    out["vp_amihud_7d"] = float(amihud.mean()) if len(amihud) else NAN

    out["vp_n_wash_screen_days"] = int(wt.screen_daily(daily.assign(pool_address="pool"),
                                                         th["wash_trading"])["flagged"].sum()) if len(daily) else 0
    out["vp_n_lpi_screen_days"] = len(lpi_rules.lpi_asof(daily, cutoff, th["lpi"]["screening"])) if len(daily) else 0
    # Chỉ nến <= cutoff được đưa vào nên mọi đợt tìm thấy đều kết thúc trước cutoff.
    out["vp_n_pump_dump_before"] = len(detect_pump_dumps(hourly, th["pump_and_dump"]))
    if len(daily):
        span = int((cutoff_day - daily["ts"].iloc[0].floor("D")) / ONE_DAY) + 1
        out["vp_missing_day_share"] = (span - daily["ts"].dt.floor("D").nunique()) / span
    else:
        out["vp_missing_day_share"] = NAN
    used = [frame["ts"].max() for frame in (daily, hourly) if len(frame)]
    out["max_input_ts"] = max(used) if used else None
    return out
