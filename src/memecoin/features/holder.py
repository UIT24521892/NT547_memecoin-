"""Nhóm feature holder concentration (tiền tố `hc_`), tính từ holder snapshot của MỘT token tại cutoff.

Module làm gì: từ bảng "địa chỉ nào nắm bao nhiêu token tại cutoff" tính tỷ trọng top-1/top-10, HHI, Gini,
hệ số Nakamoto, số holder và mức tăng số holder mấy ngày gần đây. Vì sao cần: paper §5.1.1 coi top-10 nắm
> 30% tổng cung là dấu hiệu rủi ro; token mà vài ví nắm gần hết thì vài ví đó quyết định được giá.

Chỉ dùng snapshot có `quality` là `exact` hoặc `approx` (xem `snapshot_quality` và configs/chains.yaml); loại khác thì cả nhóm
để trống. Mẫu số là tổng cung tại cutoff = tổng mọi số dư trong snapshot. Khi xếp hạng holder, bỏ các loại
địa chỉ liệt kê ở `holder_concentration.exclude` của configs/thresholds.yaml (pool, burn, CEX đã biết): chúng
không phải người nắm giữ có thể bán.

Quy tắc thời điểm: snapshot phải có `snapshot_time` trong ngày cutoff hoặc trước đó; lệnh chuyển dùng để đếm
holder mấy ngày trước được lọc lại theo cutoff ngay trong hàm.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from ..indicators import wash_trading as wt
from .concentration import gini, hhi, nakamoto, top_k_share
from .holder_snapshot import apply_transfers

NAN = float("nan")
USABLE_QUALITY = ("exact", "approx")
# Tên trong config → các cột cờ của holder snapshot. Hook của Uniswap V4 giữ token thay pool nên đi cùng pool.
EXCLUDE_FLAGS = {"pool": ("is_pool", "is_hook"), "burn": ("is_burn",), "known_cex": ("is_known_cex",)}


def _flag(series: pd.Series) -> pd.Series:
    """Cột cờ đọc từ CSV là chuỗi 'True'/'False'; đổi về bool."""
    return series.astype(str).str.lower() == "true"


def int_sum(values: Any) -> int:
    """Cộng bằng số nguyên Python: số dư raw vượt 64 bit, không để pandas cộng (tràn số hoặc ra chuỗi rỗng)."""
    return sum(int(value) for value in values)


def _excluded(snapshot: pd.DataFrame, names: list[str]) -> pd.Series:
    mask = pd.Series(False, index=snapshot.index)
    for name in names:
        if name not in EXCLUDE_FLAGS:
            raise ValueError(f"holder_concentration.exclude có tên lạ: {name!r}")
        for column in EXCLUDE_FLAGS[name]:
            mask |= _flag(snapshot[column])
    return mask


def _blank(th: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"hc_available": 0, "hc_n_holders": NAN, "hc_hhi": NAN, "hc_gini": NAN,
                           "hc_nakamoto": NAN, "hc_top10_gt_threshold": NAN, "hc_pool_share": NAN,
                           "hc_burn_share": NAN, "hc_quality_approx": NAN, "max_input_ts": None}
    out.update({f"hc_top{k}_share": NAN for k in th["features"]["holder_top_k"]})
    return out


def holder_features(snapshot: pd.DataFrame | None, cutoff: Any, th: dict[str, Any], *,
                    quality: str | None) -> dict[str, Any]:
    """Feature `hc_` của một token.

    `snapshot`: các dòng của token trong `holder_snapshots.csv` (cột `address, balance_raw, snapshot_time` và
    các cờ `is_*`); None nếu không dựng được. `quality`: xếp loại snapshot trong manifest.
    """
    out = _blank(th)
    if snapshot is None or snapshot.empty or quality not in USABLE_QUALITY:
        return out
    wt.assert_as_of(snapshot, "snapshot_time", cutoff)
    balances = pd.Series([int(value) for value in snapshot["balance_raw"]], index=snapshot.index, dtype=object)
    if (balances < 0).any():
        raise ValueError("holder snapshot có số dư âm")
    supply = int_sum(balances)
    if supply <= 0:
        return out
    rules = th["holder_concentration"]
    excluded = _excluded(snapshot, list(rules["exclude"]))
    ranked = [value for value in balances[~excluded].tolist() if value > 0]
    out.update({"hc_available": 1, "hc_n_holders": len(ranked), "hc_quality_approx": int(quality == "approx"),
                "max_input_ts": wt.to_utc_ts(snapshot["snapshot_time"]).max()})
    for k in th["features"]["holder_top_k"]:
        out[f"hc_top{k}_share"] = top_k_share(ranked, int(k), total=supply) if ranked else 0.0
    out["hc_hhi"] = hhi(ranked, total=supply) if ranked else 0.0
    out["hc_gini"] = gini(ranked)
    count = nakamoto(ranked, float(th["features"]["nakamoto_share_gt"]), total=supply)
    out["hc_nakamoto"] = NAN if count is None else count
    if "hc_top10_share" in out:
        out["hc_top10_gt_threshold"] = int(out["hc_top10_share"] * 100 > rules["top10_share_pct_gt"])
    out["hc_pool_share"] = int_sum(balances[_flag(snapshot["is_pool"]) | _flag(snapshot["is_hook"])]) / supply
    out["hc_burn_share"] = int_sum(balances[_flag(snapshot["is_burn"])]) / supply
    return out


def holder_count_at(transfers: pd.DataFrame, as_of_ts: int, skip: set[str]) -> int:
    """Số địa chỉ có số dư > 0 sau mọi lệnh chuyển có `block_ts` <= `as_of_ts`, không đếm địa chỉ trong `skip`."""
    past = transfers[transfers["block_ts"].astype(int) <= as_of_ts]
    balances, _, _ = apply_transfers(past.to_dict("records"))
    return sum(1 for address, value in balances.items() if value > 0 and address not in skip)


def holder_growth(transfers: pd.DataFrame, snapshot: pd.DataFrame, cutoff: Any, th: dict[str, Any]) -> float:
    """Số holder tại cutoff / số holder `recent_days` ngày trước đó − 1; mốc trước chưa có holder thì NaN.

    Cả hai mốc đếm lại từ cùng một bảng lệnh chuyển và bỏ cùng một danh sách địa chỉ, để tử và mẫu so được.
    """
    end = wt.cutoff_end(cutoff)
    transfers = transfers.assign(block_ts=pd.to_numeric(transfers["block_ts"]))  # CSV đọc dạng chuỗi
    past = wt.filter_as_of(transfers, "block_ts", cutoff)
    wt.assert_as_of(past, "block_ts", cutoff)
    skip = set(snapshot.loc[_excluded(snapshot, list(th["holder_concentration"]["exclude"])), "address"].str.lower())
    recent = int(th["features"]["recent_days"])
    now = holder_count_at(past, int(end.timestamp()) - 1, skip)
    before = holder_count_at(past, int((end - pd.Timedelta(days=recent)).timestamp()) - 1, skip)
    return now / before - 1 if before > 0 else NAN
