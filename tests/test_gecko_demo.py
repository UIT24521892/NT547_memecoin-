"""Nến qua CoinGecko Demo khi thiếu cache keyless (thêm 2026-12-04) — dữ liệu giả, không gọi mạng."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from memecoin.collect.http import HttpClient
from memecoin.collect.ohlcv import GeckoTerminal

DAY = 86400
START = 1_780_000_000 // DAY * DAY
CANDLES = [[START + DAY, 1.0, 2.0, 0.5, 1.5, 100.0], [START, 1.0, 1.0, 1.0, 1.0, 50.0]]
CONFIG = {"base_url": "https://keyless.invalid/api/v2", "max_candles_per_request": 1000,
          "lookback_days_free": 100000,
          "demo_api": {"base_url": "https://demo.invalid/api/v3/onchain", "header": "x-cg-demo-api-key"}}
SECRET = "CG-secret-123"


class Reply:
    status_code = 200
    headers: dict[str, str] = {}

    def __init__(self) -> None:
        self.payload = {"data": {"attributes": {"ohlcv_list": CANDLES}}}
        self.content = json.dumps(self.payload).encode()

    def json(self) -> Any:
        return self.payload


class Session:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, str]]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> Reply:
        self.calls.append((url, kwargs["headers"]))
        return Reply()


def make(tmp_path: Path, with_demo: bool) -> tuple[GeckoTerminal, Session, Session]:
    keyless_s, demo_s = Session(), Session()
    keyless = HttpClient(tmp_path, "geckoterminal", 1000, session=keyless_s, sleep=lambda _: None)
    demo = HttpClient(tmp_path, "coingecko_demo", 1000, session=demo_s, sleep=lambda _: None,
                      headers={"x-cg-demo-api-key": SECRET}) if with_demo else None
    return GeckoTerminal(keyless, CONFIG, demo=demo), keyless_s, demo_s


def collect(gecko: GeckoTerminal) -> list[dict[str, Any]]:
    rows, _ = gecko.collect("solana", "PoolX", "TokenX", "day", START, START + 2 * DAY, now=START + 10 * DAY)
    return rows


def test_thieu_cache_thi_goi_demo_kem_header(tmp_path: Path) -> None:
    gecko, keyless_s, demo_s = make(tmp_path, with_demo=True)
    rows = collect(gecko)
    assert len(rows) == 2 and keyless_s.calls == []
    url, headers = demo_s.calls[0]
    assert url.startswith("https://demo.invalid/api/v3/onchain/networks/solana/pools/PoolX/ohlcv/day")
    assert headers["x-cg-demo-api-key"] == SECRET


def test_co_cache_keyless_thi_khong_goi_mang(tmp_path: Path) -> None:
    # Ca âm: đã có cache keyless (như 5.675 pool đã sàng lọc) → replay không tốn lần gọi Demo nào.
    gecko, keyless_s, _ = make(tmp_path, with_demo=False)
    first = collect(gecko)
    assert len(keyless_s.calls) == 1
    gecko2, keyless_s2, demo_s2 = make(tmp_path, with_demo=True)
    again = collect(gecko2)
    assert keyless_s2.calls == [] and demo_s2.calls == []
    assert [r["close"] for r in again] == [r["close"] for r in first]


def test_key_khong_nam_trong_metadata_hay_cache(tmp_path: Path) -> None:
    gecko, _, _ = make(tmp_path, with_demo=True)
    collect(gecko)
    for path in (tmp_path / "data").rglob("*.json"):
        assert SECRET not in path.read_text(encoding="utf-8")
