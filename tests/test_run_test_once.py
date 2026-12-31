"""run_test_once: nạp nến nhãn đợt 1 + đợt 2 và chốt chặn coverage đợt 2 (dữ liệu giả, không đụng data/ thật)."""
import importlib.util
from pathlib import Path

import pandas as pd

spec = importlib.util.spec_from_file_location("rto", Path(__file__).resolve().parents[1] / "scripts/run_test_once.py")
rto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rto)

COLS = ["chain", "pool_address", "ts", "close"]


def test_load_label_candles_merges_rounds(tmp_path: Path) -> None:
    d1, d2, r2 = tmp_path / "d1.csv", tmp_path / "d2.csv", tmp_path / "r2.csv"
    d1.write_text("chain,pool_address,ts,close\nbase,A,2026-11-10T00:00:00+00:00,1.0\nbase,A,2026-11-11T00:00:00+00:00,2.0\n")
    d2.write_text("chain,pool_address,ts,close\nsolana,B,2026-11-11T00:00:00+00:00,3.0\n")
    r2.write_text("chain,pool_address,ts,timeframe,close\n"
                  "base,A,2026-11-11T00:00:00+00:00,day,99.0\n"      # trùng ngày: đợt 1 thắng
                  "base,A,2026-11-12T00:00:00+00:00,day,4.0\n"
                  "base,A,2026-11-12T05:00:00+00:00,hour,77.0\n")    # hour bị bỏ
    out = rto.load_label_candles(COLS, daily_paths=[d1, d2], round2_path=r2)
    assert str(out["ts"].dt.tz) == "UTC"
    a = out[out["pool_address"] == "A"]
    assert list(a["close"]) == [1.0, 2.0, 4.0]
    assert len(out) == 4 and "timeframe" not in out.columns


def series(pool: str, start: str = "2026-11-12", end: str = "2026-11-23", error=None, tf: str = "day") -> dict:
    return {"pool_address": pool, "timeframe": tf, "error": error, "requested_start": f"{start}T00:00:00+00:00",
            "requested_end_exclusive": f"{end}T00:00:00+00:00", "candles": 5}


LAST = pd.Timestamp("2026-11-11", tz="UTC")
TEST = pd.DataFrame({"pool_address": ["NEED", "OLD"], "cutoff": ["2026-10-23", "2026-09-01"]})   # NEED: cửa sổ tới 11-22


def test_gaps_pass_and_not_needed_ignored() -> None:
    assert rto.pools_needing_round2(TEST, LAST, 30) == {"NEED": pd.Timestamp("2026-11-22", tz="UTC")}
    assert rto.round2_coverage_gaps(TEST, [series("NEED")], LAST, 30) == []   # OLD không cần, không có series vẫn đạt


def test_gaps_fail_cases() -> None:
    assert rto.round2_coverage_gaps(TEST, [], LAST, 30) == ["NEED"]                                    # thiếu series
    assert rto.round2_coverage_gaps(TEST, [series("NEED", tf="hour")], LAST, 30) == ["NEED"]            # sai timeframe
    assert rto.round2_coverage_gaps(TEST, [series("NEED", error="HTTP 429")], LAST, 30) == ["NEED"]     # có lỗi
    assert rto.round2_coverage_gaps(TEST, [series("NEED", end="2026-11-22")], LAST, 30) == ["NEED"]     # chưa phủ ngày 11-22
    assert rto.round2_coverage_gaps(TEST, [series("NEED", start="2026-11-13")], LAST, 30) == ["NEED"]   # hở ngày 11-12


def test_candle_counts_by_day() -> None:
    ts = pd.DataFrame({"pool_address": ["NEED"], "ts": pd.to_datetime(["2026-11-15"], utc=True)})
    assert rto.round2_candle_counts(TEST, ts, LAST, 30) == {"tokens_need_round2": 1, "tokens_with_round2_candles": 1,
                                                            "tokens_no_candles_in_gap": 0}
    assert rto.round2_candle_counts(TEST, ts.iloc[0:0], LAST, 30)["tokens_no_candles_in_gap"] == 1


# ---------------- rule rug pull của token test cũng phải thấy nến đợt 2 ----------------

HEAD = "chain,pool_address,ts,close,volume_usd\n"
RUG_TEST = pd.DataFrame({"chain": ["base"], "pool_address": ["A"], "cutoff": ["2026-10-20"]})   # cửa sổ tới 11-19


def _rug_sources(tmp_path: Path, monkeypatch, later_volume: float) -> None:
    """Đợt 1 hết 11-11 (giá phẳng); đợt 2: sập -99,9% ngày 11-12, hai ngày sau có volume `later_volume`."""
    d1, r2 = tmp_path / "d1.csv", tmp_path / "r2.csv"
    d1.write_text(HEAD + "base,A,2026-11-10T00:00:00+00:00,1.0,1000\nbase,A,2026-11-11T00:00:00+00:00,1.0,1000\n")
    r2.write_text("chain,pool_address,ts,timeframe,close,volume_usd\n"
                  "base,A,2026-11-12T00:00:00+00:00,day,0.001,5000\n"
                  f"base,A,2026-11-13T00:00:00+00:00,day,0.001,{later_volume}\n"
                  f"base,A,2026-11-14T00:00:00+00:00,day,0.001,{later_volume}\n")
    monkeypatch.setattr(rto, "DAILY_SOURCES", [d1])
    monkeypatch.setattr(rto, "ROUND2_DAY", r2)


def test_rug_in_round2_part_is_confirmed(tmp_path: Path, monkeypatch) -> None:
    _rug_sources(tmp_path, monkeypatch, later_volume=1)          # 1 < 1% của 5000 → confirmed
    cfg = rto.load_config("thresholds.yaml")["rug_pull"]
    assert rto.test_rug_confirmed(RUG_TEST, 30, cfg) == {"A"}
    empty = tmp_path / "empty.csv"                               # chỉ đợt 1 (như code cũ): không thấy ngày sập
    empty.write_text("chain,pool_address,ts,timeframe,close,volume_usd\n")
    monkeypatch.setattr(rto, "ROUND2_DAY", empty)
    assert rto.test_rug_confirmed(RUG_TEST, 30, cfg) == set()


def test_rug_not_confirmed_when_volume_stays(tmp_path: Path, monkeypatch) -> None:
    _rug_sources(tmp_path, monkeypatch, later_volume=4000)       # volume không tắt → không phải rug pull
    assert rto.test_rug_confirmed(RUG_TEST, 30, rto.load_config("thresholds.yaml")["rug_pull"]) == set()
