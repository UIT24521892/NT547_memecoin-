"""Nhãn kết cục (target) cho mô hình: PLAN Mục 5.2.

Token là dương tính nếu trong (cutoff, cutoff + H] có:
  - rug pull đã xác nhận (indicator rug pull, trạng thái `confirmed`; `unconfirmed_missing` KHÔNG phải nhãn), HOẶC
  - giá đóng cửa thấp nhất giảm >= severe_crash_min_drop so với giá đóng cửa tại cutoff.
Token không có nến nào trong cửa sổ nhãn thì nhãn là NaN (loại khỏi mẫu số, báo số lượng).
Nhãn CHỈ dùng làm y; không bao giờ được đưa vào feature.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd


def extend_candles(base: pd.DataFrame, extra: pd.DataFrame) -> pd.DataFrame:
    """Nối nến `extra` (đợt thu sau) vào `base`; trùng (pool_address, ts) thì GIỮ dòng của `base`.

    Đợt 1 thắng để nhãn train/validation không thể đổi khi thêm đợt 2. Không sửa hai đầu vào; `ts` ở cả hai là datetime UTC.
    Kết quả sắp theo pool_address, ts và reset index."""
    key = ["pool_address", "ts"]
    if len(extra):
        extra = extra.drop_duplicates(key, keep="first")
        seen = pd.MultiIndex.from_frame(base[key])
        extra = extra[~pd.MultiIndex.from_frame(extra[key]).isin(seen)]
    out = pd.concat([base, extra], ignore_index=True)
    return out.sort_values(key, kind="stable").reset_index(drop=True)


def cutoff_close(candles: pd.DataFrame, cutoff: pd.Timestamp) -> float:
    """Giá đóng cửa của nến ngày tại cutoff (nếu thiếu thì nến gần nhất trước đó; không có thì NaN)."""
    before = candles[candles["ts"] <= cutoff].sort_values("ts")
    return float(before["close"].iloc[-1]) if len(before) else math.nan


def window_stats(candles: pd.DataFrame, cutoff: pd.Timestamp, horizon_days: int) -> tuple[float, int]:
    """(mức giảm sâu nhất của close so với close tại cutoff, số nến trong (cutoff, cutoff+H]).

    Mức giảm là số âm, ví dụ -0,85 nghĩa là giá thấp nhất chỉ còn 15% giá tại cutoff. NaN nếu không có nến.
    """
    end = cutoff + pd.Timedelta(days=horizon_days)
    window = candles[(candles["ts"] > cutoff) & (candles["ts"] <= end)]
    base = cutoff_close(candles, cutoff)
    if len(window) == 0 or not base or math.isnan(base):
        return math.nan, len(window)
    return float(window["close"].min() / base - 1.0), len(window)


def silent_gap_days(candles: pd.DataFrame, cutoff: pd.Timestamp, horizon_days: int) -> int:
    """Đoạn ngày lịch LIÊN TIẾP dài nhất không có nến ngày trong (cutoff, cutoff + H], tính cả đoạn từ nến cuối đến hết cửa sổ.

    Dùng cho nhãn biến thể độ nhạy (label_silent14), KHÔNG phải target chính. Ngày lịch UTC.
    """
    days = {d.normalize() for d in pd.to_datetime(candles["ts"], utc=True)}
    start = pd.Timestamp(cutoff).normalize()
    best = run = 0
    for i in range(1, horizon_days + 1):
        if start + pd.Timedelta(days=i) in days:
            run = 0
        else:
            run += 1
            best = max(best, run)
    return best


def make_label(min_drop: float, n_window: int, rug_confirmed: bool, severe_drop: float) -> float:
    """1.0 / 0.0, hoặc NaN nếu cửa sổ nhãn không có nến. `severe_drop` dương (0,80 = giảm >= 80%)."""
    if n_window == 0 or math.isnan(min_drop):
        return math.nan
    return 1.0 if (rug_confirmed or min_drop <= -severe_drop) else 0.0


def make_label_silent(main_label: float, n_window: int, gap_days: int, silent_days: int) -> float:
    """Nhãn biến thể: nhãn chính dương HOẶC có đoạn im lặng >= silent_days. NaN nếu không có nến trong cửa sổ (như nhãn chính)."""
    if n_window == 0 or math.isnan(main_label):
        return math.nan
    return 1.0 if (main_label == 1.0 or gap_days >= silent_days) else 0.0


def build_labels(tokens: pd.DataFrame, candles_by_pool: dict[str, pd.DataFrame], rug_confirmed: set[str],
                 horizon_days: int, severe_drop: float, silent_days: int | None = None) -> pd.DataFrame:
    """Gán nhãn cho từng token (cột chain, pool_address, cutoff). Trả bảng: min_drop, n_window, label."""
    rows = []
    empty = pd.DataFrame({"ts": pd.to_datetime([], utc=True), "close": []})
    for tok in tokens.itertuples():
        candles = candles_by_pool.get(tok.pool_address, empty)
        drop, n = window_stats(candles, pd.Timestamp(tok.cutoff), horizon_days)
        rug = tok.pool_address in rug_confirmed
        row = {"chain": tok.chain, "pool_address": tok.pool_address, "label_min_drop": drop,
               "label_n_candles": n, "label_rug_confirmed": rug,
               "label": make_label(drop, n, rug, severe_drop)}
        if silent_days is not None:
            cut = pd.Timestamp(tok.cutoff)
            gap = silent_gap_days(candles, cut, horizon_days)
            end = cut + pd.Timedelta(days=horizon_days)
            win = candles[(candles["ts"] > cut) & (candles["ts"] <= end)].sort_values("ts")
            base = cutoff_close(candles, cut)
            row.update({"label_silent_gap_days": gap, "label_silent14": make_label_silent(row["label"], n, gap, silent_days),
                        "label_last_close_over_cutoff": float(win["close"].iloc[-1] / base) if len(win) and base else math.nan})
        rows.append(row)
    return pd.DataFrame(rows)


def label_check(labels: pd.DataFrame, expected: dict) -> dict:
    """So số ca dương/số token có nhãn với con số cổng đã chốt (PLAN Mục 7). Trả {ok, actual, expected}."""
    lab = labels.dropna(subset=["label"])
    actual = {"total": int(len(lab)), "positives": int(lab["label"].sum()),
              "by_chain": {c: [int(g["label"].sum()), int(len(g))] for c, g in lab.groupby("chain")}}
    want = {"total": int(expected["total_labeled"]), "positives": int(expected["positives"]),
            "by_chain": {c: list(map(int, v)) for c, v in expected["by_chain"].items()}}
    return {"ok": actual == want, "actual": actual, "expected": want}
