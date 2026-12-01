"""Quy tắc rug pull trên nến ngày (paper §6.1, trang in 3942; chi tiết theo mã tác giả).

Ngày D là "ngày sập" khi giá đóng cửa giảm > 99% so với ngày D-1 VÀ volume của
`window_days - 1` ngày sau D đều < 1% volume của ngày D (volume tham chiếu = ngày
sập, theo mã tác giả; PDF không ghi rõ). Đây là NHÃN KẾT CỤC (giá sụp + thanh
khoản chết), không phải kết luận thao túng: cần bằng chứng ví/pool đi kèm.

Nến thiếu KHÔNG phải volume 0: ngày sau mà thiếu nến thì sự kiện chỉ ở trạng thái
`unconfirmed_missing`; nhãn dùng `confirmed`.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from .lpi import utc_day

ONE_DAY = pd.Timedelta(days=1)
COLUMNS = ["day", "return_pct", "drop_volume", "later_volumes", "max_later_ratio",
           "missing_days", "status"]


def _daily(ohlcv: pd.DataFrame) -> pd.DataFrame:
    df = ohlcv[["ts", "close", "volume_usd"]].copy()
    df["day"] = pd.to_datetime(df["ts"], utc=True).dt.normalize()
    df = df.drop(columns="ts").drop_duplicates("day", keep="last").sort_values("day")
    return df.set_index("day")


def detect_rug_pulls(ohlcv: pd.DataFrame, th: dict[str, Any],
                     observed_until: pd.Timestamp | None = None) -> pd.DataFrame:
    """Tìm ngày sập; trả mỗi dòng một ứng viên với `status` = confirmed | unconfirmed_missing.

    `th` = thresholds["rug_pull"]. Cần nến ngày D-1 đúng liền trước (không có thì bỏ qua).
    `missing_candle_is_zero_volume=true`: nến thiếu sau ngày sập tính volume 0; `false`: ca đó chỉ
    là `unconfirmed_missing`. Ngày sau `observed_until` (hết dữ liệu được phép dùng) luôn là
    "chưa quan sát", không bao giờ tính là volume 0.
    """
    if th["volume_reference"] != "drop_day":
        raise ValueError(f"volume_reference không hỗ trợ: {th['volume_reference']!r}")
    missing_is_zero = bool(th["missing_candle_is_zero_volume"])
    df = _daily(ohlcv)
    follow = int(th["window_days"]) - 1  # ngày sập + (window_days - 1) ngày sau
    rows = []
    for day, row in df.iterrows():
        prev = df.index.get_indexer([day - ONE_DAY])[0]
        if prev < 0:
            continue
        ret = (row["close"] / df["close"].iloc[prev] - 1) * 100
        if not ret < th["return_pct_lt"]:
            continue
        later_days = [day + ONE_DAY * k for k in range(1, follow + 1)]
        present = [d for d in later_days if d in df.index]
        vols = [float(df.at[d, "volume_usd"]) for d in present]
        limit = th["later_volume_max_ratio"] * row["volume_usd"]
        ratios = [v / row["volume_usd"] if row["volume_usd"] > 0 else float("inf") for v in vols]
        low_all = all(v < limit for v in vols)
        missing = len(later_days) - len(present)
        unobserved = sum(1 for d in later_days if d not in df.index and observed_until is not None and d > observed_until)
        # đủ nến sau ngày sập và đều thấp -> confirmed; thiếu nến chỉ coi là volume 0 nếu config cho phép
        if low_all and (missing == 0 or (missing_is_zero and unobserved == 0)):
            status = "confirmed"
        elif low_all:
            status = "unconfirmed_missing"
        else:
            continue
        rows.append({"day": day, "return_pct": ret, "drop_volume": float(row["volume_usd"]),
                     "later_volumes": vols, "max_later_ratio": max(ratios, default=float("nan")),
                     "missing_days": missing, "status": status})
    return pd.DataFrame(rows, columns=COLUMNS)


def rug_pull_in_window(ohlcv: pd.DataFrame, cutoff: str | pd.Timestamp, horizon_days: int,
                       th: dict[str, Any]) -> pd.DataFrame:
    """Nhãn: sự kiện có ngày sập thuộc (cutoff, cutoff + H]; chỉ dùng nến <= cutoff + H.

    Nến ngày cutoff được giữ làm giá tham chiếu cho ngày sập đầu tiên. Cửa sổ xác nhận bị cắt ở
    cutoff + H nên ngày sập sát cuối cửa sổ ở trạng thái `unconfirmed_missing`."""
    cutoff_day = utc_day(cutoff)
    end = cutoff_day + ONE_DAY * horizon_days
    day = pd.to_datetime(ohlcv["ts"], utc=True).dt.normalize()
    events = detect_rug_pulls(ohlcv[day <= end], th, observed_until=end)
    return events[(events["day"] > cutoff_day) & (events["day"] <= end)].reset_index(drop=True)


def token_rug_label(events: pd.DataFrame) -> bool:
    """Nhãn rug pull mức token: đúng khi có ít nhất một sự kiện `confirmed`.

    `unconfirmed_missing` KHÔNG phải nhãn (quyết định 2026-11-30); báo riêng bằng `token_rug_unconfirmed`."""
    return bool((events["status"] == "confirmed").any()) if len(events) else False


def token_rug_unconfirmed(events: pd.DataFrame) -> bool:
    """Token có sự kiện chưa xác nhận (thiếu nến) mà không có sự kiện confirmed."""
    if not len(events):
        return False
    return bool((events["status"] == "unconfirmed_missing").any()) and not token_rug_label(events)
