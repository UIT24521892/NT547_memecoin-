"""Dựng holder snapshot từ Transfer giả lập: mint từ zero, burn, pool/creator, cutoff, partial."""
from __future__ import annotations

import pytest

from memecoin.features.holder_snapshot import (BURN_ADDRESSES, DEAD, SnapshotNotReconstructable, balance_of_at,
                                               balances_before, build_holder_snapshot, lp_shares, set_contract_flags,
                                               snapshot_quality, top_addresses)

ZERO = "0x" + "0" * 40
CREATOR, POOL, USER = "0x" + "c1" * 20, "0x" + "b0" * 20, "0x" + "u1".replace("u", "a") * 20


def tr(src: str, dst: str, amount: int, block: int, ts: int, idx: int = 0) -> dict:
    return {"from_address": src, "to_address": dst, "amount_raw": str(amount), "block_number": block,
            "event_index": idx, "block_ts": ts}


def _tr(src: str, dst: str, amount: int, block: int, idx: int, ts: int = 1) -> dict:
    """Biến thể đặt (block, idx) trước ts, dùng cho các test mới."""
    return tr(src, dst, amount, block, ts, idx)


HISTORY = [tr(ZERO, CREATOR, 1000, 1, 100), tr(CREATOR, POOL, 600, 2, 200), tr(POOL, USER, 50, 3, 300),
           tr(USER, ZERO, 10, 4, 400), tr(CREATOR, DEAD, 100, 5, 500)]


def test_snapshot_flags_and_supply_identity() -> None:
    rows, s = build_holder_snapshot(HISTORY, cutoff_ts=1000, transfers_partial=False, pool_addresses={POOL}, creator=CREATOR)
    by = {r["address"]: r for r in rows}
    assert by[POOL]["balance_raw"] == "550" and by[POOL]["is_pool"] and not by[POOL]["is_creator"]
    assert by[CREATOR]["balance_raw"] == "300" and by[CREATOR]["is_creator"]
    assert by[DEAD]["is_burn"] and by[USER]["balance_raw"] == "40"
    assert ZERO not in by  # ví zero là nguồn mint/đích burn, không giữ số dư
    assert s["minted_raw"] == "1000" and s["burned_raw"] == "10" and s["supply_raw"] == "990"
    assert sum(int(r["balance_raw"]) for r in rows) == 990  # bằng mint - burn (assertion nội bộ không thể lệch)


def test_cutoff_ignores_later_transfers() -> None:
    rows, s = build_holder_snapshot(HISTORY, cutoff_ts=250, transfers_partial=False, pool_addresses={POOL}, creator=CREATOR)
    by = {r["address"]: int(r["balance_raw"]) for r in rows}
    assert by == {CREATOR: 400, POOL: 600} and s["ignored_after_cutoff"] == 3 and s["supply_raw"] == "1000"


def test_partial_is_refused() -> None:
    with pytest.raises(SnapshotNotReconstructable):
        build_holder_snapshot(HISTORY, cutoff_ts=1000, transfers_partial=True, pool_addresses=set())


def test_missing_history_negative_balance_refused() -> None:
    with pytest.raises(SnapshotNotReconstructable):  # thiếu lần mint đầu: CREATOR chuyển ra khi chưa có số dư
        build_holder_snapshot(HISTORY[1:], cutoff_ts=1000, transfers_partial=False, pool_addresses=set())


def test_zero_balances_dropped_and_no_creator() -> None:
    rows, _ = build_holder_snapshot([tr(ZERO, USER, 5, 1, 1), tr(USER, POOL, 5, 2, 2)], cutoff_ts=10,
                                    transfers_partial=False, pool_addresses={POOL.upper().replace("X", "x")})
    assert [r["address"] for r in rows] == [POOL] and rows[0]["is_pool"] and not rows[0]["is_creator"]


def test_balance_of_at_excludes_same_log() -> None:
    assert balance_of_at(HISTORY, POOL, (3, 0)) == 600
    assert balance_of_at(HISTORY, POOL, (3, 1)) == 550
    assert balance_of_at(HISTORY, "0x" + "ee" * 20, (9, 0)) == 0


def test_skipped_logs_refuse_snapshot() -> None:
    with pytest.raises(SnapshotNotReconstructable):
        build_holder_snapshot(HISTORY, cutoff_ts=1000, transfers_partial=False, pool_addresses=set(), skipped_logs=1)


def test_flags_all_candidate_pools_hook_factory_and_selected() -> None:
    hook, factory, other_pool = "0x" + "f0" * 20, "0x" + "fa" * 20, "0x" + "b1" * 20
    hist = [_tr(ZERO, CREATOR, 1000, 1, 1), _tr(CREATOR, POOL, 100, 2, 2), _tr(CREATOR, other_pool, 100, 2, 3),
            _tr(CREATOR, hook, 5, 2, 4), _tr(CREATOR, factory, 7, 2, 5), _tr(CREATOR, "0x" + "0" * 39 + "1", 3, 2, 6)]
    rows, _ = build_holder_snapshot(hist, cutoff_ts=10, transfers_partial=False, pool_addresses={POOL, other_pool},
                                    selected_pool=POOL, hook_addresses=[hook], creator=CREATOR, factory=factory)
    by = {r["address"]: r for r in rows}
    assert by[POOL]["is_pool"] and by[POOL]["is_selected_pool"]
    assert by[other_pool]["is_pool"] and not by[other_pool]["is_selected_pool"]
    assert by[hook]["is_hook"] and not by[hook]["is_pool"] and by[factory]["is_factory"]
    assert by["0x" + "0" * 39 + "1"]["is_burn"] and by[CREATOR]["is_creator"] and not by[CREATOR]["is_burn"]
    assert all(r["is_contract"] is None for r in rows)  # chưa kiểm thì không đoán


def test_burn_addresses_exclude_vanity_dead_suffix() -> None:
    assert ZERO in BURN_ADDRESSES and DEAD in BURN_ADDRESSES
    assert "0x00004d5687eef42e5cc30f4f2120413d03bcdead" not in BURN_ADDRESSES


def test_zero_to_zero_mint_is_held_by_zero_address() -> None:
    hist = [_tr(ZERO, ZERO, 1000, 1, 1), _tr(ZERO, USER, 500, 1, 2), _tr(USER, ZERO, 100, 2, 3)]
    rows, s = build_holder_snapshot(hist, cutoff_ts=10, transfers_partial=False, pool_addresses=set())
    by = {r["address"]: r for r in rows}
    assert by[ZERO]["balance_raw"] == "1000" and by[ZERO]["is_burn"] and by[USER]["balance_raw"] == "400"
    assert s["supply_raw"] == "1400" and s["burned_raw"] == "100"


def test_top_addresses_skip_burn_and_contract_flags_only_for_checked() -> None:
    hist = [_tr(ZERO, DEAD, 900, 1, 1), _tr(ZERO, USER, 80, 1, 2), _tr(ZERO, POOL, 20, 1, 3)]
    rows, _ = build_holder_snapshot(hist, cutoff_ts=10, transfers_partial=False, pool_addresses=set())
    assert top_addresses(rows, 2) == [USER, POOL]
    set_contract_flags(rows, {POOL: True, USER: False})
    by = {r["address"]: r["is_contract"] for r in rows}
    assert by == {DEAD: None, USER: False, POOL: True}


def test_balances_before_matches_pointwise_function() -> None:
    positions = [(1, 0), (2, 0), (3, 1), (9, 9)]
    got = balances_before(HISTORY, POOL, positions)
    assert got == {p: balance_of_at(HISTORY, POOL, p) for p in positions}


LOCKER = "0x" + "10" * 20
LP_HISTORY = [_tr(ZERO, ZERO, 1000, 1, 1, ts=10), _tr(ZERO, CREATOR, 9000, 1, 2, ts=10), _tr(CREATOR, LOCKER, 2500, 2, 1, ts=20),
              _tr(CREATOR, DEAD, 2000, 3, 1, ts=30), _tr(CREATOR, ZERO, 1000, 4, 1, ts=40), _tr(ZERO, USER, 1000, 5, 1, ts=50)]


def test_lp_shares_positive_case() -> None:
    hist = [dict(r) for r in LP_HISTORY]
    rows, s = build_holder_snapshot(hist, cutoff_ts=100, transfers_partial=False, pool_addresses=set(), creator=CREATOR)
    set_contract_flags(rows, {LOCKER: True, USER: False, CREATOR: False})
    out = lp_shares(rows, s, hist, cutoff_ts=100)
    # cung: mint 1000(zero) + 9000 + 1000 = 11000; burn 1000 => 10000
    assert out["lp_supply_raw"] == "10000"
    assert out["creator_share"] == 0.35 and out["burn_share"] == 0.3  # 1000 (ví zero) + 2000 (dead) trên 10000
    assert out["contract_share_checked"] == 0.25 and out["contract_unchecked_share"] == 0.0
    assert out["top_holder_address"] == CREATOR and out["top_holder_share"] == 0.35
    assert out["n_lp_mints"] == 2 and out["n_lp_burns"] == 1 and out["first_lp_burn_time"].startswith("1970-01-01T00:00:40")
    assert out["lp_burned_over_minted"] == 1000 / 11000


def test_lp_shares_negative_cases() -> None:
    rows, s = build_holder_snapshot([_tr(ZERO, USER, 10, 1, 1, ts=1)], cutoff_ts=5, transfers_partial=False, pool_addresses=set(), creator=CREATOR)
    out = lp_shares(rows, s, [_tr(ZERO, USER, 10, 1, 1, ts=1)], cutoff_ts=5)
    assert out["creator_share"] == 0.0 and out["burn_share"] == 0.0 and out["n_lp_burns"] == 0 and out["last_lp_burn_time"] is None
    assert out["contract_unchecked_share"] == 1.0  # chưa kiểm contract thì không coi là ví thường
    empty_rows, empty_s = build_holder_snapshot([], cutoff_ts=5, transfers_partial=False, pool_addresses=set())
    assert lp_shares(empty_rows, empty_s, [], cutoff_ts=5)["lp_status"] == "empty_supply"
    with pytest.raises(SnapshotNotReconstructable):  # LP partial thì từ chối như token
        build_holder_snapshot(LP_HISTORY, cutoff_ts=100, transfers_partial=True, pool_addresses=set())


def test_zero_is_holder_keeps_supply_and_gives_zero_the_balance() -> None:
    hist = [_tr(ZERO, USER, 1000, 1, 1), _tr(USER, ZERO, 7, 2, 1)]
    burn_rows, burn = build_holder_snapshot(hist, cutoff_ts=10, transfers_partial=False, pool_addresses=set())
    assert burn["supply_raw"] == "993" and burn["transfers_to_zero_raw"] == "7" and burn["zero_is_holder"] is False
    assert ZERO not in {r["address"] for r in burn_rows}
    rows, s = build_holder_snapshot(hist, cutoff_ts=10, transfers_partial=False, pool_addresses=set(), zero_is_holder=True)
    by = {r["address"]: r for r in rows}
    assert s["supply_raw"] == "1000" and s["burned_raw"] == "0" and s["zero_is_holder"] is True
    assert by[ZERO]["balance_raw"] == "7" and by[ZERO]["is_burn"] and by[USER]["balance_raw"] == "993"


def test_dead_address_transfer_does_not_reduce_supply_and_stays_a_burn_holder() -> None:
    rows, s = build_holder_snapshot([_tr(ZERO, USER, 1000, 1, 1), _tr(USER, DEAD, 300, 2, 1)], cutoff_ts=10,
                                    transfers_partial=False, pool_addresses=set())
    by = {r["address"]: r for r in rows}
    assert s["supply_raw"] == "1000" and s["burned_raw"] == "0" and by[DEAD]["balance_raw"] == "300" and by[DEAD]["is_burn"]


def test_not_reconstructable_carries_code_and_negative_addresses() -> None:
    with pytest.raises(SnapshotNotReconstructable) as neg:
        build_holder_snapshot(HISTORY[1:], cutoff_ts=1000, transfers_partial=False, pool_addresses=set())
    assert neg.value.code == "negative_balance" and neg.value.negatives[CREATOR] < 0
    with pytest.raises(SnapshotNotReconstructable) as part:
        build_holder_snapshot(HISTORY, cutoff_ts=1000, transfers_partial=True, pool_addresses=set())
    assert part.value.code == "transfers_partial"
    with pytest.raises(SnapshotNotReconstructable) as skip:
        build_holder_snapshot(HISTORY, cutoff_ts=1000, transfers_partial=False, pool_addresses=set(), skipped_logs=2)
    assert skip.value.code == "skipped_logs"


# --- dung sai số dư âm và xếp loại snapshot (config common.holder_snapshot, sinh viên chốt 2026-12-01) ---
TOKEN = "0x" + "70" * 20
# Tổng cung 1.000.000; contract token chi ra 50 đơn vị chưa từng nhận qua Transfer → âm 50 (5e-5 tổng cung).
SMALL_NEGATIVE = [tr(ZERO, CREATOR, 1_000_000, 1, 100), tr(CREATOR, POOL, 600_000, 2, 200), tr(TOKEN, USER, 50, 3, 300)]


def test_số_dư_âm_trong_dung_sai_được_đưa_về_0_và_ghi_lại() -> None:
    rows, s = build_holder_snapshot(SMALL_NEGATIVE, cutoff_ts=1000, transfers_partial=False, pool_addresses={POOL},
                                    negative_tolerance_share=1e-4)
    by = {r["address"]: int(r["balance_raw"]) for r in rows}
    assert TOKEN not in by and by == {POOL: 600_000, CREATOR: 400_000, USER: 50}
    assert s["negative_clamped_raw"] == "50" and s["negative_addresses"] == [TOKEN]
    assert s["negative_share_of_supply"] == pytest.approx(5e-5) and s["supply_raw"] == "1000000"


def test_số_dư_âm_vượt_dung_sai_hoặc_không_có_dung_sai_thì_từ_chối() -> None:
    for tolerance in (0.0, 1e-5):  # mặc định 0 = hành vi cũ; 1e-5 < 5e-5 nên vẫn từ chối
        with pytest.raises(SnapshotNotReconstructable) as err:
            build_holder_snapshot(SMALL_NEGATIVE, cutoff_ts=1000, transfers_partial=False, pool_addresses={POOL},
                                  negative_tolerance_share=tolerance)
        assert err.value.code == "negative_balance" and err.value.negatives == {TOKEN: -50}


def test_dung_sai_bằng_đúng_phần_âm_thì_nhận() -> None:
    rows, s = build_holder_snapshot(SMALL_NEGATIVE, cutoff_ts=1000, transfers_partial=False, pool_addresses={POOL},
                                    negative_tolerance_share=5e-5)
    assert s["negative_clamped_raw"] == "50" and len(rows) == 3


def test_không_có_số_dư_âm_thì_tóm_tắt_ghi_0() -> None:
    _, s = build_holder_snapshot(HISTORY, cutoff_ts=1000, transfers_partial=False, pool_addresses={POOL},
                                 negative_tolerance_share=1e-4)
    assert s["negative_clamped_raw"] == "0" and s["negative_addresses"] == [] and s["negative_share_of_supply"] == 0


def test_xếp_loại_snapshot() -> None:
    q = lambda **kw: snapshot_quality(tolerance=1e-4, **kw)  # noqa: E731
    # exact: cả ba số đo có mặt và bằng 0, không kiểm tra nào lệch
    assert q(sanity="pass", supply_rel_diff=0.0, mismatch_share=0.0) == "exact"
    # lệch nhỏ, đủ ba số đo → approx (kể cả đúng bằng ngưỡng, và khi chỉ Sync lệch còn số dư tại cutoff khớp)
    assert q(sanity="fail", supply_rel_diff=6.5e-6, mismatch_share=6.5e-6) == "approx"
    assert q(sanity="fail", supply_rel_diff=0.0, mismatch_share=2e-7, negative_share=2.2e-7) == "approx"
    assert q(sanity="fail", supply_rel_diff=0.0, mismatch_share=1e-4) == "approx"
    assert q(sanity="fail", supply_rel_diff=0.0, mismatch_share=0.0) == "approx"
    # một số đo vượt ngưỡng → reject
    assert q(sanity="fail", supply_rel_diff=0.0, mismatch_share=1.8e-2) == "reject"
    assert q(sanity="fail", supply_rel_diff=2e-4, mismatch_share=0.0) == "reject"
    assert q(sanity="fail", supply_rel_diff=0.0, mismatch_share=0.0, negative_share=1.1e-3) == "reject"
    assert q(sanity="not_reconstructed", supply_rel_diff=None, mismatch_share=None) == "reject"


def test_thiếu_số_đo_thì_không_bao_giờ_là_exact() -> None:
    q = lambda **kw: snapshot_quality(tolerance=1e-4, **kw)  # noqa: E731
    # top-3 khớp nhưng chưa đối chiếu rộng (review 01/12): unchecked, không phải exact
    assert q(sanity="pass", supply_rel_diff=0.0, mismatch_share=None) == "unchecked"
    # chỉ Sync khớp, eth_call không chạy được: unchecked
    assert q(sanity="pass", supply_rel_diff=None, mismatch_share=None) == "unchecked"
    assert q(sanity="unchecked", supply_rel_diff=None, mismatch_share=None) == "unchecked"
    # có lệch (hoặc có số dư âm đã bỏ) mà thiếu số đo thì không đoán: reject
    assert q(sanity="fail", supply_rel_diff=0.0, mismatch_share=None) == "reject"
    assert q(sanity="fail", supply_rel_diff=None, mismatch_share=0.0) == "reject"
    assert q(sanity="pass", supply_rel_diff=0.0, mismatch_share=None, negative_share=2e-7) == "reject"
