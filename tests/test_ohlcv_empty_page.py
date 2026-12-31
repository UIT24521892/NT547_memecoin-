"""Trang nến rỗng giữa khoảng trống giao dịch không được coi là hết lịch sử (sửa 2026-12-04) — dữ liệu giả."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from memecoin.collect.common import iso_time
from memecoin.collect.http import HttpClient
from memecoin.collect.ohlcv import GeckoTerminal

HOUR, DAY = 3600, 86400
BASE = 1_780_000_000 // DAY * DAY
CONFIG = {"base_url": "https://keyless.invalid/api/v2", "max_candles_per_request": 1000,
          "lookback_days_free": 100000, "empty_page_step_candles": 1000}


class Reply:
    status_code = 200
    headers: dict[str, str] = {}

    def __init__(self, candles: list[list[float]]) -> None:
        self.payload = {"data": {"attributes": {"ohlcv_list": candles}}}
        self.content = json.dumps(self.payload).encode()

    def json(self) -> Any:
        return self.payload


class Source:
    """Giả lập nguồn: chỉ trả nến trong `window` giờ phía trước before_timestamp (như nguồn thật)."""

    def __init__(self, stamps: list[int], window: int) -> None:
        self.stamps, self.window, self.befores = stamps, window, []

    def request(self, method: str, url: str, **kwargs: Any) -> Reply:
        before = kwargs["params"]["before_timestamp"]
        self.befores.append(before)
        step = HOUR if url.endswith("/hour") else DAY
        got = sorted((t for t in self.stamps if before - self.window * step <= t < before), reverse=True)
        return Reply([[t, 1.0, 1.0, 1.0, 1.0, 10.0] for t in got[:1000]])


def run(tmp_path: Path, stamps: list[int], window: int, tf: str, start: int, end: int, **kw: Any):
    src = Source(stamps, window)
    gecko = GeckoTerminal(HttpClient(tmp_path, "geckoterminal", 1000, session=src, sleep=lambda _: None), {**CONFIG, **kw})
    rows, report = gecko.collect("solana", "PoolX", "TokenX", tf, start, end, now=end + 10 * DAY, **({"max_pages": kw["mp"]} if "mp" in kw else {}))
    return rows, report, src


def test_trang_rong_giua_khoang_trong_van_thu_nen_cu(tmp_path: Path) -> None:
    # Nến cũ ở giờ 10..20, nến mới ở giờ 3000; khoảng trống 2.900 giờ > cửa sổ 1.357.
    start, end = BASE, BASE + 4000 * HOUR
    old = [start + h * HOUR for h in range(10, 21)]
    rows, report, src = run(tmp_path, old + [start + 3000 * HOUR], 1357, "hour", start, end)
    assert len(rows) == 12 and report["first_ts"] == iso_time(start + 10 * HOUR)
    assert report["stop_reason"] == "provider_exhausted" and len(src.befores) >= 4


def test_trang_rong_lien_tiep_toi_qua_start_dung_dung_so_lan(tmp_path: Path) -> None:
    start, end = BASE, BASE + 3500 * HOUR
    rows, report, src = run(tmp_path, [], 1357, "hour", start, end)
    # cursor đầu = end-1; lùi 1000 giờ mỗi lần: 3500 → 2500 → 1500 → 500 → <0: 4 lần gọi rồi dừng.
    assert rows == [] and report["stop_reason"] == "provider_exhausted" and len(src.befores) == 4


def test_nen_ngay_trang_rong_dung_ngay(tmp_path: Path) -> None:
    start, end = BASE, BASE + 30 * DAY
    rows, report, src = run(tmp_path, [], 1357, "day", start, end)
    assert rows == [] and report["stop_reason"] == "provider_exhausted" and len(src.befores) == 1


def test_max_pages_van_chan(tmp_path: Path) -> None:
    start, end = BASE, BASE + 30000 * HOUR
    _, report, src = run(tmp_path, [], 1357, "hour", start, end, mp=3)
    assert report["stop_reason"] == "page_limit" and len(src.befores) == 3
