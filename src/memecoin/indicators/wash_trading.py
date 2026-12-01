"""IND-1 wash trading: sàng lọc nến ngày rồi xác minh bằng swap có địa chỉ.

Mọi ngưỡng nhận từ dict `th` (mục `wash_trading` của configs/thresholds.yaml),
không hard-code ở đây. Hàm thuần: nhận DataFrame, trả DataFrame.

Quy ước thời gian (as-of): cutoff là một NGÀY (UTC) và bao gồm cả ngày đó.
Dòng dữ liệu có thời điểm >= 00:00 UTC của ngày cutoff + 1 bị loại.
Điểm vào an toàn cho feature là `wash_features_as_of`.

Đơn vị lượng cho zero-risk / circular đọc từ `zero_risk.unit` (`quote` | `usd`), không
tự chuyển đổi: `usd` mà cột `amount_usd` chưa đủ thì báo lỗi. Xem docs/INDICATORS_WASH.md.
"""
from __future__ import annotations

import copy
from typing import Any

import pandas as pd

DAY = pd.Timedelta(days=1)
MAKER_COLS = ["pool_address", "day", "maker"]
PREV_ZERO_MODES = ("as_infinite", "skip")
UNITS = ("quote", "usd")


class LeakageError(AssertionError):
    """Có dòng dữ liệu có thời điểm sau cutoff."""


# ---------------------------------------------------------------- thời gian
def to_utc_ts(series: pd.Series) -> pd.Series:
    """Đổi cột thời gian (epoch giây hoặc chuỗi ISO) sang datetime UTC."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_datetime(series, unit="s", utc=True)
    return pd.to_datetime(series, utc=True)


def to_utc_day(series: pd.Series) -> pd.Series:
    """Cắt về 00:00 UTC của ngày."""
    return to_utc_ts(series).dt.floor("D")


def cutoff_end(cutoff: Any) -> pd.Timestamp:
    """Mốc loại trừ: 00:00 UTC của ngày sau cutoff."""
    c = pd.Timestamp(cutoff)
    c = c.tz_localize("UTC") if c.tzinfo is None else c.tz_convert("UTC")
    return c.floor("D") + DAY


def filter_as_of(df: pd.DataFrame, time_col: str, cutoff: Any) -> pd.DataFrame:
    """Giữ các dòng có thời điểm trong ngày cutoff hoặc trước đó."""
    return df[to_utc_ts(df[time_col]) < cutoff_end(cutoff)]


def assert_as_of(df: pd.DataFrame, time_col: str, cutoff: Any) -> None:
    """Báo lỗi nếu còn dòng nào sau cutoff (dùng làm chốt chặn rò rỉ)."""
    if len(df) and (to_utc_ts(df[time_col]) >= cutoff_end(cutoff)).any():
        raise LeakageError(f"cột {time_col} có dòng sau cutoff {cutoff}")


def apply_cutoffs(df: pd.DataFrame, time_col: str, cutoff_by_pool: pd.Series) -> pd.DataFrame:
    """Lọc as-of theo cutoff riêng từng pool (index pool_address) rồi assert lại.

    Cửa vào as-of dùng chung cho script chạy thật và `wash_features_as_of`.
    """
    if df.empty:
        return df
    end = df["pool_address"].map(cutoff_by_pool).map(cutoff_end)
    out = df[to_utc_ts(df[time_col]) < end]
    end_out = out["pool_address"].map(cutoff_by_pool).map(cutoff_end)
    if len(out) and (to_utc_ts(out[time_col]) >= end_out).any():
        raise LeakageError(f"cột {time_col} có dòng sau cutoff của pool")
    return out


# ------------------------------------------------------------------ pha 1
def screen_daily(ohlcv_day: pd.DataFrame, th: dict) -> pd.DataFrame:
    """Sàng lọc nến ngày: volume tăng > X% so với hôm trước VÀ |return| < Y%.

    Cột vào: pool_address, ts, close, volume_usd (mỗi pool một nến/ngày).
    Ngày hôm trước phải là nến thật của đúng ngày lịch liền trước: thiếu nến
    thì chỉ số là NaN và không gắn cờ (thiếu nến KHÔNG phải volume 0).
    `screening.prev_volume_zero`: volume hôm trước = 0 thì `as_infinite` (như pct_change
    của notebook: +inf nên gắn cờ nếu volume > 0) hoặc `skip` (không xác định, không cờ).
    Hai ngày liên tiếp đều 0 luôn là không xác định.
    """
    s = th["screening"]
    mode = s.get("prev_volume_zero")
    if mode not in PREV_ZERO_MODES:
        raise ValueError(f"screening.prev_volume_zero={mode!r} không hợp lệ, cần một trong {PREV_ZERO_MODES}")
    d = ohlcv_day[["pool_address", "ts", "close", "volume_usd"]].copy()
    d["day"] = to_utc_day(d["ts"])
    d = d.drop_duplicates(["pool_address", "day"]).sort_values(["pool_address", "day"])
    g = d.groupby("pool_address")
    prev_ok = (d["day"] - g["day"].shift(1)) == DAY
    prev_vol = g["volume_usd"].shift(1).where(prev_ok)
    prev_close = g["close"].shift(1).where(prev_ok)
    vol_chg = (d["volume_usd"] / prev_vol - 1) * 100
    ret = (d["close"] / prev_close - 1) * 100
    zero_prev_mask = prev_vol == 0
    vol_chg = vol_chg.where(~zero_prev_mask, float("inf") if mode == "as_infinite" else float("nan"))
    vol_chg = vol_chg.where(~(zero_prev_mask & (d["volume_usd"] == 0)), float("nan"))
    d["volume_change_pct"] = vol_chg
    d["return_pct"] = ret
    d["flagged"] = (d["volume_change_pct"].abs() > s["volume_change_pct_gt"]) & (
        d["return_pct"].abs() < s["abs_return_pct_lt"]
    )
    return d.reset_index(drop=True)


# ------------------------------------------------------------------ pha 2
def pick_amount(swaps: pd.DataFrame, unit: str) -> pd.Series:
    """Cột lượng theo đơn vị cấu hình. Không tự chuyển đổi, thiếu USD thì báo lỗi."""
    if unit not in UNITS:
        raise ValueError(f"zero_risk.unit={unit!r} không hỗ trợ, cần một trong {UNITS}")
    if unit == "usd":
        if "amount_usd" not in swaps or swaps["amount_usd"].isna().any():
            raise ValueError("zero_risk.unit=usd nhưng amount_usd chưa đủ giá trị; dùng unit=quote")
        return swaps["amount_usd"].astype(float)
    return swaps["amount_quote"].astype(float)


def unit_of(th: dict) -> str:
    """Đơn vị lượng từ config (rỗng nếu thiếu khoá, sẽ báo lỗi ở pick_amount)."""
    return th["zero_risk"].get("unit", "")


def maker_daily(swaps: pd.DataFrame, unit: str) -> pd.DataFrame:
    """Gộp swap thành (pool, ngày, maker): buy, sell, total (cùng đơn vị)."""
    cols = MAKER_COLS + ["buy", "sell", "total", "both"]
    if swaps.empty:
        return pd.DataFrame(columns=cols)
    amt = pick_amount(swaps, unit)
    sw = swaps.reset_index(drop=True)
    amt = amt.reset_index(drop=True)
    d = pd.DataFrame({
        "pool_address": sw["pool_address"],
        "day": to_utc_day(sw["block_time"]),
        "maker": sw["trader"],
        "buy": amt.where(sw["side"] == "buy", 0.0),
        "sell": amt.where(sw["side"] == "sell", 0.0),
    })
    m = d.groupby(MAKER_COLS, as_index=False)[["buy", "sell"]].sum()
    m["total"] = m["buy"] + m["sell"]
    m["both"] = (m["buy"] > 0) & (m["sell"] > 0)
    return m[cols]


def zero_risk_makers(md: pd.DataFrame, th: dict) -> pd.DataFrame:
    """Maker vừa mua vừa bán với |B-S|/(B+S)*100 <= ngưỡng (artifact: cell 18)."""
    z = md[md["both"]].copy()
    z["imbalance_pct"] = (z["buy"] - z["sell"]).abs() * 100 / z["total"]
    return z[z["imbalance_pct"] <= th["zero_risk"]["max_imbalance_pct"]]


def circular_days(md: pd.DataFrame, th: dict) -> pd.DataFrame:
    """Ngày mà maker vừa mua vừa bán chiếm >= X% volume ngày (không phải dò chu trình ví)."""
    c = th["circular_volume"]
    g = md.groupby(["pool_address", "day"])
    out = g["total"].sum().rename("day_volume").to_frame()
    out["both_volume"] = md[md["both"]].groupby(["pool_address", "day"])["total"].sum()
    out["both_volume"] = out["both_volume"].fillna(0.0)
    out["n_makers"] = g["maker"].nunique()
    out["circular_share_pct"] = out["both_volume"] / out["day_volume"].where(out["day_volume"] > 0) * 100
    thr = c["min_share_pct"]
    op = c.get("comparison", ">=")
    out["is_circular"] = out["circular_share_pct"] > thr if op == ">" else out["circular_share_pct"] >= thr
    return out.reset_index()


def coordinated_makers(md: pd.DataFrame, days: pd.DataFrame, th: dict) -> pd.DataFrame:
    """Maker có mặt ở MỌI ngày wash-nghi-ngờ đã xác minh được của token (>= min_days ngày).

    `days`: cột pool_address, day (các ngày sàng lọc có dữ liệu swap đầy đủ).
    Trả (pool, maker, n_days). Theo notebook: không đòi maker vừa mua vừa bán.
    """
    min_days = th["coordinated_network"]["min_days"]
    keyed = md.merge(days[["pool_address", "day"]].drop_duplicates(), on=["pool_address", "day"])
    n_days = days.drop_duplicates(["pool_address", "day"]).groupby("pool_address")["day"].nunique()
    per_maker = keyed.groupby(["pool_address", "maker"])["day"].nunique().rename("n_days").reset_index()
    per_maker["token_days"] = per_maker["pool_address"].map(n_days)
    ok = (per_maker["n_days"] == per_maker["token_days"]) & (per_maker["token_days"] >= min_days)
    return per_maker[ok][["pool_address", "maker", "n_days"]]


def verify_days(flagged_days: pd.DataFrame, swaps: pd.DataFrame, th: dict) -> pd.DataFrame:
    """Pha 2 cho các ngày đã gắn cờ và có swap đầy đủ. Trả 1 dòng/(pool, ngày).

    `flagged_days`: cột pool_address, day (chỉ ngày verifiable).
    Cột ra: is_zero_risk, n_zero_risk_makers, is_circular, circular_share_pct,
    is_coordinated, n_coordinated_makers, day_volume, n_makers, is_event.
    """
    keys = flagged_days[["pool_address", "day"]].drop_duplicates()
    md_all = maker_daily(swaps, unit_of(th))
    md = md_all.merge(keys, on=["pool_address", "day"])
    cap = th.get("artifact_only_filters", {})
    if cap.get("enabled"):  # như SQL của tác giả: bỏ ngày > N maker TRƯỚC khi tìm maker phối hợp
        nm = md.groupby(["pool_address", "day"])["maker"].nunique().rename("n").reset_index()
        keep = nm[nm["n"] <= cap["max_unique_makers_per_day"]][["pool_address", "day"]]
        keys = keys.merge(keep, on=["pool_address", "day"])
        md = md.merge(keep, on=["pool_address", "day"])
    cols = ["is_zero_risk", "n_zero_risk_makers", "is_circular", "circular_share_pct",
            "is_coordinated", "n_coordinated_makers", "day_volume", "n_makers", "is_event"]
    out = keys.copy()
    if md.empty:
        for c in cols:
            out[c] = False if c.startswith("is_") else 0
        return out
    zr = zero_risk_makers(md, th).groupby(["pool_address", "day"]).size().rename("n_zero_risk_makers")
    cd = circular_days(md, th)
    co = coordinated_makers(md, keys, th)
    co_days = md.merge(co[["pool_address", "maker"]], on=["pool_address", "maker"])
    n_co = co_days.groupby(["pool_address", "day"])["maker"].nunique().rename("n_coordinated_makers")
    out = out.merge(cd, on=["pool_address", "day"], how="left").merge(
        zr.reset_index(), on=["pool_address", "day"], how="left").merge(
        n_co.reset_index(), on=["pool_address", "day"], how="left")
    out["n_zero_risk_makers"] = out["n_zero_risk_makers"].fillna(0).astype(int)
    out["n_coordinated_makers"] = out["n_coordinated_makers"].fillna(0).astype(int)
    out["is_zero_risk"] = out["n_zero_risk_makers"] > 0
    out["is_circular"] = out["is_circular"].fillna(False).astype(bool)
    out["is_coordinated"] = out["n_coordinated_makers"] > 0
    out["is_event"] = out["is_zero_risk"] | out["is_circular"] | out["is_coordinated"]
    return out[["pool_address", "day"] + cols]


def run_pipeline(ohlcv_day: pd.DataFrame, swaps: pd.DataFrame, verifiable: pd.DataFrame,
                 th: dict) -> dict[str, pd.DataFrame]:
    """Sàng lọc rồi xác minh. `verifiable` (pool_address, day) = ngày có swap đầy đủ.

    Trả {"screen": toàn bộ ngày + cờ, "flagged": ngày gắn cờ + verifiable?, "events": kết quả pha 2}.
    """
    scr = screen_daily(ohlcv_day, th)
    flagged = scr[scr["flagged"]][["pool_address", "day", "volume_change_pct", "return_pct", "volume_usd"]]
    vkeys = verifiable[["pool_address", "day"]].drop_duplicates().assign(verifiable=True)
    flagged = flagged.merge(vkeys, on=["pool_address", "day"], how="left")
    flagged["verifiable"] = flagged["verifiable"].fillna(False).astype(bool)
    ev = verify_days(flagged[flagged["verifiable"]], swaps, th)
    return {"screen": scr, "flagged": flagged, "events": ev}


# ------------------------------------------------------------ as-of (chống rò rỉ)
def wash_features_as_of(ohlcv_day: pd.DataFrame, swaps: pd.DataFrame, verifiable: pd.DataFrame,
                        pool: str, cutoff: Any, th: dict) -> dict[str, Any]:
    """Feature wash trading của MỘT pool tại cutoff: chỉ dùng dữ liệu <= ngày cutoff.

    Lọc đầu vào theo cutoff, rồi `assert_as_of` lại làm chốt chặn trước khi tính.
    Trả dict feature và `max_input_ts` (thời điểm lớn nhất thực sự được dùng).
    """
    o = filter_as_of(ohlcv_day[ohlcv_day["pool_address"] == pool], "ts", cutoff)
    s = filter_as_of(swaps[swaps["pool_address"] == pool], "block_time", cutoff)
    v = verifiable[verifiable["pool_address"] == pool]
    v = v[v["day"] < cutoff_end(cutoff)]
    assert_as_of(o, "ts", cutoff)
    assert_as_of(s, "block_time", cutoff)
    res = run_pipeline(o, s, v, th)
    ev = res["events"]
    times = [to_utc_ts(x[c]).max() for x, c in ((o, "ts"), (s, "block_time")) if len(x)]
    return {
        "n_screened_days": int(res["screen"]["flagged"].sum()),
        "n_verifiable_flagged_days": int(res["flagged"]["verifiable"].sum()),
        "n_wash_event_days": int(ev["is_event"].sum()) if len(ev) else 0,
        "max_input_ts": max(times) if times else None,
    }


# ------------------------------------------------------------------ thống kê
def summarize(events: pd.DataFrame, flagged: pd.DataFrame, pool_token: pd.DataFrame,
              swaps: pd.DataFrame, th: dict) -> pd.DataFrame:
    """Tóm tắt theo pool: ngày gắn cờ, ngày verifiable, sự kiện, số maker liên quan.

    `pool_token`: cột pool_address (+ chain, token_address, split, group nếu có).
    """
    ev = events[events["is_event"]] if len(events) else events
    makers = _event_makers(events, swaps, th)
    out = pool_token.drop_duplicates("pool_address").copy()
    gcount = flagged.groupby("pool_address")
    out["flagged_days"] = out["pool_address"].map(gcount.size()).fillna(0).astype(int)
    out["verifiable_days"] = out["pool_address"].map(gcount["verifiable"].sum()).fillna(0).astype(int)
    out["event_days"] = out["pool_address"].map(ev.groupby("pool_address").size()).fillna(0).astype(int)
    for c in ("is_zero_risk", "is_circular", "is_coordinated"):
        out[c.replace("is_", "days_")] = out["pool_address"].map(
            events[events[c]].groupby("pool_address").size() if len(events) else {}).fillna(0).astype(int)
    out["event_makers"] = out["pool_address"].map(makers.groupby("pool_address")["maker"].nunique()).fillna(0).astype(int)
    return out


def _event_makers(events: pd.DataFrame, swaps: pd.DataFrame, th: dict) -> pd.DataFrame:
    """Các maker gắn với ngày sự kiện: zero-risk, hoặc vừa mua vừa bán ở ngày circular, hoặc phối hợp."""
    cols = ["pool_address", "day", "maker"]
    if events.empty or not events["is_event"].any():
        return pd.DataFrame(columns=cols)
    ev_keys = events[events["is_event"]][["pool_address", "day"]]
    md = maker_daily(swaps, unit_of(th)).merge(events[["pool_address", "day"]], on=["pool_address", "day"])
    parts = [zero_risk_makers(md, th)[cols]]
    circ = events[events["is_circular"]][["pool_address", "day"]]
    parts.append(md[md["both"]].merge(circ, on=["pool_address", "day"])[cols])
    co = coordinated_makers(md, events[["pool_address", "day"]], th)
    parts.append(md.merge(co[["pool_address", "maker"]], on=["pool_address", "maker"])[cols])
    return pd.concat(parts).merge(ev_keys, on=["pool_address", "day"]).drop_duplicates()


def recurrence(events: pd.DataFrame) -> pd.DataFrame:
    """Tính lặp lại theo thời gian: số ngày sự kiện mỗi tuần (UTC) và số pool có >= 2 ngày."""
    ev = events[events["is_event"]] if len(events) else events
    if ev.empty:
        return pd.DataFrame(columns=["week", "event_days", "pools"])
    w = ev.assign(week=ev["day"].dt.tz_localize(None).dt.to_period("W").astype(str))
    return w.groupby("week").agg(event_days=("day", "size"), pools=("pool_address", "nunique")).reset_index()


# ------------------------------------------------------------------ độ nhạy
def set_path(th_all: dict, path: str, value: Any) -> dict:
    """Bản sao của config với một khoá `a.b.c` đặt giá trị mới."""
    new = copy.deepcopy(th_all)
    node = new
    *head, last = path.split(".")
    for k in head:
        node = node[k]
    node[last] = value
    return new


def sensitivity(ohlcv_day: pd.DataFrame, swaps: pd.DataFrame, verifiable: pd.DataFrame,
                config: dict) -> pd.DataFrame:
    """Chạy lại với từng ngưỡng lân cận (mỗi lần đổi một ngưỡng, giữ các ngưỡng khác ở mặc định).

    Chỉ chạy các khoá bắt đầu bằng `wash_trading.` trong mục `sensitivity` của config; thêm
    biến thể so sánh circular `>` (artifact) cho đối chiếu.
    """
    runs: list[tuple[str, Any]] = [
        (k, v) for k, vals in config["sensitivity"].items() if k.startswith("wash_trading.") for v in vals
    ]
    runs.append(("wash_trading.circular_volume.comparison", ">"))
    rows = []
    for path, value in runs:
        cfg = set_path(config, path, value)
        th = cfg["wash_trading"]
        res = run_pipeline(ohlcv_day, swaps, verifiable, th)
        ev, fl = res["events"], res["flagged"]
        e = ev[ev["is_event"]] if len(ev) else ev
        mk = _event_makers(ev, swaps, th)
        rows.append({
            "param": path.removeprefix("wash_trading."), "value": value,
            "is_default": value == _get(config, path),
            "flagged_days": len(fl), "verifiable_days": int(fl["verifiable"].sum()),
            "event_days": len(e), "event_pools": e["pool_address"].nunique() if len(e) else 0,
            "zero_risk_days": int(ev["is_zero_risk"].sum()) if len(ev) else 0,
            "circular_days": int(ev["is_circular"].sum()) if len(ev) else 0,
            "coordinated_days": int(ev["is_coordinated"].sum()) if len(ev) else 0,
            "event_makers": mk[["pool_address", "maker"]].drop_duplicates().shape[0],
        })
    return pd.DataFrame(rows)


def _get(cfg: dict, path: str) -> Any:
    node = cfg
    for k in path.split("."):
        node = node[k]
    return node
