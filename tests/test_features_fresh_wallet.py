"""Feature ví mới (fresh address): ví dụ tính tay trên dữ liệu giả (chỉ dùng trong test)."""
from __future__ import annotations

import math

import pandas as pd
import pytest

from memecoin.features.fresh_wallet import first_receipts, fresh_wallet_features, is_fresh, select_top_holders
from memecoin.indicators.wash_trading import LeakageError
from test_features_holder import TH, snapshot

CUTOFF = "2026-06-10"
DAY = 86400


def ts(text: str) -> int:
    return int(pd.Timestamp(text).timestamp())


def move(time: str, dst: str, amount: int = 1) -> dict:
    return {"block_ts": str(ts(time)), "from_address": "0xpool", "to_address": dst, "amount_raw": str(amount)}


# Tổng cung 1.000: pool 300, creator 100, contract 100 (router), bốn ví người 200/150/100/50.
SNAP = snapshot([("0xpool", 300, "is_pool"), ("0xcreator", 100, "is_creator"), ("0xrouter", 100, "is_contract"),
                 ("0xa", 200, ""), ("0xb", 150, ""), ("0xc", 100, ""), ("0xd", 50, "")])
MOVES = pd.DataFrame([move("2026-06-04T10:00:00+00:00", "0xa"), move("2026-06-04T11:00:00+00:00", "0xb"),
                      move("2026-06-05T00:00:00+00:00", "0xc"), move("2026-06-06T00:00:00+00:00", "0xd")])
RECEIPTS = first_receipts(MOVES, CUTOFF)
# 0xa, 0xb: hoạt động đầu tiên vài giờ trước khi nhận token (ví mới); 0xc, 0xd: ví cũ hơn 1 năm.
ACTIVITY = pd.DataFrame([
    {"address": "0xa", "first_activity_ts": ts("2026-06-04T09:00:00+00:00"), "contract_creation_ts": None},
    {"address": "0xb", "first_activity_ts": ts("2026-06-04T11:00:00+00:00"), "contract_creation_ts": None},
    {"address": "0xc", "first_activity_ts": ts("2025-01-01T00:00:00+00:00"), "contract_creation_ts": None},
    {"address": "0xd", "first_activity_ts": ts("2024-05-01T00:00:00+00:00"), "contract_creation_ts": None},
])
RULE = {"top_n": 10, "anchor": "first_receipt", "max_prior_days": 7}


def feats(snap=SNAP, activity=ACTIVITY, receipts=RECEIPTS, **kw):
    return fresh_wallet_features(snap, activity, receipts, CUTOFF, TH, quality="exact", rule=dict(RULE, **kw))


def test_chọn_top_bỏ_pool_creator_contract() -> None:
    top = select_top_holders(SNAP, 3)
    assert list(top["address"]) == ["0xa", "0xb", "0xc"]
    assert list(select_top_holders(SNAP, 3, contracts={"0xA"})["address"]) == ["0xb", "0xc", "0xd"]


def test_ca_dương_tính_ví_mới_nắm_35_phần_trăm() -> None:
    f = feats()
    assert f["hc_fresh_available"] == 1 and f["hc_fresh_resolved"] == 4
    assert f["hc_fresh_top10_share"] == pytest.approx(0.35)     # (200 + 150) / 1.000
    assert f["hc_fresh_top10_n"] == 2
    assert f["hc_fresh_gt_threshold"] == 1                       # 35% > 30% của paper


def test_ca_âm_tính_mọi_ví_đều_cũ() -> None:
    old = ACTIVITY.assign(first_activity_ts=ts("2024-01-01T00:00:00+00:00"))
    f = feats(activity=old)
    assert f["hc_fresh_top10_share"] == 0.0 and f["hc_fresh_top10_n"] == 0 and f["hc_fresh_gt_threshold"] == 0


def test_contract_theo_bảng_hoạt_động_bị_loại_và_ví_kế_tiếp_vào_thay() -> None:
    act = pd.concat([ACTIVITY, pd.DataFrame([{"address": "0xe", "first_activity_ts": ts("2026-06-05T00:00:00+00:00"),
                                              "contract_creation_ts": None}])])
    act.loc[act["address"] == "0xa", "contract_creation_ts"] = ts("2026-06-01T00:00:00+00:00")
    snap = pd.concat([SNAP, snapshot([("0xe", 10, "")])])
    receipts = dict(RECEIPTS, **{"0xe": ts("2026-06-05T00:00:00+00:00")})
    f = fresh_wallet_features(snap, act, receipts, CUTOFF, TH, quality="exact", rule=dict(RULE, top_n=4))
    assert f["hc_fresh_top4_share"] == pytest.approx((150 + 10) / 1010)


def test_thiếu_thời_điểm_đầu_thì_để_trống_không_đoán() -> None:
    f = feats(activity=ACTIVITY[ACTIVITY["address"] != "0xd"], receipts={k: v for k, v in RECEIPTS.items() if k != "0xd"})
    assert f["hc_fresh_resolved"] == 3 and f["hc_fresh_available"] == 0
    assert math.isnan(f["hc_fresh_top10_share"])


def test_snapshot_không_dùng_được_thì_trống() -> None:
    f = fresh_wallet_features(SNAP, ACTIVITY, RECEIPTS, CUTOFF, TH, quality="reject")
    assert f["hc_fresh_available"] == 0 and math.isnan(f["hc_fresh_top10_share"])


def test_mốc_cutoff_thay_cho_lần_nhận_đầu() -> None:
    # anchor cutoff, 7 ngày: chỉ ví có hoạt động đầu tiên từ 2026-06-04 00:00 trở đi là mới → 0xa, 0xb
    assert feats(anchor="cutoff")["hc_fresh_top10_share"] == pytest.approx(0.35)
    # 1 ngày: không ví nào bắt đầu trong ngày 10/06
    assert feats(anchor="cutoff", max_prior_days=1)["hc_fresh_top10_share"] == 0.0


def test_is_fresh_biên_và_dữ_liệu_api_sau_cutoff() -> None:
    receipt = ts("2026-06-08T00:00:00+00:00")
    assert is_fresh(receipt - 7 * DAY, receipt, CUTOFF, RULE) is True        # đúng 7 ngày: vẫn mới
    assert is_fresh(receipt - 7 * DAY - 1, receipt, CUTOFF, RULE) is False
    # Blockscout trả bản ghi sau cutoff (vô lý với holder): bỏ, dùng lần nhận token
    assert is_fresh(ts("2026-07-01T00:00:00+00:00"), receipt, CUTOFF, RULE) is True
    assert is_fresh(None, None, CUTOFF, RULE) is None
    with pytest.raises(LeakageError):
        is_fresh(receipt, ts("2026-06-11T00:00:00+00:00"), CUTOFF, RULE)
