"""Logic chọn nhóm C (token tham chiếu): gán cutoff ngẫu nhiên và lọc tiêu chí.

Mọi ngưỡng đọc từ `configs/split.yaml` (đề xuất, không phải từ paper). Chống rò rỉ tương lai:
kiểm tra hoạt động/độ phủ chỉ dùng nến có ngày <= cutoff.
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Any, Iterable

from .sampling import _day, active_volume

SETS = ("train", "validation", "test")


def set_days(name: str, split: dict[str, Any]) -> list[date]:
    """Mọi ngày cutoff hợp lệ của một tập (gồm hai đầu); không bao giờ nằm trong khoảng đệm."""
    bounds = split["sets"][name]
    first, last = _day(bounds["cutoff_start"]), _day(bounds["cutoff_end"])
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def draw_cutoff(rng: random.Random, remaining: dict[str, int], split: dict[str, Any]) -> tuple[str, date]:
    """Chọn tập có trọng số = số ca còn thiếu, rồi một ngày đều trong tập đó. Cần ít nhất một tập còn thiếu."""
    names = [n for n in SETS if remaining.get(n, 0) > 0]
    if not names:
        raise ValueError("Không còn quota nào.")
    chosen = rng.choices(names, weights=[remaining[n] for n in names])[0]
    return chosen, rng.choice(set_days(chosen, split))


def evaluate(candles: Iterable[dict[str, Any]], cutoff: date, pool: dict[str, Any],
             split: dict[str, Any]) -> tuple[bool, list[str], dict[str, float]]:
    """Kiểm tra tiêu chí nhóm C. `pool` cần `created` (date) và `liquidity_usd` (float | None).

    Trả (đạt, danh sách lý do loại, số đo). Chỉ nến <= cutoff được dùng.
    """
    cfg, sampling = split["group_c"], split["sampling"]
    data_start = _day(split["data_start"])
    reasons: list[str] = []
    limit = data_start - timedelta(days=int(cfg["pool_created_before_data_start_days"]))
    if pool.get("created") is None or pool["created"] > limit:
        reasons.append("pool_too_new_or_unknown")
    liquidity = pool.get("liquidity_usd")
    if liquidity is None or liquidity < float(cfg["min_pool_liquidity_usd"]):
        reasons.append("low_liquidity")
    rows = [c for c in candles if data_start <= _day(c["ts"]) <= cutoff]
    expected = (cutoff - data_start).days + 1
    days = {_day(c["ts"]) for c in rows if c.get("close") not in (None, "")}
    coverage = len(days) / expected
    if coverage < float(cfg["min_candle_coverage"]):
        reasons.append("candle_gap")
    mean_volume = active_volume(rows, cutoff, int(sampling["active_window_days"]))
    if mean_volume < float(cfg["min_active_mean_volume_usd"]):
        reasons.append("inactive_at_cutoff")
    return not reasons, reasons, {"coverage": coverage, "active_volume_usd": mean_volume}
