"""Số đo tập trung: kiểm bằng ví dụ tính tay (dữ liệu giả, chỉ dùng trong test)."""
from __future__ import annotations

import math

import pytest

from memecoin.features.concentration import gini, hhi, nakamoto, top_k_share

BALANCES = [50, 30, 15, 5]  # bốn holder nắm 50/30/15/5 trên tổng 100


def test_top_k_tính_tay() -> None:
    assert top_k_share(BALANCES, 1) == pytest.approx(0.5)
    assert top_k_share(BALANCES, 10) == pytest.approx(1.0)
    # mẫu số là tổng cung 200 (một nửa nằm ở địa chỉ đã bị loại, ví dụ pool)
    assert top_k_share(BALANCES, 2, total=200) == pytest.approx(0.4)


def test_hhi_tính_tay_và_hai_cực() -> None:
    assert hhi(BALANCES) == pytest.approx(0.25 + 0.09 + 0.0225 + 0.0025)
    assert hhi([7]) == pytest.approx(1.0)                 # một địa chỉ nắm hết
    assert hhi([1, 1, 1, 1]) == pytest.approx(0.25)       # chia đều cho 4


def test_gini_hai_cực_và_tính_tay() -> None:
    assert gini([5, 5, 5, 5]) == pytest.approx(0.0)       # ca âm tính: chia đều
    # tăng dần 5,15,30,50: 2*(5+30+90+200)/(4*100) - 5/4 = 0,375
    assert gini(BALANCES) == pytest.approx(0.375)
    assert gini([1] * 99 + [10**9]) > 0.98                # ca dương tính: gần như dồn vào một ví


def test_nakamoto() -> None:
    assert nakamoto(BALANCES, 0.5) == 2                   # 50% chưa "hơn 50%", cần thêm ví thứ hai
    assert nakamoto([60, 40], 0.5) == 1
    assert nakamoto([1] * 10, 0.5) == 6
    # các holder còn lại chỉ nắm 40% tổng cung nên không bao giờ vượt 50%
    assert nakamoto([20, 20], 0.5, total=100) is None


def test_bỏ_số_0_và_rỗng_trả_nan() -> None:
    assert top_k_share([0, 0, 10], 1) == pytest.approx(1.0)
    assert math.isnan(top_k_share([], 1)) and math.isnan(hhi([0])) and math.isnan(gini([]))
    assert nakamoto([], 0.5) is None


def test_số_nguyên_rất_lớn_không_mất_tỷ_lệ() -> None:
    big = [5 * 10**29, 3 * 10**29, 2 * 10**29]            # số dư raw 18 chữ số thập phân
    assert top_k_share(big, 1) == pytest.approx(0.5)
    assert hhi(big) == pytest.approx(0.38)


def test_dữ_liệu_sai_thì_báo_lỗi() -> None:
    with pytest.raises(ValueError):
        top_k_share([10, -1], 1)
    with pytest.raises(ValueError):
        hhi([60, 60], total=100)                          # tổng lớn hơn mẫu số
