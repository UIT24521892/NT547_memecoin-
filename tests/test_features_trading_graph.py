"""Feature trading graph: ví dụ tính tay trên swap giả (chỉ dùng trong test)."""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest
import yaml

from memecoin.features.trading_graph import trading_graph_features

TH = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "thresholds.yaml").read_text(encoding="utf-8"))
CUTOFF = "2026-06-10"


def swap(day: str, trader: str, side: str, quote: float, hour: int = 12, quote_mint: str = "SOL") -> dict:
    return {"block_time": f"{day}T{hour:02d}:00:00+00:00", "trader": trader, "side": side,
            "amount_quote": quote, "quote_mint": quote_mint}


def frame(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["block_time", "trader", "side", "amount_quote", "quote_mint"])


# Ví W tự mua bán cân bằng (kiểu wash); ví R chỉ mua.
WASHY = frame([
    swap("2026-06-09", "W", "buy", 40), swap("2026-06-09", "W", "sell", 40),
    swap("2026-06-10", "R", "buy", 20, hour=23),
    swap("2026-06-03", "OLD", "buy", 1000),           # trước cửa sổ 04..10
    swap("2026-06-11", "LATE", "sell", 5000, hour=0),  # sau cutoff
])


def test_ca_dương_tính_tính_tay() -> None:
    f = trading_graph_features(WASHY, CUTOFF, TH, window_complete=True, volume_usd_window=4000.0)
    assert f["tg_available"] == 1 and f["tg_window_incomplete"] == 0
    assert f["tg_n_swaps_7d"] == 3 and f["tg_n_traders_7d"] == 2
    assert f["tg_buy_ratio_7d"] == pytest.approx(60 / 100)
    assert f["tg_top1_volume_share"] == pytest.approx(0.8)
    assert f["tg_top5_volume_share"] == pytest.approx(1.0)
    assert f["tg_trader_hhi"] == pytest.approx(0.8**2 + 0.2**2)
    assert f["tg_two_sided_volume_share"] == pytest.approx(0.8)
    assert f["tg_zero_risk_volume_share"] == pytest.approx(0.8)
    assert f["tg_traders_per_kusd"] == pytest.approx(2 / 4)
    assert f["max_input_ts"] == pd.Timestamp("2026-06-10T23:00:00+00:00")


def test_ca_âm_tính_nhiều_ví_một_chiều() -> None:
    rows = [swap("2026-06-08", f"T{i}", "buy" if i % 2 else "sell", 10) for i in range(10)]
    f = trading_graph_features(frame(rows), CUTOFF, TH, window_complete=True)
    assert f["tg_two_sided_volume_share"] == 0.0 and f["tg_zero_risk_volume_share"] == 0.0
    assert f["tg_top1_volume_share"] == pytest.approx(0.1)
    assert f["tg_buy_ratio_7d"] == pytest.approx(0.5)
    assert math.isnan(f["tg_traders_per_kusd"])        # không đưa volume USD thì để trống


def test_mua_bán_khác_ngày_không_tính_là_hai_chiều() -> None:
    rows = [swap("2026-06-08", "A", "buy", 10), swap("2026-06-09", "A", "sell", 10)]
    f = trading_graph_features(frame(rows), CUTOFF, TH, window_complete=True)
    assert f["tg_two_sided_volume_share"] == 0.0


def test_mua_bán_lệch_quá_2_phần_trăm_là_hai_chiều_nhưng_không_zero_risk() -> None:
    rows = [swap("2026-06-08", "A", "buy", 100), swap("2026-06-08", "A", "sell", 80)]
    f = trading_graph_features(frame(rows), CUTOFF, TH, window_complete=True)
    assert f["tg_two_sided_volume_share"] == pytest.approx(1.0)
    assert f["tg_zero_risk_volume_share"] == 0.0


def test_cửa_sổ_chưa_đủ_hoặc_chưa_thu_thì_để_trống() -> None:
    for swaps, complete in ((WASHY, False), (None, True)):
        f = trading_graph_features(swaps, CUTOFF, TH, window_complete=complete)
        assert f["tg_available"] == 0
        for name in ("tg_n_swaps_7d", "tg_buy_ratio_7d", "tg_top1_volume_share", "tg_trader_hhi"):
            assert math.isnan(f[name]), name
    assert trading_graph_features(WASHY, CUTOFF, TH, window_complete=False)["tg_window_incomplete"] == 1


def test_đủ_cửa_sổ_nhưng_không_có_swap() -> None:
    f = trading_graph_features(WASHY.iloc[0:0], CUTOFF, TH, window_complete=True)
    assert f["tg_available"] == 1 and f["tg_n_swaps_7d"] == 0 and f["tg_n_traders_7d"] == 0
    assert math.isnan(f["tg_buy_ratio_7d"])            # 0/0: không xác định, không phải 0


def test_lẫn_nhiều_đồng_quote_thì_không_cộng_lượng() -> None:
    rows = [swap("2026-06-08", "A", "buy", 10), swap("2026-06-08", "B", "buy", 10, quote_mint="USDC")]
    f = trading_graph_features(frame(rows), CUTOFF, TH, window_complete=True)
    assert f["tg_mixed_quote"] == 1 and f["tg_n_traders_7d"] == 2
    assert math.isnan(f["tg_buy_ratio_7d"]) and math.isnan(f["tg_trader_hhi"])
