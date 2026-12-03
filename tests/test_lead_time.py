"""Hàm tính của scripts/analyze_lead_time.py trên dữ liệu giả nhỏ (ca dương và âm tính tay)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "analyze_lead_time.py"
spec = importlib.util.spec_from_file_location("analyze_lead_time_script", SCRIPT)
lt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lt)

CUT = pd.Timestamp("2026-07-01", tz="UTC")


def _daily(closes: dict[str, float]) -> pd.DataFrame:
    return pd.DataFrame({"ts": pd.to_datetime(list(closes), utc=True), "close": list(closes.values())})


def test_sup_dau_tien_la_ngay_close_le_20_phan_tram_cutoff() -> None:
    d = _daily({"2026-07-01": 1.0, "2026-07-02": 0.5, "2026-07-05": 0.2, "2026-07-06": 0.05})
    day, kind = lt.collapse_day(d, CUT, 30)
    assert day == pd.Timestamp("2026-07-05", tz="UTC") and kind == "price_drop"  # 0,2 <= 0,2 (biên tính)


def test_khong_sup_khi_chi_giam_79_phan_tram() -> None:
    d = _daily({"2026-07-01": 1.0, "2026-07-10": 0.21})
    assert lt.collapse_day(d, CUT, 30) == (None, "none")


def test_nen_ngoai_cua_so_30_ngay_khong_tinh() -> None:
    d = _daily({"2026-07-01": 1.0, "2026-07-31": 0.1, "2026-08-05": 0.01})
    day, _ = lt.collapse_day(d, CUT, 30)
    assert day == pd.Timestamp("2026-07-31", tz="UTC")  # ngày cutoff+30 tính; 08-05 không
    d2 = _daily({"2026-07-01": 1.0, "2026-08-01": 0.1})
    assert lt.collapse_day(d2, CUT, 30)[0] is None


def test_nen_cua_chinh_ngay_cutoff_khong_phai_su_kien() -> None:
    d = _daily({"2026-06-20": 5.0, "2026-07-01": 1.0, "2026-07-02": 0.9})
    assert lt.collapse_day(d, CUT, 30)[0] is None  # sụp trước cutoff không tính


def test_thieu_nen_cutoff() -> None:
    d = _daily({"2026-06-30": 1.0, "2026-07-02": 0.01})
    assert lt.collapse_day(d, CUT, 30) == (None, "no_cutoff_close")


def test_rug_pull_som_hon_thi_lay_ngay_rug() -> None:
    d = _daily({"2026-07-01": 1.0, "2026-07-09": 0.1})
    day, kind = lt.collapse_day(d, CUT, 30, rug_day=pd.Timestamp("2026-07-04", tz="UTC"))
    assert (day, kind) == (pd.Timestamp("2026-07-04", tz="UTC"), "rug_pull")


def test_first_signal_bo_ngay_sau_cutoff() -> None:
    days = [pd.Timestamp("2026-06-20", tz="UTC"), pd.Timestamp("2026-06-25", tz="UTC"), pd.Timestamp("2026-07-03", tz="UTC")]
    assert lt.first_signal(days, CUT) == pd.Timestamp("2026-06-20", tz="UTC")
    assert lt.first_signal([pd.Timestamp("2026-07-03", tz="UTC")], CUT) is None
    assert lt.first_signal([CUT], CUT) == CUT  # ngày cutoff được phép


def test_hai_nhan_hai_dung_tay() -> None:
    has = pd.Series([True, True, False, False, True, False, False, False])
    pos = pd.Series([True, True, True, False, False, False, False, False])
    r = lt.two_by_two(has, pos)
    assert (r["pos_with"], r["pos_without"], r["neg_with"], r["neg_without"]) == (2, 1, 1, 4)
    assert r["fisher_p"] == pytest.approx(26 / 56, abs=1e-9)  # (15+1+10)/56: các bảng có xác suất <= 15/56, tính tay


def test_hai_nhan_phan_biet_ro_cho_p_nho() -> None:
    has = pd.Series([True] * 6 + [False] * 6)
    pos = pd.Series([True] * 6 + [False] * 6)
    assert lt.two_by_two(has, pos)["fisher_p"] < 0.01


def test_hai_nhan_thieu_nhom_tra_nan() -> None:
    r = lt.two_by_two(pd.Series([True, False]), pd.Series([False, False]))
    assert r["fisher_p"] != r["fisher_p"]  # NaN


def test_rug_pull_trung_ngay_sup_ghi_nhan_rieng() -> None:
    d = _daily({"2026-07-01": 1.0, "2026-07-04": 0.1})
    day, kind = lt.collapse_day(d, CUT, 30, rug_day=pd.Timestamp("2026-07-04", tz="UTC"))
    assert (day, kind) == (pd.Timestamp("2026-07-04", tz="UTC"), "price_drop_and_rug_pull")


def test_rug_pull_ngoai_cua_so_khong_tinh() -> None:
    d = _daily({"2026-07-01": 1.0, "2026-07-10": 0.9})
    assert lt.collapse_day(d, CUT, 30, rug_day=pd.Timestamp("2026-08-15", tz="UTC")) == (None, "none")
    assert lt.collapse_day(d, CUT, 30, rug_day=pd.Timestamp("2026-06-20", tz="UTC")) == (None, "none")


def test_ca_duong_chi_nho_rug_pull() -> None:
    d = _daily({"2026-07-01": 1.0, "2026-07-10": 0.9})  # giá không giảm 80%
    day, kind = lt.collapse_day(d, CUT, 30, rug_day=pd.Timestamp("2026-07-06", tz="UTC"))
    assert (day, kind) == (pd.Timestamp("2026-07-06", tz="UTC"), "rug_pull")


def test_nen_ngay_trung_lay_ban_ghi_cuoi() -> None:
    d = pd.DataFrame({"ts": pd.to_datetime(["2026-07-01", "2026-07-01", "2026-07-03"], utc=True), "close": [5.0, 1.0, 0.1]})
    assert lt.collapse_day(d, CUT, 30)[0] == pd.Timestamp("2026-07-03", tz="UTC")


def test_nen_gio_chi_sau_cutoff_thi_khong_xet_duoc_pump_dump() -> None:
    hourly = pd.DataFrame({"ts": pd.to_datetime(["2026-10-09 00:00", "2026-10-09 01:00"], utc=True),
                           "close": [1.0, 1.1], "volume_usd": [5.0, 6.0]})
    assert len(lt.hourly_as_of(hourly, CUT)) == 0 and len(lt.hourly_as_of(None, CUT)) == 0
    hourly.loc[0, "ts"] = pd.Timestamp("2026-07-01 23:00", tz="UTC")  # trong ngày cutoff: còn tính
    assert len(lt.hourly_as_of(hourly, CUT)) == 1


def test_hai_nhan_khong_ai_co_dau_hieu_tra_nan() -> None:
    r = lt.two_by_two(pd.Series([False, False, False]), pd.Series([True, False, False]))
    assert r["fisher_p"] != r["fisher_p"]
