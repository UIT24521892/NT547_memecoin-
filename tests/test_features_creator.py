"""Feature creator behavior: ví dụ tính tay trên dữ liệu giả (chỉ dùng trong test)."""
from __future__ import annotations

import math

import pandas as pd
import pytest

from memecoin.features.creator import creator_features
from memecoin.indicators.wash_trading import LeakageError
from test_features_holder import ZERO, snapshot

CUTOFF = "2026-06-10"
HISTORY = {"creator": "0xCREATOR", "factory": "", "deployed_at": "2026-06-03T10:00:00+00:00"}


def move(time: str, src: str, dst: str, amount: int) -> dict:
    ts = int(pd.Timestamp(time).timestamp())
    return {"block_ts": str(ts), "from_address": src, "to_address": dst, "amount_raw": str(amount)}


# Creator nhận 1.000 lúc mint, đưa 600 vào pool lúc mở bán, sau đó bán thêm 150 vào pool và gửi 50 cho ví khác.
MOVES = pd.DataFrame([
    move("2026-06-03T10:00:00+00:00", ZERO, "0xcreator", 1000),
    move("2026-06-03T16:00:00+00:00", "0xcreator", "0xpool", 600),
    move("2026-06-08T00:00:00+00:00", "0xcreator", "0xpool", 150),
    move("2026-06-09T00:00:00+00:00", "0xcreator", "0xfriend", 50),
    move("2026-06-11T00:00:00+00:00", "0xcreator", "0xpool", 200),   # sau cutoff
])
SNAP = snapshot([("0xpool", 750, "is_pool"), ("0xcreator", 200, "is_creator"), ("0xfriend", 50, "")])


def test_ca_dương_tính_creator_xả_hàng_tính_tay() -> None:
    f = creator_features(HISTORY, MOVES, SNAP, CUTOFF, quality="exact")
    assert f["cr_available"] == 1 and f["cr_via_factory"] == 0
    assert f["cr_deploy_to_pool_hours"] == pytest.approx(6.0)
    assert f["cr_creator_share"] == pytest.approx(0.2)
    assert f["cr_creator_received_share"] == pytest.approx(1.0)
    assert f["cr_creator_outflow_share"] == pytest.approx(0.8)          # 600 + 150 + 50, không tính 200 sau cutoff
    assert f["cr_creator_sold_to_pool_share"] == pytest.approx(0.75)
    assert f["max_input_ts"] == pd.Timestamp("2026-06-09T00:00:00+00:00")


def test_ca_âm_tính_token_qua_factory_creator_không_nắm_gì() -> None:
    history = {"creator": "0xcreator", "factory": "0xfactory", "deployed_at": "2026-06-03T10:00:00+00:00"}
    moves = pd.DataFrame([move("2026-06-03T10:00:00+00:00", ZERO, "0xpool", 1000),
                          move("2026-06-04T00:00:00+00:00", "0xpool", "0xbuyer", 100)])
    snap = snapshot([("0xpool", 900, "is_pool"), ("0xbuyer", 100, "")])
    f = creator_features(history, moves, snap, CUTOFF, quality="approx")
    assert f["cr_via_factory"] == 1 and f["cr_deploy_to_pool_hours"] == pytest.approx(0.0)
    assert f["cr_creator_share"] == 0.0 and f["cr_creator_outflow_share"] == 0.0   # 0 là giá trị thật


def test_snapshot_bị_loại_thì_tỷ_trọng_để_trống_nhưng_vẫn_có_thời_điểm() -> None:
    f = creator_features(HISTORY, MOVES, SNAP, CUTOFF, quality="reject")
    assert f["cr_available"] == 1 and f["cr_deploy_to_pool_hours"] == pytest.approx(6.0)
    assert math.isnan(f["cr_creator_share"]) and math.isnan(f["cr_creator_outflow_share"])


def test_chưa_thu_creator_thì_cả_nhóm_để_trống() -> None:
    for history in (None, {"creator": float("nan"), "factory": "", "deployed_at": ""}):
        f = creator_features(history, MOVES, SNAP, CUTOFF, quality="exact")
        assert f["cr_available"] == 0 and math.isnan(f["cr_via_factory"]) and f["max_input_ts"] is None


def test_token_tạo_sau_cutoff_thì_báo_lỗi() -> None:
    late = {"creator": "0xcreator", "factory": "", "deployed_at": "2026-06-11T00:00:00+00:00"}
    with pytest.raises(LeakageError):
        creator_features(late, MOVES, SNAP, CUTOFF, quality="exact")


def test_lệnh_chuyển_sau_cutoff_không_đổi_kết_quả() -> None:
    base = creator_features(HISTORY, MOVES, SNAP, CUTOFF, quality="exact")
    assert creator_features(HISTORY, MOVES.iloc[:-1], SNAP, CUTOFF, quality="exact") == base


def test_phần_volume_của_creator_trong_7_ngày() -> None:
    from pathlib import Path

    import yaml

    from memecoin.features.creator import creator_swap_features
    th = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "thresholds.yaml").read_text(encoding="utf-8"))
    swaps = pd.DataFrame([
        {"block_time": "2026-06-09T10:00:00+00:00", "trader": "0xCREATOR", "side": "sell", "amount_quote": 3.0},
        {"block_time": "2026-06-09T11:00:00+00:00", "trader": "0xcreator", "side": "buy", "amount_quote": 1.0},
        {"block_time": "2026-06-10T11:00:00+00:00", "trader": "0xother", "side": "buy", "amount_quote": 6.0},
        {"block_time": "2026-06-01T11:00:00+00:00", "trader": "0xcreator", "side": "sell", "amount_quote": 99.0},  # trước cửa sổ
        {"block_time": "2026-06-11T11:00:00+00:00", "trader": "0xcreator", "side": "sell", "amount_quote": 99.0},  # sau cutoff
    ])
    f = creator_swap_features("0xcreator", swaps, CUTOFF, th, window_complete=True)
    assert f["cr_creator_trade_share_7d"] == pytest.approx(0.4) and f["cr_creator_sell_share_7d"] == pytest.approx(0.3)
    none = creator_swap_features("0xnobody", swaps, CUTOFF, th, window_complete=True)
    assert none["cr_creator_trade_share_7d"] == 0.0                      # ca âm tính: creator không giao dịch
    assert math.isnan(creator_swap_features("0xcreator", swaps, CUTOFF, th, window_complete=False)["cr_creator_sell_share_7d"])


def test_creator_solana_từ_giao_dịch_tạo_pump_fun() -> None:
    from memecoin.features.creator import solana_creator_features
    record = {"status": "ok", "creator": "Creator1", "create_time": "2026-06-03T00:00:00+00:00",
              "migration_time": "2026-06-03T06:30:00+00:00", "is_pump_create": "True"}
    f = solana_creator_features(record, CUTOFF)
    assert f["cr_available"] == 1 and f["cr_via_factory"] == 1 and f["cr_deploy_to_pool_hours"] == pytest.approx(6.5)
    assert math.isnan(solana_creator_features(dict(record, is_pump_create="False"), CUTOFF)["cr_via_factory"])
    assert solana_creator_features(None, CUTOFF)["cr_available"] == 0
    with pytest.raises(LeakageError):
        solana_creator_features(dict(record, migration_time="2026-06-11T00:00:00+00:00"), CUTOFF)


# ------------------------------------------------- serial deployer (creator_deploy_features)
from memecoin.features.creator import creator_deploy_features  # noqa: E402
from test_features_holder import TH  # noqa: E402

DEPLOY = {"status": "ok", "creator_kind": "eoa", "self_tx_found": "True", "txlist_complete": "True",
          # 2 token khác trước cutoff (05/06, 08/06) và 1 contract không phải token; 1 token tạo SAU cutoff (12/06)
          "other_token_ts": f"{int(pd.Timestamp('2026-06-05', tz='UTC').timestamp())};"
                            f"{int(pd.Timestamp('2026-06-08', tz='UTC').timestamp())};"
                            f"{int(pd.Timestamp('2026-06-12', tz='UTC').timestamp())}",
          "other_contract_ts": f"{int(pd.Timestamp('2026-06-01', tz='UTC').timestamp())};"
                               f"{int(pd.Timestamp('2026-06-05', tz='UTC').timestamp())};"
                               f"{int(pd.Timestamp('2026-06-08', tz='UTC').timestamp())}"}


def test_serial_deployer_dương_tính_không_đếm_token_tạo_sau_cutoff() -> None:
    f = creator_deploy_features(DEPLOY, CUTOFF, TH)
    assert f["cr_deploys_available"] == 1 and f["cr_creator_launcher_like"] == 0
    assert f["cr_n_other_tokens"] == 2 and f["cr_n_other_contracts"] == 3
    assert f["cr_serial_deployer"] == 1
    assert f["max_input_ts"] < pd.Timestamp("2026-06-11", tz="UTC")


def test_serial_deployer_âm_tính_creator_mới_tạo_một_token() -> None:
    f = creator_deploy_features(dict(DEPLOY, other_token_ts="", other_contract_ts=""), CUTOFF, TH)
    assert f["cr_n_other_tokens"] == 0 and f["cr_serial_deployer"] == 0


def test_creator_là_contract_hoặc_hoạt_động_quá_nhiều_thì_đánh_dấu_không_đếm() -> None:
    for kind in ("contract", "high_activity"):
        f = creator_deploy_features(dict(DEPLOY, creator_kind=kind), CUTOFF, TH)
        assert f["cr_creator_launcher_like"] == 1 and math.isnan(f["cr_n_other_tokens"])
        assert math.isnan(f["cr_serial_deployer"])
    f = creator_deploy_features(dict(DEPLOY, self_tx_found="False"), CUTOFF, TH)
    assert f["cr_deploys_available"] == 0 and math.isnan(f["cr_n_other_tokens"])
    assert creator_deploy_features(None, CUTOFF, TH)["cr_deploys_available"] == 0
