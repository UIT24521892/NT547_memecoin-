"""IND-2 Liquidity Pool Price Inflation (LPI), paper §5.3.1 (trang in 3941).

Pha 1 (nến ngày): giá đóng cửa tăng > 100% so với ngày trước VÀ
(volume tăng <= 20% so với ngày trước HOẶC volume < 1.000 USD).
Pha 2 (swap theo token/ngày): buy volume >= 90% volume ngày VÀ <= 10 địa chỉ trader.

Hàm nhận dict ngưỡng `thresholds["lpi"]` (đọc từ configs/thresholds.yaml); không có
ngưỡng nào hard-code ở đây. Dùng làm feature nên có wrapper as-of chỉ nhìn dữ liệu <= cutoff.
"""
from __future__ import annotations

import operator
from typing import Any

import numpy as np
import pandas as pd

ONE_DAY = pd.Timedelta(days=1)
_OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}


def utc_day(value: str | pd.Timestamp) -> pd.Timestamp:
    """Chuẩn hoá một mốc thời gian về 00:00 UTC; mốc không có múi giờ được hiểu là UTC."""
    ts = pd.Timestamp(value)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return ts.normalize()


def _daily(ohlcv: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hoá nến ngày: cột day (UTC, 00:00), close, volume_usd; sắp xếp, bỏ trùng."""
    df = ohlcv[["ts", "close", "volume_usd"]].copy()
    df["day"] = pd.to_datetime(df["ts"], utc=True).dt.normalize()
    df = df.drop(columns="ts").drop_duplicates("day", keep="last").sort_values("day")
    return df.reset_index(drop=True)


def screen_daily(ohlcv: pd.DataFrame, th: dict[str, Any]) -> pd.DataFrame:
    """Pha 1: trả mọi ngày kèm return/volume change và cờ `flagged`.

    `th` là thresholds["lpi"]["screening"]. Nến hôm trước phải đúng 1 ngày trước;
    nếu thiếu nến thì KHÔNG coi là volume 0 mà đặt `prev_day_missing=True` và không gắn cờ.
    """
    df = _daily(ohlcv)
    prev_close, prev_vol = df["close"].shift(1), df["volume_usd"].shift(1)
    df["prev_day_missing"] = (df["day"] - df["day"].shift(1)) != ONE_DAY
    df.loc[0:0, "prev_day_missing"] = True
    ok = ~df["prev_day_missing"]
    df["return_pct"] = np.where(ok, (df["close"] / prev_close - 1) * 100, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        change = (df["volume_usd"] / prev_vol - 1) * 100
    # volume hôm trước = 0 và hôm nay > 0: tăng vô hạn (không thoả "<= 20%")
    df["volume_change_pct"] = np.where(ok, change, np.nan)
    mode = th["prev_volume_zero"]
    if mode not in ("as_infinite", "skip"):
        raise ValueError(f"prev_volume_zero không hỗ trợ: {mode!r}")
    ret = df["return_pct"] > th["return_pct_gt"]
    if mode == "skip":  # ngày có volume hôm trước = 0 không được xét
        ret = ret & (prev_vol > 0)
    low_change = df["volume_change_pct"] <= th["volume_change_pct_le"]
    low_vol = df["volume_usd"] < th["low_volume_usd_lt"]
    df["flagged"] = (ret & (low_change | low_vol)).fillna(False)
    return df


def lpi_candidates(ohlcv: pd.DataFrame, th: dict[str, Any]) -> pd.DataFrame:
    """Chỉ các ngày bị gắn cờ ở pha 1 (ứng viên, chưa phải bằng chứng)."""
    df = screen_daily(ohlcv, th)
    return df[df["flagged"]].reset_index(drop=True)


def missed_by_gap(ohlcv: pd.DataFrame, th: dict[str, Any]) -> int:
    """Đếm ngày có nến hôm trước bị thiếu mà giá đã vượt ngưỡng so với nến gần nhất (bị bỏ vì thiếu dữ liệu)."""
    df = _daily(ohlcv)
    gap = (df["day"] - df["day"].shift(1)) > ONE_DAY
    ret = (df["close"] / df["close"].shift(1) - 1) * 100
    return int((gap & (ret > th["return_pct_gt"])).sum())


def to_utc_time(values: pd.Series) -> pd.Series:
    """Đổi cột thời gian swap (epoch giây Solana hoặc chuỗi ISO EVM) sang datetime UTC."""
    if pd.api.types.is_numeric_dtype(values):
        return pd.to_datetime(values, unit="s", utc=True)
    return pd.to_datetime(values, utc=True)


def daily_swap_stats(swaps: pd.DataFrame, volume_unit: str = "quote") -> pd.DataFrame:
    """Gộp swap của MỘT pool theo ngày UTC: buy/sell, buy_ratio, số trader.

    `volume_unit` (config `lpi.verification.volume_unit`): `quote` = lượng quote (tỷ lệ mua không phụ
    thuộc đơn vị nếu pool chỉ có một loại quote; lẫn nhiều quote thì `mixed_quote=True`);
    `usd` = cột `amount_usd`, ném ValueError nếu cột thiếu hoặc chưa điền đủ.
    """
    if volume_unit not in ("quote", "usd"):
        raise ValueError(f"volume_unit không hỗ trợ: {volume_unit!r}")
    df = swaps.copy()
    df["day"] = to_utc_time(df["block_time"]).dt.normalize()
    if volume_unit == "usd":
        if "amount_usd" not in df or pd.to_numeric(df["amount_usd"], errors="coerce").isna().any():
            raise ValueError("volume_unit=usd nhưng amount_usd chưa điền đủ")
        df["amount_quote"] = pd.to_numeric(df["amount_usd"])
    else:
        df["amount_quote"] = pd.to_numeric(df["amount_quote"], errors="coerce")
    quote_col = "quote_mint" if "quote_mint" in df else ("quote_token" if "quote_token" in df else None)
    rows = []
    for day, g in df.groupby("day"):
        buy = g.loc[g["side"] == "buy", "amount_quote"].sum()
        sell = g.loc[g["side"] == "sell", "amount_quote"].sum()
        total = buy + sell
        rows.append({
            "day": day, "n_swaps": len(g), "buy_quote": buy, "sell_quote": sell,
            "buy_ratio": buy / total if total > 0 else np.nan,
            "unique_traders": g["trader"].nunique(),
            "mixed_quote": bool(quote_col and g[quote_col].nunique() > 1),
        })
    return pd.DataFrame(rows, columns=["day", "n_swaps", "buy_quote", "sell_quote", "buy_ratio",
                                       "unique_traders", "mixed_quote"])


def verify_days(stats: pd.DataFrame, th: dict[str, Any]) -> pd.DataFrame:
    """Pha 2: thêm cột `confirmed` (`th` = thresholds["lpi"]["verification"]).

    Phép so sánh lấy từ khoá `comparison` (paper ">="; mã tác giả dùng ">")."""
    cmp_ = _OPS[th.get("comparison", ">=")]
    out = stats.copy()
    out["confirmed"] = (cmp_(out["buy_ratio"], th["min_buy_ratio"])
                        & (out["unique_traders"] <= th["max_unique_traders"])
                        & ~out["mixed_quote"]).fillna(False)
    return out


def verifiable_days(days: pd.Series, window_start: pd.Timestamp, cutoff_day: pd.Timestamp,
                    partial: bool, covered_from: pd.Timestamp | None = None) -> pd.Series:
    """Ngày nào kiểm chứng được bằng swap: nằm trong cửa sổ thu swap và dữ liệu ngày đó đầy đủ.

    Token `swaps_partial` chỉ tin các ngày sau ngày chứa `covered_from` (ngày đầu bị cắt dở)."""
    inside = (days >= window_start) & (days <= cutoff_day)
    if not partial:
        return inside
    if covered_from is None:
        return inside & False
    return inside & (days > covered_from.normalize())


def lpi_asof(ohlcv: pd.DataFrame, cutoff: str | pd.Timestamp, th: dict[str, Any]) -> pd.DataFrame:
    """Wrapper as-of cho feature: chỉ dùng nến có ngày <= ngày cutoff; sự kiện trả về cũng <= cutoff."""
    cutoff_day = utc_day(cutoff)
    day = pd.to_datetime(ohlcv["ts"], utc=True).dt.normalize()
    return lpi_candidates(ohlcv[day <= cutoff_day], th)
