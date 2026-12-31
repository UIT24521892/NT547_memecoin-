"""Nhóm feature pool liquidity (tiền tố `lq_`), tính cho MỘT pool tại cutoff từ chuỗi dự trữ phía quote.

Module làm gì: lấy dự trữ phía quote ở điểm cuối cùng trước cutoff (log `Sync` của V2, log `Swap` của V3/V4,
giao dịch PumpSwap; xem `reserves.py`), rồi tính pool sâu bao nhiêu USD, một lệnh mua 100 USD đẩy giá lên
bao nhiêu, volume gấp mấy lần thanh khoản và dự trữ quote đổi thế nào mấy ngày gần đây. Riêng pool V2 có
thêm số lần thêm/rút thanh khoản và vị trí LP token. Vì sao cần: LPI (paper §5.3) dựa trên việc pool mỏng
thì vài đô la đã đẩy được giá; rút thanh khoản là dấu hiệu sớm của rug pull.

Đổi ra USD: swap đã thu chưa có giá USD của đồng quote (WETH, ETH, SOL…). `quote_usd_price` suy giá đó từ chính
pool: GeckoTerminal tính giá USD của token = giá theo quote × giá USD của quote, nên với swap cuối mỗi giờ,
giá đóng cửa nến giờ (USD) / giá khớp theo quote ≈ giá USD của quote; lấy trung vị qua các giờ trong cửa sổ.
Tính theo **phía quote** (tiền thật còn trong pool): bản đầu định giá theo phía token bằng giá nến và sai ở
2 pool Ethereum đã bị rút sạch quote trong ngày cutoff (phát hiện 2026-12-01).

Quy tắc thời điểm: chỉ dùng điểm dự trữ và sự kiện có `block_ts` trong ngày cutoff hoặc trước đó.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from ..indicators import wash_trading as wt
from ..indicators.lpi import utc_day

NAN = float("nan")
NAMES = ("lq_liquidity_usd", "lq_price_impact_buy", "lq_turnover_7d", "lq_reserve_quote_change", "lq_n_burn_events_7d",
         "lq_n_mint_events_7d", "lq_lp_burned_share", "lq_lp_creator_share", "lq_lp_top_holder_share",
         "lq_lp_removed_over_minted")


def quote_usd_price(swaps: pd.DataFrame | None, hourly: pd.DataFrame, cutoff: Any, window_days: int) -> float:
    """Giá USD của 1 đơn vị quote, suy từ swap cuối mỗi giờ và nến giờ cùng giờ, trong cửa sổ kết thúc ở cutoff.

    `swaps`: cột `block_time, amount_token, amount_quote` (đã chia decimals). `hourly`: cột `ts, close`.
    Trả NaN nếu không có giờ nào ghép được.
    """
    if swaps is None or swaps.empty or hourly.empty:
        return NAN
    start = utc_day(cutoff) - pd.Timedelta(days=window_days - 1)
    rows = wt.filter_as_of(swaps, "block_time", cutoff)
    wt.assert_as_of(rows, "block_time", cutoff)
    rows = rows.assign(block_time=wt.to_utc_ts(rows["block_time"]), amount_token=pd.to_numeric(rows["amount_token"]),
                       amount_quote=pd.to_numeric(rows["amount_quote"]))
    rows = rows[(rows["block_time"] >= start) & (rows["amount_token"] > 0) & (rows["amount_quote"] > 0)]
    if rows.empty:
        return NAN
    last = rows.sort_values("block_time").groupby(rows["block_time"].dt.floor("h")).tail(1)
    candles = hourly.assign(hour=wt.to_utc_ts(hourly["ts"]).dt.floor("h")).drop_duplicates("hour", keep="last")
    joined = last.assign(hour=last["block_time"].dt.floor("h")).merge(candles[["hour", "close"]], on="hour")
    joined = joined[joined["close"] > 0]
    if joined.empty:
        return NAN
    return float((joined["close"] * joined["amount_token"] / joined["amount_quote"]).median())


def price_impact_buy(quote_side_usd: float, buy_usd: float) -> float:
    """Mức tăng giá tức thời khi mua `buy_usd` vào pool x·y = k có phía quote trị giá `quote_side_usd` (không phí).

    Giá mới / giá cũ = ((x + dx) / x)², nên kết quả = (1 + dx/x)² − 1; trùng `price_change_for_quote_in` với
    fee = 0 (có test), nhưng không chia cho dự trữ token còn lại nên vẫn tính được khi pool gần cạn quote.
    """
    return (1 + buy_usd / quote_side_usd) ** 2 - 1


def reserve_at(reserves: pd.DataFrame, as_of_ts: int) -> float | None:
    """Dự trữ quote ở điểm cuối cùng có `block_ts` <= `as_of_ts`; chưa có điểm nào thì None."""
    past = reserves[reserves["block_ts"] <= as_of_ts]
    return float(past.sort_values(["block_ts", "seq"])["reserve_quote"].iloc[-1]) if len(past) else None


def _number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return NAN


def liquidity_features(reserves: pd.DataFrame | None, cutoff: Any, th: dict[str, Any], *, quote_usd: float,
                       volume_usd_window: float, events: pd.DataFrame | None = None,
                       lp_row: dict[str, Any] | None = None) -> dict[str, Any]:
    """Feature `lq_` của một pool.

    `reserves`: cột `block_ts` (epoch giây), `seq` (thứ tự trong block), `reserve_quote` (đơn vị quote nguyên);
    None nếu không có dữ liệu. `events`: `liquidity_events.csv` của pool V2 (để đếm Mint/Burn); None với loại
    pool khác. `lp_row`: dòng của token trong `lp_summary.csv` (chỉ V2). `quote_usd`: giá USD của 1 quote.
    `volume_usd_window`: volume USD theo nến ngày trong cửa sổ `window_days`.
    """
    params = th["features"]
    out: dict[str, Any] = {"lq_available": 0, "max_input_ts": None}
    out.update({name: NAN for name in NAMES})
    if reserves is None or reserves.empty:
        return out
    points = reserves.assign(block_ts=pd.to_numeric(reserves["block_ts"]).astype("int64"))
    points = wt.filter_as_of(points, "block_ts", cutoff)
    wt.assert_as_of(points, "block_ts", cutoff)
    if points.empty:
        return out
    end = wt.cutoff_end(cutoff)
    now = reserve_at(points, int(end.timestamp()) - 1)
    out.update({"lq_available": 1, "max_input_ts": pd.Timestamp(int(points["block_ts"].max()), unit="s", tz="UTC")})
    before = reserve_at(points, int((end - pd.Timedelta(days=int(params["recent_days"]))).timestamp()) - 1)
    if before is not None and before > 0:
        out["lq_reserve_quote_change"] = now / before - 1
    if quote_usd == quote_usd and quote_usd > 0 and now > 0:
        quote_side_usd = now * quote_usd
        out["lq_liquidity_usd"] = 2 * quote_side_usd
        out["lq_price_impact_buy"] = price_impact_buy(quote_side_usd, float(params["price_impact_buy_usd"]))
        out["lq_turnover_7d"] = volume_usd_window / out["lq_liquidity_usd"]

    if events is not None and not events.empty:
        rows = events.assign(block_ts=pd.to_numeric(events["block_ts"]))
        rows = wt.filter_as_of(rows, "block_ts", cutoff)
        wt.assert_as_of(rows, "block_ts", cutoff)
        window_start = int((utc_day(cutoff) - pd.Timedelta(days=int(params["window_days"]) - 1)).timestamp())
        in_window = rows[rows["block_ts"] >= window_start]
        out["lq_n_burn_events_7d"] = int((in_window["type"] == "burn").sum())
        out["lq_n_mint_events_7d"] = int((in_window["type"] == "mint").sum())
        if len(rows):
            out["max_input_ts"] = max(out["max_input_ts"], pd.Timestamp(int(rows["block_ts"].max()), unit="s", tz="UTC"))
    if lp_row and lp_row.get("lp_status") == "reconstructed" and lp_row.get("sanity_status") == "pass":
        out["lq_lp_burned_share"] = _number(lp_row.get("burn_share"))
        out["lq_lp_creator_share"] = _number(lp_row.get("creator_share"))
        out["lq_lp_top_holder_share"] = _number(lp_row.get("top_holder_share"))
        out["lq_lp_removed_over_minted"] = _number(lp_row.get("lp_burned_over_minted"))
    return out
