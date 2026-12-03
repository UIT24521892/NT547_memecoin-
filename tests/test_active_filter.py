"""Hàm đếm của scripts/active_filter_sensitivity.py trên 6 token giả (kết quả tính tay)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "active_filter_sensitivity.py"
spec = importlib.util.spec_from_file_location("active_filter_script", SCRIPT)
af = importlib.util.module_from_spec(spec)
spec.loader.exec_module(af)


def _tokens() -> pd.DataFrame:
    return pd.DataFrame({
        "active_volume_usd": [50.0, 500.0, 1000.0, 5000.0, 20000.0, 20000.0],
        "pre_cutoff_drop_from_peak": [-0.95, -0.85, -0.1, -0.8, -0.5, -0.3],
        "min_close_drop": [-0.9, -0.5, -0.8, -0.2, -0.79, -0.99],
        "rug_pull_day": [None, None, None, None, None, "2026-07-08"],
        "label_status": ["ok", "ok", "ok", "ok", "ok", "no_candle_in_window"],
        "group_a": [False, True, False, True, False, False],
    })


def test_nguong_100_giu_5_token_va_bien_1000_tinh_ca_dung_1000() -> None:
    t = _tokens()
    assert af.summarize(t, 100)["n_pass"] == 5
    assert af.summarize(t, 1000)["n_pass"] == 4  # 1000 >= 1000 được tính
    assert af.summarize(t, 10000)["n_pass"] == 2


def test_dem_sup_truoc_cutoff_va_ca_duong_ngưỡng_1000() -> None:
    r = af.summarize(_tokens(), 1000)
    # đạt: token 2,3,4,5. Sụp trước cutoff (<= -0,8): chỉ token 4 (-0,8 tính biên) => 1
    assert r["n_pre_collapse"] == 1
    # nhãn ok trong 4 token đạt: 2,3,4 (token 5 thiếu nến, bị tách); dương: token 2 (-0,8) => 1
    assert (r["n_label_ok"], r["n_positive"]) == (3, 1)
    assert r["positive_rate"] == pytest.approx(1 / 3)
    assert r["n_group_a_eligible"] == 1


def test_rug_pull_van_la_ca_duong_nhung_thieu_nhan_thi_tach_khoi_mau_so() -> None:
    t = _tokens()
    t.loc[5, "label_status"] = "ok"
    r = af.summarize(t, 10000)
    assert (r["n_label_ok"], r["n_positive"]) == (2, 1)  # token 6 dương nhờ rug_pull_day và -0,99


def test_khong_token_nao_dat_thi_tra_nan_khong_loi() -> None:
    r = af.summarize(_tokens(), 1e9)
    assert r["n_pass"] == 0 and r["positive_rate"] != r["positive_rate"]


def test_wilson_bien() -> None:
    lo, hi = af.wilson(0, 10)
    assert lo == pytest.approx(0, abs=1e-9) and 0.25 < hi < 0.31
    lo, hi = af.wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-3) and hi == pytest.approx(0.7634, abs=1e-3)
    assert af.wilson(0, 0)[0] != af.wilson(0, 0)[0]


def test_sup_tu_dinh_high_tinh_rieng_voi_dinh_close() -> None:
    t = _tokens()
    t["pre_cutoff_drop_from_peak_high"] = [-0.99, -0.9, -0.5, -0.85, -0.6, -0.9]
    r = af.summarize(t, 1000)  # token 2,3,4,5
    assert r["n_pre_collapse"] == 1  # đỉnh close: chỉ token 4 (-0,8)
    assert r["n_pre_collapse_high"] == 2  # đỉnh high: token 2 (-0,9) và 4 (-0,85)


def test_bang_dai_volume_trung_vi_nen_va_ca_duong() -> None:
    t = _tokens()
    t["candles_in_window"] = [4, 8, 12, 20, 24, 30]
    b = af.band_table(t, (100.0, 1000.0, 10000.0))
    assert list(b["n_label_ok"]) == [1, 1, 2, 1]  # token 6 thiếu nhãn bị tách; dải 10000+ chỉ còn token 5
    assert list(b["n_positive"]) == [1, 0, 1, 0]  # [0,100): token 1 (-0,9); [100,1000): token 2 (-0,5) không; [1000,10000): token 3 (-0,8) có, token 4 không
