"""Nhóm feature creator behavior (tiền tố `cr_`), tính cho MỘT token EVM tại cutoff.

Module làm gì: từ ví đã tạo token (creator), thời điểm tạo và bảng lệnh chuyển, tính creator còn nắm bao
nhiêu tổng cung, đã chuyển đi bao nhiêu, bao nhiêu trong đó đi thẳng vào pool, và mất bao lâu từ lúc tạo
contract tới lúc token vào pool. Vì sao cần: paper §5.1.1 xem phần tổng cung của creator là dấu hiệu rủi ro;
creator xả hàng trước cutoff là bằng chứng hành vi, khác với "giá tăng mạnh".

"Creator" ở đây là địa chỉ gửi giao dịch tạo contract. Token tạo qua factory/launchpad (`cr_via_factory`)
thường được mint thẳng vào pool nên creator có thể không nắm đồng nào: 0 khi đó là giá trị thật.

Quy tắc thời điểm: chỉ dùng lệnh chuyển có `block_ts` trong ngày cutoff hoặc trước đó. Mẫu số là tổng cung
tại cutoff lấy từ holder snapshot, nên các tỷ trọng chỉ có khi snapshot dùng được (`exact`/`approx`).
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from ..indicators import wash_trading as wt
from .holder import USABLE_QUALITY, _flag, int_sum

NAN = float("nan")
SHARE_NAMES = ("cr_creator_share", "cr_creator_received_share", "cr_creator_outflow_share",
               "cr_creator_sold_to_pool_share")


def _text(value: Any) -> str:
    return "" if value is None or (isinstance(value, float) and pd.isna(value)) else str(value).strip().lower()


def creator_features(history: dict[str, Any] | None, transfers: pd.DataFrame | None,
                     snapshot: pd.DataFrame | None, cutoff: Any, *, quality: str | None) -> dict[str, Any]:
    """Feature `cr_` của một token.

    `history`: dòng của token trong `creator_history.csv` (`creator, factory, deployed_at`); None nếu chưa thu.
    `transfers`: lệnh chuyển của token (`block_ts, from_address, to_address, amount_raw`).
    `snapshot`: holder snapshot tại cutoff, dùng để lấy tổng cung và địa chỉ pool.
    """
    out: dict[str, Any] = {"cr_available": 0, "cr_via_factory": NAN, "cr_deploy_to_pool_hours": NAN,
                           "max_input_ts": None}
    out.update({name: NAN for name in SHARE_NAMES})
    creator = _text(history.get("creator")) if history else ""
    if not creator:
        return out
    deployed = pd.Timestamp(history["deployed_at"])
    deployed = deployed.tz_localize("UTC") if deployed.tzinfo is None else deployed.tz_convert("UTC")
    if deployed >= wt.cutoff_end(cutoff):
        raise wt.LeakageError(f"token được tạo sau cutoff {cutoff}")
    out.update({"cr_available": 1, "cr_via_factory": int(bool(_text(history.get("factory")))), "max_input_ts": deployed})
    if transfers is None or snapshot is None or snapshot.empty:
        return out

    moves = transfers.assign(block_ts=pd.to_numeric(transfers["block_ts"]))
    moves = wt.filter_as_of(moves, "block_ts", cutoff)
    wt.assert_as_of(moves, "block_ts", cutoff)
    if moves.empty:
        return out
    sender, receiver = moves["from_address"].str.lower(), moves["to_address"].str.lower()
    amount = moves["amount_raw"]
    pools = set(snapshot.loc[_flag(snapshot["is_pool"]) | _flag(snapshot["is_hook"]), "address"].str.lower())
    into_pool = moves[receiver.isin(pools)]
    if len(into_pool):
        first = pd.Timestamp(int(into_pool["block_ts"].min()), unit="s", tz="UTC")
        out["cr_deploy_to_pool_hours"] = (first - deployed) / pd.Timedelta(hours=1)
    out["max_input_ts"] = max(deployed, pd.Timestamp(int(moves["block_ts"].max()), unit="s", tz="UTC"))
    if quality not in USABLE_QUALITY:
        return out
    supply = int_sum(snapshot["balance_raw"])
    if supply <= 0:
        return out
    held = int_sum(snapshot.loc[snapshot["address"].str.lower() == creator, "balance_raw"])
    out["cr_creator_share"] = held / supply
    out["cr_creator_received_share"] = int_sum(amount[receiver == creator]) / supply
    out["cr_creator_outflow_share"] = int_sum(amount[sender == creator]) / supply
    out["cr_creator_sold_to_pool_share"] = int_sum(amount[(sender == creator) & receiver.isin(pools)]) / supply
    return out


def creator_swap_features(creator: str | None, swaps: pd.DataFrame | None, cutoff: Any, th: dict[str, Any], *,
                          window_complete: bool) -> dict[str, Any]:
    """Phần volume (theo đơn vị `wash_trading.zero_risk.unit`) do ví creator mua/bán trong cửa sổ `window_days`.

    Dùng được cho cả 3 chuỗi vì chỉ cần bảng swap có cột `trader`. Trên EVM `trader` là ví gửi giao dịch, nên
    creator giao dịch qua ví khác sẽ không thấy (đây là cận dưới). Cửa sổ chưa đủ hoặc chưa biết creator thì NaN.
    """
    out = {"cr_creator_trade_share_7d": NAN, "cr_creator_sell_share_7d": NAN}
    if not creator or swaps is None or not window_complete:
        return out
    start = wt.cutoff_end(cutoff) - pd.Timedelta(days=int(th["features"]["window_days"]))
    rows = wt.filter_as_of(swaps, "block_time", cutoff)
    wt.assert_as_of(rows, "block_time", cutoff)
    rows = rows[wt.to_utc_ts(rows["block_time"]) >= start]
    if rows.empty:
        return out
    amount = wt.pick_amount(rows, wt.unit_of(th["wash_trading"])).reset_index(drop=True)
    rows = rows.reset_index(drop=True)
    total = float(amount.sum())
    if total <= 0:
        return out
    # Địa chỉ EVM không phân biệt hoa thường; địa chỉ Solana (base58) thì CÓ, nên chỉ hạ chữ thường cho EVM.
    if creator.startswith("0x"):
        mine = rows["trader"].astype(str).str.lower() == creator.lower()
    else:
        mine = rows["trader"].astype(str) == creator
    out["cr_creator_trade_share_7d"] = float(amount[mine].sum()) / total
    out["cr_creator_sell_share_7d"] = float(amount[mine & (rows["side"] == "sell")].sum()) / total
    return out


def solana_creator_features(record: dict[str, Any] | None, cutoff: Any) -> dict[str, Any]:
    """Feature creator Solana từ giao dịch tạo token trên pump.fun (`data/interim/solana_creator/creators.csv`).

    `cr_deploy_to_pool_hours` ở Solana = giờ từ lúc tạo token tới lúc migration sang PumpSwap (thời gian nằm trên
    bonding curve); ở EVM là giờ từ lúc tạo contract tới lệnh chuyển đầu tiên vào pool. Hai định nghĩa khác nhau,
    phải ghi rõ khi so giữa chuỗi.
    """
    out: dict[str, Any] = {"cr_available": 0, "cr_via_factory": NAN, "cr_deploy_to_pool_hours": NAN, "max_input_ts": None}
    if not record or record.get("status") != "ok" or not _text(record.get("creator")):
        return out
    created = pd.Timestamp(record["create_time"])
    migrated = pd.Timestamp(record["migration_time"])
    if migrated >= wt.cutoff_end(cutoff) or created > migrated:
        raise wt.LeakageError(f"thời điểm tạo/migration không nằm trước cutoff {cutoff}")
    verified = str(record.get("is_pump_create")).lower() == "true"
    out.update({"cr_available": 1, "cr_via_factory": 1 if verified else NAN,
                "cr_deploy_to_pool_hours": (migrated - created) / pd.Timedelta(hours=1), "max_input_ts": migrated})
    return out


def _stamps(value: Any) -> list[int]:
    """Ô CSV dạng '1781000000;1781003600' → danh sách giây Unix (ô rỗng → [])."""
    text = _text(value)
    return [int(float(part)) for part in text.split(";") if part.strip()] if text else []


def creator_deploy_features(record: dict[str, Any] | None, cutoff: Any, th: dict[str, Any]) -> dict[str, Any]:
    """Số token KHÁC mà creator đã tạo trong ngày cutoff hoặc trước đó (serial deployer), cho token EVM.

    `record`: dòng của token trong `data/interim/evm_wallets/<chain>/creator_deployments.csv` (bộ thu
    `scripts/collect_evm_wallets.py`). Không tính chính token này. Hai con số:
    - `cr_n_other_tokens`: cận dưới đã xác minh — contract tạo trực tiếp có xuất hiện trong lệnh chuyển ERC-20 của
      creator, cộng số lần gọi cùng launcher/factory với cùng hàm đã tạo token này (mỗi lần coi như một token).
    - `cr_n_other_contracts`: cận trên — mọi contract tạo trực tiếp (kể cả không phải token) + cùng số lần gọi launcher.
    Creator là contract (ví thông minh, launcher) hoặc hoạt động quá nhiều nên không đọc hết lịch sử
    (`creator_kind` khác `eoa`), hoặc không thấy giao dịch tạo token trong lịch sử creator: số đếm để trống (NaN)
    và `cr_creator_launcher_like` = 1 / NaN tương ứng; không đếm họ như serial deployer.
    """
    out: dict[str, Any] = {"cr_deploys_available": 0, "cr_creator_launcher_like": NAN, "cr_n_other_tokens": NAN,
                           "cr_n_other_contracts": NAN, "cr_serial_deployer": NAN, "max_input_ts": None}
    if not record or _text(record.get("status")) != "ok":
        return out
    kind = _text(record.get("creator_kind"))
    end = int(wt.cutoff_end(cutoff).timestamp())
    if kind in ("contract", "high_activity"):
        out["cr_creator_launcher_like"] = 1
        return out
    if kind != "eoa" or _text(record.get("self_tx_found")) != "true" or _text(record.get("txlist_complete")) != "true":
        return out
    tokens = [t for t in _stamps(record.get("other_token_ts")) if t < end]
    contracts = [t for t in _stamps(record.get("other_contract_ts")) if t < end]
    out.update({"cr_deploys_available": 1, "cr_creator_launcher_like": 0, "cr_n_other_tokens": len(tokens),
                "cr_n_other_contracts": len(contracts),
                "cr_serial_deployer": int(len(tokens) >= int(th["features"]["creator_deploys"]["serial_min_other_tokens"]))})
    used = tokens + contracts
    if used:
        out["max_input_ts"] = pd.Timestamp(max(used), unit="s", tz="UTC")
    return out
