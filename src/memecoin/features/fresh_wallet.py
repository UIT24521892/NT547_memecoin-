"""Feature "ví mới" (fresh address) thuộc nhóm holder concentration (tiền tố `hc_fresh_`), cho MỘT token EVM.

Module làm gì: lấy N holder lớn nhất tại cutoff (đã loại pool, hook, burn, creator, factory, contract), xem mỗi ví
bắt đầu hoạt động trên chuỗi từ khi nào, rồi tính phần tổng cung nằm ở các ví "mới".
Vì sao cần: paper chính §5.1.1 (trang 3938, PDF 9) mô tả creator rải token ra nhiều ví mới tạo ("wallets with
no prior blockchain history") để trông như sở hữu phân tán, và coi > 30% cung ở ví mới là bất thường.

Định nghĩa "mới" (đề xuất, paper không cho số ngày; `thresholds.yaml` mục `features.fresh_wallet`):
- `anchor: first_receipt` (mặc định): hoạt động đầu tiên của ví không sớm hơn `max_prior_days` ngày trước lần
  đầu ví nhận token này. Nghĩa là trước khi có token này, ví gần như không có lịch sử.
- `anchor: cutoff`: hoạt động đầu tiên của ví nằm trong `max_prior_days` ngày trước hết ngày cutoff.

Quy tắc thời điểm: "hoạt động đầu tiên" dùng = min(bản ghi sớm nhất từ Blockscout, lần đầu nhận token này từ
log Transfer ≤ cutoff). Lần nhận token sau cutoff là rò rỉ → LeakageError. Bản ghi Blockscout sau cutoff
không được dùng làm giá trị (chỉ dùng khi sớm hơn cutoff), nên kết quả không đổi khi thêm dữ liệu tương lai.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from ..indicators import wash_trading as wt
from .holder import USABLE_QUALITY, _flag, int_sum

NAN = float("nan")
DAY_SECONDS = 86400
# Cờ của holder snapshot làm địa chỉ KHÔNG được xét là ví người (đều là trạng thái tại cutoff).
EXCLUDE_COLUMNS = ("is_pool", "is_selected_pool", "is_hook", "is_burn", "is_creator", "is_factory", "is_contract",
                   "is_known_cex")


def _num(value: Any) -> float | None:
    """Giây Unix từ ô CSV (có thể rỗng/NaN) → float hoặc None."""
    if value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() in ("", "nan", "None"):
        return None
    return float(value)


def select_top_holders(snapshot: pd.DataFrame, n: int, *, contracts: set[str] | None = None) -> pd.DataFrame:
    """N holder lớn nhất (số dư > 0) sau khi loại các cờ ở `EXCLUDE_COLUMNS` và địa chỉ trong `contracts`.

    `contracts`: địa chỉ đã là contract tại cutoff theo kiểm tra riêng (bộ thu ví), bổ sung cho cờ `is_contract`
    của snapshot vốn chỉ được kiểm cho vài chục holder đầu. Trả bảng có cột `address, balance, rank`.
    """
    contracts = {a.lower() for a in (contracts or set())}
    mask = pd.Series(False, index=snapshot.index)
    for column in EXCLUDE_COLUMNS:
        if column in snapshot:
            mask |= _flag(snapshot[column])
    rows = snapshot.loc[~mask, ["address", "balance_raw"]].copy()
    rows["address"] = rows["address"].str.lower()
    rows = rows[~rows["address"].isin(contracts)]
    rows["balance"] = [int(v) for v in rows["balance_raw"]]
    rows = rows[rows["balance"] > 0]
    # sắp theo số dư giảm dần (số nguyên Python, không tràn), hoà thì theo địa chỉ để kết quả cố định
    ordered = sorted(zip(rows["address"], rows["balance"]), key=lambda x: (-x[1], x[0]))[:n]
    return pd.DataFrame({"address": [a for a, _ in ordered], "balance": pd.Series([b for _, b in ordered], dtype=object),
                         "rank": range(1, len(ordered) + 1)})


def first_receipts(transfers: pd.DataFrame, cutoff: Any) -> dict[str, int]:
    """Lần đầu mỗi địa chỉ nhận token (giây Unix), chỉ tính lệnh chuyển trong ngày cutoff hoặc trước đó."""
    moves = transfers.assign(block_ts=pd.to_numeric(transfers["block_ts"]))
    moves = wt.filter_as_of(moves, "block_ts", cutoff)
    wt.assert_as_of(moves, "block_ts", cutoff)
    first = moves.groupby(moves["to_address"].str.lower())["block_ts"].min()
    return {address: int(ts) for address, ts in first.items()}


def is_fresh(first_activity_ts: Any, first_receipt_ts: Any, cutoff: Any, rule: dict[str, Any]) -> bool | None:
    """Ví có "mới" không theo `rule` (anchor, max_prior_days). Không đủ dữ liệu → None.

    `first_activity_ts`: bản ghi sớm nhất theo Blockscout (có thể None); `first_receipt_ts`: lần đầu nhận token
    này (≤ cutoff, nếu không → LeakageError).
    """
    end = int(wt.cutoff_end(cutoff).timestamp())
    receipt = _num(first_receipt_ts)
    if receipt is not None and receipt >= end:
        raise wt.LeakageError(f"lần nhận token đầu tiên sau cutoff {cutoff}")
    api = _num(first_activity_ts)
    if api is not None and api >= end:
        api = None  # bản ghi sau cutoff không dùng làm giá trị
    known = [t for t in (api, receipt) if t is not None]
    if not known:
        return None
    first = min(known)
    window = float(rule["max_prior_days"]) * DAY_SECONDS
    if rule["anchor"] == "first_receipt":
        if receipt is None:
            return None
        return receipt - first <= window
    if rule["anchor"] == "cutoff":
        return first >= end - window
    raise ValueError(f"fresh_wallet.anchor lạ: {rule['anchor']!r}")


def fresh_wallet_features(snapshot: pd.DataFrame | None, activity: pd.DataFrame | None, receipts: dict[str, int] | None,
                          cutoff: Any, th: dict[str, Any], *, quality: str | None,
                          rule: dict[str, Any] | None = None) -> dict[str, Any]:
    """Feature ví mới của một token.

    `snapshot`: holder snapshot tại cutoff (như `holder_features`). `activity`: bảng `address_first_activity.csv`
    (cột `address, first_activity_ts, contract_creation_ts`), có thể chứa nhiều địa chỉ hơn cần. `receipts`:
    kết quả `first_receipts` trên `transfers.csv` của token. `rule`: ghi đè `features.fresh_wallet` khi chạy độ nhạy.

    Ra: `hc_fresh_available`, `hc_fresh_top{N}_share` (phần TỔNG CUNG ở ví mới trong N holder), `hc_fresh_top{N}_n`,
    `hc_fresh_gt_threshold` (share > ngưỡng paper 30%), `hc_fresh_resolved` (số ví trong N đã biết thời điểm đầu).
    Có ví trong N chưa biết thời điểm đầu thì share để trống (NaN), không đoán.
    """
    rule = dict(th["features"]["fresh_wallet"], **(rule or {}))
    n = int(rule["top_n"])
    share_name, count_name = f"hc_fresh_top{n}_share", f"hc_fresh_top{n}_n"
    out: dict[str, Any] = {"hc_fresh_available": 0, share_name: NAN, count_name: NAN, "hc_fresh_gt_threshold": NAN,
                           "hc_fresh_resolved": NAN, "max_input_ts": None}
    if snapshot is None or snapshot.empty or quality not in USABLE_QUALITY or activity is None:
        return out
    wt.assert_as_of(snapshot, "snapshot_time", cutoff)
    supply = int_sum(snapshot["balance_raw"])
    if supply <= 0:
        return out
    end = int(wt.cutoff_end(cutoff).timestamp())
    act = activity.assign(address=activity["address"].str.lower()).drop_duplicates("address").set_index("address")
    contracts = {a for a, ts in act.get("contract_creation_ts", pd.Series(dtype=object)).items()
                 if _num(ts) is not None and _num(ts) < end}
    top = select_top_holders(snapshot, n, contracts=contracts)
    receipts = receipts or {}
    fresh_balance, fresh_n, resolved, used = 0, 0, 0, []
    for address, balance in zip(top["address"], top["balance"]):
        api = act["first_activity_ts"].get(address) if address in act.index else None
        verdict = is_fresh(api, receipts.get(address), cutoff, rule)
        if verdict is None:
            continue
        resolved += 1
        used += [t for t in (_num(api), _num(receipts.get(address))) if t is not None and t < end]
        if verdict:
            fresh_balance += balance
            fresh_n += 1
    out.update({"hc_fresh_resolved": resolved, "max_input_ts": wt.to_utc_ts(snapshot["snapshot_time"]).max()})
    if used:
        out["max_input_ts"] = max(out["max_input_ts"], pd.Timestamp(max(used), unit="s", tz="UTC"))
    if resolved < len(top) or not len(top):
        return out
    share = fresh_balance / supply
    pct = float(th["holder_concentration"]["bundle_fresh_airdrop_share_pct_gt"])
    out.update({"hc_fresh_available": 1, share_name: share, count_name: fresh_n,
                "hc_fresh_gt_threshold": int(share * 100 > pct)})
    return out
