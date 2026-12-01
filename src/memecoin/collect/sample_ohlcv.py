"""Thu nến giờ/ngày cho mẫu A/B/C đã chọn, theo đợt (round), chạy lại được.

Quy tắc: mỗi (token, timeframe) một file phần (`parts/`) + file meta; có meta nghĩa là đã xong, lần
chạy sau bỏ qua. Đợt 2 ghi sang thư mục khác, không sửa đợt 1. Nến thiếu giữ thiếu (không điền 0).
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .common import midnight
from .ohlcv import FIELDS, normalized_address

DAY = 86400
HEAD_FIELDS = FIELDS + ["round", "group", "split", "cutoff"]


def load_sample(paths: Iterable[Path]) -> list[dict[str, str]]:
    """Gộp selected.csv các chuỗi (+ nhóm C nếu có); khử trùng (chain, pool); sắp theo cutoff tăng dần
    (thứ tự chỉ dựa vào cutoff, không dựa vào kết quả nào), hoà thì theo chain, pool."""
    seen: dict[tuple[str, str], dict[str, str]] = {}
    for path in paths:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                chain = row["chain"]
                pool = normalized_address(chain, row["pool_address"])
                group = row.get("selected_group") or row.get("group") or ""
                seen.setdefault((chain, pool), {
                    "chain": chain, "pool_address": pool,
                    "token_address": normalized_address(chain, row["token_address"]),
                    "cutoff": row["cutoff"], "split": row.get("split", ""), "group": group})
    return sorted(seen.values(), key=lambda r: (r["cutoff"], r["chain"], r["pool_address"]))


def plan_window(cutoff: str, timeframe: str, round_no: int, *, lookback_days: int, feature_days: int,
                now: int, round_end: str, day_start: str, hour_start: str) -> tuple[int, int, bool] | None:
    """Trả (start, end, clipped) hoặc None nếu cửa sổ rỗng.

    Đợt 1: từ cutoff-14 ngày tới `round_end`. Đợt 2: ghi THÊM từ ngày kết thúc đợt 1 (hour_start/day_start)
    tới `round_end` của đợt 2. `clipped` = đầu cửa sổ bị cửa sổ 180 ngày của nguồn cắt.
    """
    end = midnight(round_end)
    floor = (now - lookback_days * DAY) // DAY * DAY + DAY      # ngày UTC đầy đủ đầu tiên còn lấy được
    if round_no == 1:
        wanted = midnight(cutoff) - feature_days * DAY
    else:
        wanted = midnight(day_start if timeframe == "day" else hour_start)
    start = max(wanted, floor)
    return None if start >= end else (start, end, start > wanted)


def part_paths(out: Path, timeframe: str, chain: str, pool: str) -> tuple[Path, Path]:
    stem = f"{chain}__{pool}"
    return out / "parts" / timeframe / f"{stem}.csv", out / "parts" / timeframe / f"{stem}.meta.json"


def merge_rounds(round_rows: list[list[dict[str, Any]]]) -> tuple[list[dict[str, Any]], int]:
    """Gộp các đợt theo thứ tự đợt; trùng (chain,pool,timeframe,ts) giữ bản của đợt SỚM hơn.
    Trả (hàng đã sắp, số hàng đợt sau bị bỏ vì trùng). Không bao giờ ghi đè đợt trước."""
    merged: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    dropped = 0
    for rows in round_rows:
        for row in rows:
            key = (row["chain"], row["pool_address"], row["timeframe"], row["ts"])
            if key in merged:
                dropped += 1
            else:
                merged[key] = row
    return [merged[k] for k in sorted(merged)], dropped


def dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Khử trùng nến trong một đợt (cùng khoá): giữ bản đầu tiên."""
    out, _ = merge_rounds([rows])
    return out


def utc_today() -> str:
    return datetime.now(timezone.utc).date().isoformat()
