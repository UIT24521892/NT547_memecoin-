"""Feature holder concentration: ví dụ tính tay trên snapshot giả (chỉ dùng trong test)."""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest
import yaml

from memecoin.features.holder import holder_features, holder_growth
from memecoin.indicators.wash_trading import LeakageError

TH = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "thresholds.yaml").read_text(encoding="utf-8"))
CUTOFF = "2026-06-10"
ZERO = "0x0000000000000000000000000000000000000000"
FLAGS = ["is_pool", "is_selected_pool", "is_hook", "is_burn", "is_creator", "is_factory", "is_contract", "is_known_cex"]


def snapshot(rows: list[tuple[str, int, str]], time: str = "2026-06-10T23:59:59+00:00") -> pd.DataFrame:
    """rows: (địa chỉ, số dư, cờ bật hoặc '')."""
    out = []
    for address, balance, flag in rows:
        row = {"address": address, "balance_raw": str(balance), "snapshot_time": time}
        row.update({name: str(name == flag) for name in FLAGS})
        out.append(row)
    return pd.DataFrame(out)


# Tổng cung 1.000: pool 400, ví đốt 100, bốn holder 250/150/75/25.
SNAP = snapshot([("0xpool", 400, "is_pool"), ("0xdead", 100, "is_burn"),
                 ("0xa", 250, "is_creator"), ("0xb", 150, ""), ("0xc", 75, ""), ("0xd", 25, "")])


def test_tính_tay_bỏ_pool_và_ví_đốt_khỏi_xếp_hạng() -> None:
    f = holder_features(SNAP, CUTOFF, TH, quality="exact")
    assert f["hc_available"] == 1 and f["hc_n_holders"] == 4
    assert f["hc_top1_share"] == pytest.approx(0.25)           # 250/1.000, không phải pool 400
    assert f["hc_top10_share"] == pytest.approx(0.5)
    assert f["hc_top10_gt_threshold"] == 1                     # 50% > 30% của paper
    assert f["hc_hhi"] == pytest.approx(0.25**2 + 0.15**2 + 0.075**2 + 0.025**2)
    assert f["hc_pool_share"] == pytest.approx(0.4) and f["hc_burn_share"] == pytest.approx(0.1)
    assert math.isnan(f["hc_nakamoto"])                        # 4 holder cộng lại đúng 50%, chưa "hơn 50%"
    assert f["hc_quality_approx"] == 0
    assert f["max_input_ts"] == pd.Timestamp("2026-06-10T23:59:59+00:00")


def test_ca_âm_tính_holder_phân_tán() -> None:
    spread = snapshot([("0xpool", 800, "is_pool")] + [(f"0x{i:02x}", 2, "") for i in range(100)])
    f = holder_features(spread, CUTOFF, TH, quality="approx")
    assert f["hc_top10_share"] == pytest.approx(0.02) and f["hc_top10_gt_threshold"] == 0
    assert f["hc_gini"] == pytest.approx(0.0) and f["hc_quality_approx"] == 1


def test_nakamoto_khi_holder_nắm_đa_số() -> None:
    f = holder_features(snapshot([("0xa", 40, ""), ("0xb", 35, ""), ("0xc", 25, "")]), CUTOFF, TH, quality="exact")
    assert f["hc_nakamoto"] == 2


def test_snapshot_bị_loại_hoặc_không_có_thì_để_trống() -> None:
    for snap, quality in ((SNAP, "reject"), (SNAP, "unchecked"), (None, "exact"), (SNAP.iloc[0:0], "exact")):
        f = holder_features(snap, CUTOFF, TH, quality=quality)
        assert f["hc_available"] == 0 and math.isnan(f["hc_top10_share"]) and math.isnan(f["hc_n_holders"])


def test_snapshot_chụp_sau_cutoff_thì_báo_lỗi() -> None:
    late = snapshot([("0xa", 10, "")], time="2026-06-11T00:00:00+00:00")
    with pytest.raises(LeakageError):
        holder_features(late, CUTOFF, TH, quality="exact")


def transfer(day: str, src: str, dst: str, amount: int) -> dict:
    ts = int(pd.Timestamp(f"{day}T12:00:00+00:00").timestamp())
    return {"block_ts": str(ts), "from_address": src, "to_address": dst, "amount_raw": str(amount)}


def test_tăng_trưởng_holder_3_ngày_và_bỏ_lệnh_sau_cutoff() -> None:
    transfers = pd.DataFrame([
        transfer("2026-06-04", ZERO, "0xpool", 1000),
        transfer("2026-06-05", "0xpool", "0xa", 100), transfer("2026-06-06", "0xpool", "0xb", 100),   # trước mốc 07/06
        transfer("2026-06-09", "0xpool", "0xc", 100), transfer("2026-06-10", "0xb", "0xd", 100),      # b bán hết cho d
        transfer("2026-06-11", "0xpool", "0xe", 100),                                                 # sau cutoff
    ])
    # hết 07/06: a, b = 2 holder; hết 10/06: a, c, d = 3 holder (pool không đếm)
    assert holder_growth(transfers, SNAP, CUTOFF, TH) == pytest.approx(3 / 2 - 1)
    assert holder_growth(transfers[:-1], SNAP, CUTOFF, TH) == pytest.approx(0.5)
    late_launch = pd.DataFrame([transfer("2026-06-09", ZERO, "0xa", 5)])
    assert math.isnan(holder_growth(late_launch, SNAP, CUTOFF, TH))   # 3 ngày trước chưa có holder nào


def test_tổng_số_dư_vượt_64_bit_không_tràn() -> None:
    big = 6 * 10**18                                   # mỗi số dư vừa 64 bit, tổng thì không
    f = holder_features(snapshot([("0xa", big, ""), ("0xb", big, ""), ("0xpool", big, "is_pool")]),
                        CUTOFF, TH, quality="exact")
    assert f["hc_top1_share"] == pytest.approx(1 / 3) and f["hc_pool_share"] == pytest.approx(1 / 3)
    assert f["hc_burn_share"] == 0.0
