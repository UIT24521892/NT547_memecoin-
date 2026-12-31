"""Kiểm tra thu OHLCV mẫu: cửa sổ theo đợt, phân trang, khử trùng, đợt 2 không đè đợt 1.
Dữ liệu giả lập chỉ dùng trong test."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from memecoin.collect.common import midnight
from memecoin.collect.ohlcv import GeckoTerminal
from memecoin.collect.sample_ohlcv import dedupe, load_sample, merge_rounds, part_paths, plan_window

NOW = midnight("2026-11-19") + 5000
KW = dict(lookback_days=180, feature_days=14, now=NOW, round_end="2026-11-19",
          day_start="2026-11-12", hour_start="2026-11-19")


def test_round1_window_starts_14_days_before_cutoff_and_clips_at_free_window() -> None:
    start, end, clipped = plan_window("2026-07-01", "hour", 1, **KW)
    assert start == midnight("2026-06-17") and end == midnight("2026-11-19") and not clipped
    # cutoff sớm: đầu cửa sổ bị cửa sổ 180 ngày cắt và phải được đánh dấu
    # (2026-11-19 còn phủ được 2026-05-26; vài ngày sau thì mất)
    assert not plan_window("2026-06-09", "hour", 1, **KW)[2]
    start, _, clipped = plan_window("2026-06-09", "hour", 1, **{**KW, "now": midnight("2026-11-25")})
    assert clipped and start > midnight("2026-05-26")


def test_round2_adds_after_round1_and_day_starts_after_screening() -> None:
    kw = {**KW, "round_end": "2026-11-23"}
    assert plan_window("2026-07-01", "hour", 2, **kw)[:2] == (midnight("2026-11-19"), midnight("2026-11-23"))
    assert plan_window("2026-07-01", "day", 2, **kw)[0] == midnight("2026-11-12")
    assert plan_window("2026-07-01", "hour", 2, **{**kw, "round_end": "2026-11-19"}) is None


def test_merge_keeps_earlier_round_never_overwritten() -> None:
    a = {"chain": "base", "pool_address": "p", "timeframe": "hour", "ts": "t1", "close": 1.0}
    b = {**a, "close": 999.0}
    c = {**a, "ts": "t2", "close": 2.0}
    rows, dropped = merge_rounds([[a], [b, c]])
    assert dropped == 1 and [r["close"] for r in rows] == [1.0, 2.0]
    assert len(dedupe([a, b, c])) == 2


def test_load_sample_sorted_by_cutoff_and_dedup(tmp_path: Path) -> None:
    f = tmp_path / "s.csv"
    f.write_text("chain,pool_address,token_address,cutoff,split,selected_group\n"
                 "base,0xAB,0xCD,2026-08-01,validation,B\nbase,0xab,0xcd,2026-08-01,validation,B\n"
                 "solana,Pool1,Tok1,2026-06-10,train,A\n", encoding="utf-8")
    rows = load_sample([f, tmp_path / "khong_co.csv"])
    assert [r["cutoff"] for r in rows] == ["2026-06-10", "2026-08-01"] and rows[1]["pool_address"] == "0xab"
    assert part_paths(tmp_path, "hour", "base", "0xab")[1].name == "base__0xab.meta.json"


class FakeClient:
    """Trả các trang nến hạ dần; trang ngắn (< limit) vẫn phải đi tiếp."""
    offline = True

    def __init__(self, pages: list[list[int]]) -> None:
        self.pages, self.calls = pages, 0

    def request(self, method: str, url: str, params: dict[str, Any] | None = None) -> Any:
        page = self.pages[self.calls] if self.calls < len(self.pages) else []
        self.calls += 1
        candles = [[t, 1, 1, 1, 1, 5] for t in page]
        return type("R", (), {"data": {"data": {"attributes": {"ohlcv_list": candles}}},
                              "raw_ref": f"ref{self.calls}", "collected_at": "x"})()


def test_short_page_continues_then_empty_page_stops() -> None:
    end = midnight("2026-11-19")
    hours = [end - 3600 * k for k in range(1, 401)]
    client = FakeClient([hours[:100], hours[100:250], []])
    gecko = GeckoTerminal(client, {"base_url": "u", "max_candles_per_request": 1000, "lookback_days_free": 180})  # type: ignore[arg-type]
    rows, rep = gecko.collect("base", "0xP", "0xT", "hour", end - 3600 * 1000, end, max_pages=10, now=end + 10)
    # Sau trang rỗng thứ nhất còn lùi 1 bước mặc định 500 giờ (sửa 2026-12-04) rồi mới qua start: 3 + 1 lần gọi.
    assert client.calls == 4 and rep["stop_reason"] == "provider_exhausted" and len(rows) == 250
    assert rep["missing_intervals"] == 1000 - 250   # thiếu được giữ, không điền 0
