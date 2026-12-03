"""Nhóm feature trading graph (tiền tố `tg_`), tính từ swap có địa chỉ ví của MỘT pool tại cutoff.

Module làm gì: đếm số ví và số swap trong 7 ngày trước cutoff, đo volume dồn vào bao nhiêu ví, và phần
volume đến từ ví vừa mua vừa bán trong cùng ngày (kiểu wash trading của paper §5.2). Vì sao cần: nến
OHLCV không cho biết ai giao dịch; cùng một mức volume có thể do 500 ví hay do 3 ví tự mua bán với nhau.

Một swap trên DEX là ví ↔ pool, nên "graph" ở đây là quan hệ ví–ngày như paper, không phải đồ thị ví → ví
(docs/FEATURES.md Mục 3.2). Lượng tính bằng đơn vị cấu hình `wash_trading.zero_risk.unit` (mặc định quote).

Quy tắc thời điểm: chỉ dùng swap có `block_time` trong cửa sổ [cutoff − window + 1 ngày, hết ngày cutoff].
Khi cửa sổ chưa được thu đủ (`window_complete=False`, do chạm trần swap) thì mọi số đo để trống: tỷ lệ tính
trên một phần cửa sổ sẽ lệch về các ngày sát cutoff.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from ..indicators import wash_trading as wt
from ..indicators.lpi import utc_day
from .concentration import hhi, top_k_share

NAN = float("nan")
QUOTE_COLUMNS = ("quote_mint", "quote_token")
RATIO_NAMES = ("tg_traders_per_kusd", "tg_buy_ratio_7d", "tg_trader_hhi", "tg_two_sided_volume_share",
               "tg_zero_risk_volume_share")


def _empty(th: dict[str, Any], window_complete: bool) -> dict[str, Any]:
    out: dict[str, Any] = {"tg_available": 0, "tg_window_incomplete": int(not window_complete),
                           "tg_n_swaps_7d": NAN, "tg_n_traders_7d": NAN, "tg_mixed_quote": NAN}
    out.update({name: NAN for name in RATIO_NAMES})
    out.update({f"tg_top{k}_volume_share": NAN for k in th["features"]["trader_top_k"]})
    out["max_input_ts"] = None
    return out


def trading_graph_features(swaps: pd.DataFrame | None, cutoff: Any, th: dict[str, Any], *,
                           window_complete: bool, volume_usd_window: float | None = None) -> dict[str, Any]:
    """Feature `tg_` của một pool tại `cutoff`.

    `swaps`: swap của đúng một pool, cột `block_time, trader, side, amount_quote` (thêm `amount_usd` nếu
    đơn vị cấu hình là usd); None nếu pool chưa có bảng swap.
    `window_complete`: bộ thu đã đọc đủ từ đầu cửa sổ tới cutoff hay chưa.
    `volume_usd_window`: tổng volume USD theo nến ngày trong cùng cửa sổ, làm mẫu số so được giữa các pool
    có đồng quote khác nhau (số ví trên mỗi 1.000 USD).
    """
    if swaps is None or not window_complete:
        return _empty(th, window_complete)
    window = int(th["features"]["window_days"])
    start = utc_day(cutoff) - pd.Timedelta(days=window - 1)
    kept = wt.filter_as_of(swaps, "block_time", cutoff)
    wt.assert_as_of(kept, "block_time", cutoff)
    kept = kept[wt.to_utc_ts(kept["block_time"]) >= start]

    out = _empty(th, window_complete)
    out.update({"tg_available": 1, "tg_n_swaps_7d": len(kept), "tg_n_traders_7d": int(kept["trader"].nunique())})
    out["max_input_ts"] = wt.to_utc_ts(kept["block_time"]).max() if len(kept) else None
    if volume_usd_window is not None and volume_usd_window > 0:
        out["tg_traders_per_kusd"] = out["tg_n_traders_7d"] / (volume_usd_window / 1000)
    quote_col = next((c for c in QUOTE_COLUMNS if c in kept), None)
    out["tg_mixed_quote"] = int(bool(quote_col and kept[quote_col].nunique() > 1))
    if kept.empty or out["tg_mixed_quote"]:
        return out  # không có swap, hoặc lẫn nhiều đồng quote nên không cộng lượng được

    wash_th = th["wash_trading"]
    makers = wt.maker_daily(kept.assign(pool_address="pool"), wt.unit_of(wash_th))
    total = float(makers["total"].sum())
    if total <= 0:
        return out
    per_trader = makers.groupby("maker")["total"].sum().tolist()
    out["tg_buy_ratio_7d"] = float(makers["buy"].sum()) / total
    for k in th["features"]["trader_top_k"]:
        out[f"tg_top{k}_volume_share"] = top_k_share(per_trader, int(k))
    out["tg_trader_hhi"] = hhi(per_trader)
    out["tg_two_sided_volume_share"] = float(makers.loc[makers["both"], "total"].sum()) / total
    out["tg_zero_risk_volume_share"] = float(wt.zero_risk_makers(makers, wash_th)["total"].sum()) / total
    return out
