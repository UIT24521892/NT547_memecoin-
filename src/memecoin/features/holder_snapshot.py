"""Dựng lại ảnh chụp người nắm giữ (holder snapshot) tại cutoff từ log Transfer ERC-20.

Hàm thuần (không gọi mạng). Nguyên tắc: số dư chỉ đúng khi có ĐỦ lịch sử Transfer từ lúc token ra đời.
Thiếu đầu lịch sử (`transfers_partial`), có log bị bỏ qua (`skipped_logs`) hoặc ra số dư âm thì TỪ CHỐI,
không trả tỷ trọng sai. Ví zero (0x00..00) là nguồn mint / đích burn; Transfer zero→zero (vd. 1.000 wei LP
khoá vĩnh viễn của Uniswap V2) là mint thẳng vào ví zero, được giữ như một holder `is_burn`.

Chỉ GHI cờ (pool, hook, burn, creator, factory, contract); mẫu số của tỷ trọng là quyết định của giai đoạn feature.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

ZERO = "0x" + "0" * 40
DEAD = "0x000000000000000000000000000000000000dead"
# Địa chỉ burn thông dụng. Pilot 2026-11-30 chỉ gặp ví zero; các địa chỉ vanity kết thúc bằng "dead" KHÔNG phải burn.
BURN_ADDRESSES = frozenset({ZERO, DEAD, "0x" + "0" * 39 + "1", "0xdead000000000000000042069420694206942069"})


class SnapshotNotReconstructable(ValueError):
    """Không dựng được số dư đáng tin (thiếu lịch sử, log bị bỏ qua hoặc số dư âm).

    `code`: transfers_partial | skipped_logs | negative_balance. `negatives`: {địa chỉ: số dư âm} khi có.
    """

    def __init__(self, message: str, code: str = "unknown", negatives: dict[str, int] | None = None) -> None:
        super().__init__(message)
        self.code, self.negatives = code, negatives or {}


def _order(row: dict[str, Any]) -> tuple[int, int]:
    return int(row["block_number"]), int(row["event_index"])


def apply_transfers(transfers: list[dict[str, Any]], *, zero_is_holder: bool = False) -> tuple[dict[str, int], int, int]:
    """Cộng dồn số dư theo địa chỉ. Trả (số dư, tổng mint từ ví zero, tổng burn về ví zero).

    Mặc định Transfer về ví zero là burn (giảm tổng cung). Transfer zero→zero là mint vào ví zero (số dư ví zero tăng).
    `zero_is_holder=True`: một số token phát Transfer về ví zero nhưng KHÔNG giảm `totalSupply` (ví zero là holder
    thường); khi đó số dư ví zero tăng và burned = 0. Chỉ bật khi đã xác minh bằng eth_call (xem collect script).
    """
    balances: dict[str, int] = {}
    minted = burned = 0
    for row in transfers:
        src, dst, amount = row["from_address"].lower(), row["to_address"].lower(), int(row["amount_raw"])
        if src == ZERO:
            minted += amount
        else:
            balances[src] = balances.get(src, 0) - amount
        if dst == ZERO and src != ZERO and not zero_is_holder:
            burned += amount
        else:
            balances[dst] = balances.get(dst, 0) + amount
    return balances, minted, burned


def balance_of_at(transfers: list[dict[str, Any]], address: str, before: tuple[int, int]) -> int:
    """Số dư của `address` ngay TRƯỚC log (block, event_index) = `before` (không tính log đó)."""
    address = address.lower()
    total = 0
    for row in transfers:
        if _order(row) >= before:
            continue
        if row["to_address"].lower() == address:
            total += int(row["amount_raw"])
        if row["from_address"].lower() == address:
            total -= int(row["amount_raw"])
    return total


def balances_before(transfers: list[dict[str, Any]], address: str,
                    positions: Iterable[tuple[int, int]]) -> dict[tuple[int, int], int]:
    """Số dư của `address` ngay trước từng vị trí (block, event_index) trong `positions`; một lượt duyệt."""
    address = address.lower()
    deltas = sorted((_order(r), (int(r["amount_raw"]) if r["to_address"].lower() == address else 0)
                     - (int(r["amount_raw"]) if r["from_address"].lower() == address else 0))
                    for r in transfers if address in (r["to_address"].lower(), r["from_address"].lower()))
    out: dict[tuple[int, int], int] = {}
    i, total = 0, 0
    for pos in sorted(set(positions)):
        while i < len(deltas) and deltas[i][0] < pos:
            total += deltas[i][1]
            i += 1
        out[pos] = total
    return out


def build_holder_snapshot(transfers: list[dict[str, Any]], *, cutoff_ts: int, transfers_partial: bool,
                          pool_addresses: set[str], creator: str | None = None, skipped_logs: int = 0,
                          selected_pool: str | None = None, hook_addresses: Iterable[str] = (),
                          factory: str | None = None, zero_is_holder: bool = False,
                          negative_tolerance_share: float = 0.0
                          ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Số dư mỗi địa chỉ tại `cutoff_ts` (Unix, gồm cả giây đó).

    `transfers`: dòng có from_address, to_address, amount_raw, block_ts (Unix), block_number, event_index.
    Chỉ dùng Transfer có block_ts <= cutoff_ts; phần muộn hơn bị bỏ và đếm ở `ignored_after_cutoff`.
    `pool_addresses`: MỌI pool ứng viên của token (V2/V3: chính pool; V4: PoolManager). `selected_pool`: pool chính.
    `skipped_logs` > 0 (log không giải mã được) thì từ chối vì lịch sử có thể thiếu.
    Địa chỉ burn khác ví zero (0x…dEaD…) luôn là holder thường được gắn `is_burn`, KHÔNG làm giảm cung.
    Hàng chỉ gồm số dư > 0, sắp giảm dần; `is_contract` để None (chưa kiểm). Ném `SnapshotNotReconstructable`
    nếu partial, có log bị bỏ qua hoặc có số dư âm.
    `negative_tolerance_share` (từ config, mặc định 0 = không dung sai): nếu tổng số dư âm ≤ tỷ lệ này × tổng cung
    thì các địa chỉ âm được đưa về 0 và ghi lại ở `negative_clamped_raw`; bảng khi đó chỉ là GẦN ĐÚNG, nơi gọi
    phải gắn nhãn (xem `snapshot_quality`). Tổng số dư dương lúc đó = tổng cung + phần âm đã bỏ.
    """
    if transfers_partial:
        raise SnapshotNotReconstructable("Transfer chưa đủ từ lúc token ra đời (transfers_partial): không dựng số dư.",
                                         "transfers_partial")
    if skipped_logs:
        raise SnapshotNotReconstructable(f"{skipped_logs} log bị bỏ qua (không phải Transfer ERC-20 chuẩn): lịch sử có thể thiếu.",
                                         "skipped_logs")
    used = [r for r in transfers if int(r["block_ts"]) <= cutoff_ts]
    balances, minted, burned = apply_transfers(used, zero_is_holder=zero_is_holder)
    negative = {a: b for a, b in balances.items() if b < 0}
    supply = minted - burned
    clamped = -sum(negative.values())
    if negative:
        if not (negative_tolerance_share > 0 and supply > 0 and clamped <= negative_tolerance_share * supply):
            worst = min(negative, key=negative.get)
            raise SnapshotNotReconstructable(
                f"{len(negative)} địa chỉ có số dư âm (vd {worst}): lịch sử thiếu hoặc token không chuẩn (rebase).",
                "negative_balance", negative)
        for address in negative:
            balances[address] = 0
    pools = {a.lower() for a in pool_addresses}
    hooks = {a.lower() for a in hook_addresses}
    creator = creator.lower() if creator else None
    factory = factory.lower() if factory else None
    selected = selected_pool.lower() if selected_pool else None
    rows = [{"address": a, "balance_raw": str(b), "is_pool": a in pools, "is_selected_pool": a == selected,
             "is_hook": a in hooks, "is_burn": a in BURN_ADDRESSES, "is_creator": a == creator,
             "is_factory": a == factory, "is_contract": None, "complete": True}
            for a, b in sorted(balances.items(), key=lambda kv: (-kv[1], kv[0])) if b > 0]
    total = sum(int(r["balance_raw"]) for r in rows)
    if total != supply + clamped:  # kiểm tra nội bộ (hằng đẳng thức): lệch nghĩa là lỗi code, không phải kiểm tra dữ liệu
        raise AssertionError(f"Tổng số dư {total} != mint - burn {supply} + phần âm đã bỏ {clamped}")
    to_zero = sum(int(r["amount_raw"]) for r in used if r["to_address"].lower() == ZERO and r["from_address"].lower() != ZERO)
    summary = {"minted_raw": str(minted), "burned_raw": str(burned), "supply_raw": str(supply),
               "transfers_to_zero_raw": str(to_zero), "zero_is_holder": zero_is_holder,
               "negative_clamped_raw": str(clamped), "negative_addresses": sorted(negative),
               "negative_share_of_supply": clamped / supply if supply > 0 else None,
               "holders": len(rows), "ignored_after_cutoff": len(transfers) - len(used)}
    return rows, summary


def snapshot_quality(*, sanity: str, tolerance: float, supply_rel_diff: float | None,
                     mismatch_share: float | None, negative_share: float | None = 0.0) -> str:
    """Xếp loại một holder snapshot đã dựng: exact | approx | unchecked | reject.

    Ba số đo: lệch tổng cung (eth_call `totalSupply`), Σ|lệch số dư| / tổng cung của các holder đã đối chiếu
    (đối chiếu rộng, tối đa N holder lớn nhất), tổng số dư âm đã bỏ / tổng cung.
    exact: cả ba đo được và bằng 0, không kiểm tra nào lệch. approx: cả ba đo được và ≤ `tolerance`.
    unchecked: thiếu số đo (vd dRPC không trả lời) nhưng không kiểm tra nào lệch — KHÔNG được coi là exact,
    kể cả khi Sync của pool khớp. reject: lệch quá dung sai, hoặc có lệch mà thiếu số đo (không đoán).
    """
    if supply_rel_diff is None or mismatch_share is None or negative_share is None:
        return "unchecked" if sanity in ("pass", "unchecked") and not negative_share else "reject"
    if sanity not in ("pass", "fail"):
        return "reject"
    worst = max(supply_rel_diff, mismatch_share, negative_share)
    if worst == 0 and sanity == "pass":
        return "exact"
    return "approx" if worst <= tolerance else "reject"


def top_addresses(rows: list[dict[str, Any]], n: int) -> list[str]:
    """N địa chỉ có số dư lớn nhất, bỏ ví burn (không phải hợp đồng cần kiểm)."""
    return [r["address"] for r in rows if not r["is_burn"]][:n]


def set_contract_flags(rows: list[dict[str, Any]], known: dict[str, bool]) -> None:
    """Gán `is_contract` cho địa chỉ đã kiểm (True/False); địa chỉ chưa kiểm giữ None, không đoán."""
    for row in rows:
        if row["address"] in known:
            row["is_contract"] = known[row["address"]]


def _iso(ts: int | None) -> str | None:
    return None if ts is None else datetime.fromtimestamp(ts, timezone.utc).isoformat()


def lp_shares(rows: list[dict[str, Any]], summary: dict[str, Any], transfers: list[dict[str, Any]],
              *, cutoff_ts: int) -> dict[str, Any]:
    """Tỷ trọng LP token (pair V2 chính là LP token) tại cutoff và thời điểm mint/burn LP.

    Mẫu số = tổng cung LP dựng lại (mint - burn). `contract_share_checked` chỉ gồm holder đã kiểm `is_contract`
    (top-N); phần chưa kiểm ở `contract_unchecked_share` — không suy diễn đó là ví thường hay locker.
    Mint LP = Transfer từ ví zero tới ví khác; burn LP = Transfer về ví zero từ ví khác (rút thanh khoản).
    """
    supply = int(summary["supply_raw"])
    if supply <= 0:
        return {"lp_supply_raw": str(supply), "lp_status": "empty_supply"}

    def share(selected: Iterable[dict[str, Any]]) -> float:
        return sum(int(r["balance_raw"]) for r in selected) / supply

    non_burn = [r for r in rows if not r["is_burn"]]
    top = non_burn[0] if non_burn else None
    used = [r for r in transfers if int(r["block_ts"]) <= cutoff_ts]
    mints = [int(r["block_ts"]) for r in used if r["from_address"].lower() == ZERO and r["to_address"].lower() != ZERO]
    burns = [int(r["block_ts"]) for r in used if r["to_address"].lower() == ZERO and r["from_address"].lower() != ZERO]
    minted = int(summary["minted_raw"])
    return {"lp_status": "reconstructed", "lp_supply_raw": str(supply), "lp_holders": len(rows),
            "creator_share": share(r for r in rows if r["is_creator"]),
            "factory_share": share(r for r in rows if r["is_factory"]),
            "burn_share": share(r for r in rows if r["is_burn"]),
            "contract_share_checked": share(r for r in rows if r["is_contract"] is True),
            "contract_unchecked_share": share(r for r in rows if r["is_contract"] is None and not r["is_burn"]),
            "top_holder_address": top["address"] if top else None,
            "top_holder_share": share([top]) if top else 0.0,
            "top_holder_is_contract": top["is_contract"] if top else None,
            "lp_minted_raw": str(minted), "lp_burned_raw": summary["burned_raw"],
            "lp_burned_over_minted": int(summary["burned_raw"]) / minted if minted else None,
            "n_lp_mints": len(mints), "first_lp_mint_time": _iso(min(mints) if mints else None),
            "last_lp_mint_time": _iso(max(mints) if mints else None),
            "n_lp_burns": len(burns), "first_lp_burn_time": _iso(min(burns) if burns else None),
            "last_lp_burn_time": _iso(max(burns) if burns else None)}
