"""Sinh hồ sơ bằng chứng cho từng ca của mẫu kiểm tra thủ công: validation/dossiers/<sample_id>.md.

Chỉ đọc dữ liệu ĐÃ THU trong data/interim (không gọi API, không đọc .env). Mỗi hồ sơ gom sẵn các số liệu người gán
cần để mở explorer đúng chỗ: nến ngày/giờ quanh sự kiện, tóm tắt ví giao dịch (swap), thanh khoản, holder, creator,
link explorer. Nội dung TRUNG LẬP: không ghi tầng, kết luận của rule hay điểm model, không suy đoán ai đứng sau ví,
không gắn ví với danh tính. Dữ liệu thiếu thì ghi rõ "không có" kèm lý do, không bịa.

Cách chạy:  .venv/bin/python scripts/make_dossiers.py [--sample validation/sample.csv] [--out validation/dossiers]
Chạy lại an toàn (ghi đè hồ sơ, không chạm file nhãn). Cần chạy lại sau khi make_validation_sample.py sinh lại mẫu
hoặc khi dữ liệu holder/swap đổi.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
SCREEN = INTERIM / "task2" / "screening"
HOURLY_DAILY = INTERIM / "ohlcv_sample" / "merged" / "ohlcv.csv"
EXPLORER = {"ethereum": "https://etherscan.io", "base": "https://basescan.org", "solana": "https://solscan.io"}
QUOTE_NAMES = {
    "0x4200000000000000000000000000000000000006": "WETH", "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": "WETH",
    "0x0000000000000000000000000000000000000000": "ETH (native)",
    "So11111111111111111111111111111111111111112": "SOL",
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "USDC", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": "USDC",
    "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": "USDC", "0xdac17f958d2ee523a2206206994597c13d831ec7": "USDT",
}
QUOTE_DECIMALS = {"WETH": 18, "USDC": 6, "USDT": 6}
TOP_WALLETS = 10
MAX_TX_LINKS = 5

QUESTIONS = {
    "wash_trading": ("Trong ngày của ca, vài ví có mua và bán lượng gần bằng nhau (mục \"Top ví theo volume\", cột cân bằng mua/bán) không? "
                     "Các ví đó lặp lại ở nhiều ngày, hay là ví lâu đời giao dịch nhiều token (market maker/bot)? "
                     "Có cùng nguồn cấp vốn không (explorer, trang ví)? Loại trừ giải thích hợp lệ ở codebook Mục 4."),
    "lpi": ("Giá nhảy là do vài lệnh mua lớn trong pool rất mỏng (ít ví, mua gần hết volume), hay do nhiều ví độc lập? "
            "Thanh khoản vừa được thêm hoặc rút quanh ngày này không? Có tin tức/niêm yết?"),
    "rug_pull": ("Creator hoặc ví gắn với creator có rút thanh khoản (Burn/remove liquidity) hoặc bán gần hết token ngay trước/trong "
                 "ngày sập không? Token cùng chuỗi cùng thời điểm có sập tương tự không (thị trường chung)?"),
    "pump_dump": ("Ai mua ở đáy pha tăng và ai bán ở đỉnh? Có ví tích luỹ trước rồi bán trong pha giảm (cùng cụm cấp vốn)? "
                  "Có tin tức/lan truyền thật, hay holder độc lập nhiều?"),
    "general_review": ("Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, "
                       "holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, "
                       "thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính."),
    "silent_after_cutoff": ("Sau ngày cutoff giao dịch/nến có ngừng đột ngột hoặc có nến bất thường (giá nhảy phi lý, có thể là nến lỗi "
                            "của nguồn dữ liệu) không? Nếu ngừng: do ví nào rút thanh khoản/bán lớn, hay token chết tự nhiên? "
                            "Kiểm tra trên explorer rồi gán nhãn; không suy từ điểm hay kết quả của công cụ."),
}


# ---------------------------------------------------------------- tiện ích liên kết
def short(addr: str) -> str:
    """Rút gọn địa chỉ để đọc, giữ nguyên hoa/thường (Solana phân biệt hoa thường)."""
    return addr if len(addr) <= 12 else f"{addr[:6]}…{addr[-4:]}"


def addr_url(chain: str, addr: str) -> str:
    return f"{EXPLORER[chain]}/account/{addr}" if chain == "solana" else f"{EXPLORER[chain]}/address/{addr}"


def tx_url(chain: str, tx: str) -> str:
    return f"{EXPLORER[chain]}/tx/{tx}"


def addr_md(chain: str, addr: str) -> str:
    return f"[`{short(addr)}`]({addr_url(chain, addr)})"


def num(x: float) -> str:
    """Số có 4 chữ số có nghĩa, không dùng ký hiệu khoa học cho giá trị thường gặp."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n/a"
    if x == 0:
        return "0"
    return f"{x:.4g}" if abs(x) < 1e6 else f"{x:,.0f}"


def pct(x: float) -> str:
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:+.1f}%"


def table(rows: list[list], header: list[str]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


# ---------------------------------------------------------------- swap: tóm tắt ví (hàm thuần, có test)
def wallet_summary(swaps: pd.DataFrame, start: pd.Timestamp, end_excl: pd.Timestamp) -> dict:
    """Tóm tắt giao dịch trong [start, end_excl) từ bảng swap (cột tx_hash, block_time UTC, trader, side, amount_quote).

    Trả về dict: n_swaps (số log swap), n_tx (số giao dịch duy nhất), n_wallets, n_buy, n_sell, buy_ratio_count (tỷ lệ số lệnh mua), buy_quote, sell_quote,
    buy_ratio_volume (tỷ lệ volume mua), top3_share (phần volume của 3 ví lớn nhất), wallets (bảng theo ví, giảm dần theo
    volume: n_buy, n_sell, buy_quote, sell_quote, net_quote = mua - bán, total_quote, share, balance = min/max của
    mua và bán, 0 khi chỉ một chiều) và daily (bảng theo ngày UTC). Volume tính theo đơn vị quote (WETH/SOL/...), không phải USD."""
    w = swaps[(swaps["block_time"] >= start) & (swaps["block_time"] < end_excl)]  # từng log Swap, KHÔNG gộp trùng tx_hash
    empty = {"n_swaps": 0, "n_tx": 0, "n_wallets": 0, "n_buy": 0, "n_sell": 0, "buy_ratio_count": float("nan"), "buy_quote": 0.0,
             "sell_quote": 0.0, "buy_ratio_volume": float("nan"), "top3_share": float("nan"),
             "wallets": pd.DataFrame(), "daily": pd.DataFrame()}
    if w.empty:
        return empty
    w = w.assign(buy=(w["side"] == "buy"), q=w["amount_quote"].astype(float))
    w = w.assign(bq=np.where(w["buy"], w["q"], 0.0), sq=np.where(~w["buy"], w["q"], 0.0))
    g = w.groupby("trader").agg(n_buy=("buy", "sum"), n_sell=("buy", lambda s: int((~s).sum())), buy_quote=("bq", "sum"),
                                sell_quote=("sq", "sum")).reset_index()
    g["n_buy"] = g["n_buy"].astype(int)
    g["total_quote"] = g["buy_quote"] + g["sell_quote"]
    g["net_quote"] = g["buy_quote"] - g["sell_quote"]
    tot = float(g["total_quote"].sum())
    g["share"] = g["total_quote"] / tot if tot > 0 else np.nan
    hi = g[["buy_quote", "sell_quote"]].max(axis=1)
    lo = g[["buy_quote", "sell_quote"]].min(axis=1)
    g["balance"] = np.where(hi > 0, lo / hi.where(hi > 0, 1), 0.0)
    g = g.sort_values(["total_quote", "trader"], ascending=[False, True]).reset_index(drop=True)
    d = w.assign(day=w["block_time"].dt.strftime("%Y-%m-%d")).groupby("day").agg(
        n_swaps=("tx_hash", "count"), n_tx=("tx_hash", "nunique"), n_wallets=("trader", "nunique"), n_buy=("buy", "sum"), volume_quote=("q", "sum"),
        buy_quote=("bq", "sum")).reset_index()
    d["buy_ratio_count"] = d["n_buy"] / d["n_swaps"]
    d["buy_ratio_volume"] = np.where(d["volume_quote"] > 0, d["buy_quote"] / d["volume_quote"].where(d["volume_quote"] > 0, 1), np.nan)
    return {"n_swaps": int(len(w)), "n_tx": int(w["tx_hash"].nunique()), "n_wallets": int(g["trader"].nunique()), "n_buy": int(w["buy"].sum()),
            "n_sell": int((~w["buy"]).sum()), "buy_ratio_count": float(w["buy"].mean()), "buy_quote": float(w["bq"].sum()),
            "sell_quote": float(w["sq"].sum()),
            "buy_ratio_volume": float(w["bq"].sum() / w["q"].sum()) if w["q"].sum() > 0 else float("nan"),
            "top3_share": float(g["total_quote"].head(3).sum() / tot) if tot > 0 else float("nan"),
            "wallets": g, "daily": d}


# ---------------------------------------------------------------- tải dữ liệu đã thu
_CACHE: dict = {}
PINNED: dict[str, dict] = {}  # file đầu vào đã đọc: số byte, sha256 (ghi vào dossiers_meta.json)


def pin(path: Path) -> None:
    """Ghi sha256 của file đầu vào (một lần mỗi file). File không tồn tại thì bỏ qua."""
    import hashlib
    path = Path(path)
    key = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
    if key in PINNED or not path.exists():
        return
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    PINNED[key] = {"bytes": path.stat().st_size, "sha256": h.hexdigest()}


def cached(key, fn):
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


def load_swaps(chain: str, pool: str, group_c: bool) -> pd.DataFrame | None:
    """Swap đã thu của pool (đủ cột để tóm tắt), thêm cột `quote_name`. Không có file thì None."""
    def _go():
        if chain == "solana":
            f = INTERIM / ("solana_swaps_c" if group_c else "solana_swaps") / f"{pool}.csv"
        else:
            f = INTERIM / ("evm_swaps_c" if group_c else "evm_swaps") / chain / "pools" / f"{pool}.csv"
        if not f.exists():
            return None
        pin(f)
        d = pd.read_csv(f, usecols=lambda c: c in {"tx_hash", "block_time", "trader", "side", "amount_quote", "amount_token",
                                                  "quote_token", "quote_mint", "dex", "swaps_partial", "trader_method",
                                                  "trader_status"})
        d["block_time"] = (pd.to_datetime(d["block_time"], unit="s", utc=True) if chain == "solana"
                           else pd.to_datetime(d["block_time"], utc=True, format="mixed"))
        q = d["quote_mint"] if "quote_mint" in d else d.get("quote_token", pd.Series("", index=d.index))
        d["quote_name"] = q.map(lambda x: QUOTE_NAMES.get(x, QUOTE_NAMES.get(str(x).lower(), short(str(x)) if isinstance(x, str) else "quote")))
        return d  # giữ từng log Swap (một giao dịch có thể có nhiều log của cùng pool)
    return cached(("swaps", chain, pool, group_c), _go)


def load_dex(chain: str, pool: str) -> str:
    """DEX/phiên bản của pool từ file chọn mẫu (selected.csv của chuỗi hoặc selected_c.csv của nhóm C)."""
    def _go():
        out = {}
        for f in (SCREEN / chain / "selected.csv", SCREEN / "group_c" / "selected_c.csv"):
            if f.exists():
                pin(f)
                d = pd.read_csv(f, usecols=lambda c: c in {"chain", "pool_address", "dex", "version"})
                if "chain" in d:
                    d = d[d["chain"] == chain]
                for r in d.itertuples():
                    v = getattr(r, "version", None)
                    out[r.pool_address] = f"{r.dex}" + (f" ({v})" if isinstance(v, str) and v else "")
        return out
    return cached(("dex", chain), _go).get(pool, "không rõ")


def load_candles(chain: str, pool: str, group_c: bool) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(nến ngày, nến giờ) của pool: nến ngày gộp bản sàng lọc và bản sau cutoff, bỏ trùng theo ts."""
    def _go():
        parts = []
        f = SCREEN / ("group_c" if group_c else chain) / "ohlcv_day.csv"
        if f.exists():
            pin(f)
            parts.append(pd.read_csv(f, usecols=["pool_address", "ts", "timeframe", "open", "high", "low", "close", "volume_usd"]))
        pin(HOURLY_DAILY)
        m = pd.read_csv(HOURLY_DAILY, usecols=["pool_address", "ts", "timeframe", "open", "high", "low", "close", "volume_usd"])
        parts.append(m)
        allc = pd.concat(parts, ignore_index=True)
        allc = allc[allc["pool_address"] == pool].drop_duplicates(["timeframe", "ts"])
        allc["ts"] = pd.to_datetime(allc["ts"], utc=True)
        allc = allc.sort_values("ts")
        return allc[allc["timeframe"] == "day"].reset_index(drop=True), allc[allc["timeframe"] == "hour"].reset_index(drop=True)
    return cached(("candles", pool), _go)


def read_filtered(path: Path, col: str, value: str) -> pd.DataFrame:
    """Đọc CSV và giữ dòng có cột `col` == value (file lớn như holder_snapshots chỉ đọc một lần rồi cache)."""
    pin(path)
    d = cached(("csv", str(path)), lambda: pd.read_csv(path, dtype=str, keep_default_na=False) if path.exists() else None)
    return pd.DataFrame() if d is None else d[d[col] == value]


# ---------------------------------------------------------------- các mục của hồ sơ
def window_for(row: pd.Series) -> tuple[pd.Timestamp, pd.Timestamp]:
    return (pd.Timestamp(row["win_start"], tz="UTC"), pd.Timestamp(row["win_end"], tz="UTC"))


def section_candles(row: pd.Series, missing: list[str]) -> str:
    chain, pool, group_c = row["chain"], row["pool_address"], row["group"] == "C"
    day, hour = load_candles(chain, pool, group_c)
    w0, w1 = window_for(row)
    cutoff = pd.Timestamp(row["cutoff"], tz="UTC")
    if row["question"] == "silent_after_cutoff":
        lo, hi = cutoff - pd.Timedelta(days=6), cutoff + pd.Timedelta(days=31)
    elif row["question"] == "general_review":
        lo, hi = cutoff - pd.Timedelta(days=9), cutoff + pd.Timedelta(days=1)  # tới hết ngày cutoff (nguyên tắc 7 của codebook)
    else:
        lo, hi = w0 - pd.Timedelta(days=4), w1 + pd.Timedelta(days=3)
    out = ["## Nến ngày quanh sự kiện", ""]
    if day.empty:
        missing.append("nến ngày của pool (không tìm thấy trong ohlcv_day.csv / merged)")
        return "\n".join(out + ["Dữ liệu không có: không tìm thấy nến ngày của pool này.", ""])
    full = day.assign(ret=day["close"].pct_change(), vch=day["volume_usd"].pct_change())
    d = full[(full["ts"] >= lo) & (full["ts"] < hi)]
    if d.empty:
        missing.append("nến ngày trong khoảng cần xem")
        return "\n".join(out + [f"Dữ liệu không có: pool không có nến ngày trong {lo:%Y-%m-%d} .. {hi:%Y-%m-%d}.", ""])
    rows = []
    for r in d.itertuples():
        mark = []
        if r.ts == cutoff:
            mark.append("cutoff")
        if w0 <= r.ts < w1 and row["question"] not in ("general_review", "silent_after_cutoff"):
            mark.append("cửa sổ ca")
        rows.append([f"{r.ts:%Y-%m-%d}", num(r.open), num(r.high), num(r.low), num(r.close), pct(r.ret), f"{r.volume_usd:,.0f}",
                     pct(r.vch), ", ".join(mark)])
    out += [table(rows, ["ngày (UTC)", "mở", "cao", "thấp", "đóng", "Δ đóng", "volume USD", "Δ volume", "ghi chú"]), "",
            "Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; "
            "Δ tính so với nến liền trước có mặt trong dữ liệu.", ""]
    if row["question"] == "pump_dump":
        h = hour[(hour["ts"] >= w0) & (hour["ts"] < w1)]
        if h.empty:
            missing.append("nến giờ trong cửa sổ pump & dump")
            out += ["Nến giờ: dữ liệu không có trong cửa sổ này.", ""]
        else:
            h = h.assign(ret=h["close"].pct_change())
            if len(h) > 96:  # lấy 96 nến quanh đỉnh giá đóng cửa của cửa sổ, nói rõ phần bị cắt
                k = int(np.argmax(h["close"].to_numpy()))
                lo_i = max(0, min(k - 48, len(h) - 96))
                note = f" (hiển thị 96/{len(h)} nến quanh đỉnh giá đóng cửa của cửa sổ: từ {h['ts'].iat[lo_i]:%m-%d %H:%M} đến {h['ts'].iat[lo_i + 95]:%m-%d %H:%M})"
                h = h.iloc[lo_i: lo_i + 96]
            else:
                note = ""
            hr = [[f"{r.ts:%m-%d %H:%M}", num(r.close), pct(r.ret), f"{r.volume_usd:,.0f}"] for r in h.itertuples()]
            out += [f"### Nến giờ trong cửa sổ{note}", "", table(hr, ["giờ UTC", "đóng", "Δ đóng", "volume USD"]), ""]
    return "\n".join(out)


def section_wallets(row: pd.Series, missing: list[str]) -> tuple[str, list[str], list[str]]:
    """Mục ví giao dịch. Trả (markdown, top địa chỉ ví để lấy link, tx lớn nhất trong cửa sổ)."""
    chain, pool, group_c = row["chain"], row["pool_address"], row["group"] == "C"
    w0, w1 = window_for(row)
    out = ["## Ví giao dịch trong cửa sổ của ca", ""]
    sw = load_swaps(chain, pool, group_c)
    if sw is None:
        missing.append("swap (không có file swap đã thu cho pool này)")
        return "\n".join(out + ["Dữ liệu không có: chưa thu swap cho pool này.", ""]), [], []
    cov0, cov1 = sw["block_time"].min(), sw["block_time"].max()
    partial = "swaps_partial" in sw and sw["swaps_partial"].astype(str).str.lower().eq("true").any()
    out.append(f"Cửa sổ: {w0:%Y-%m-%d} đến hết {(w1 - pd.Timedelta(days=1)):%Y-%m-%d} (UTC). Swap đã thu của pool phủ "
               f"{cov0:%Y-%m-%d %H:%M} .. {cov1:%Y-%m-%d %H:%M} UTC ({len(sw):,} swap" + (", **thu chưa đủ: swaps_partial**" if partial else "") + ").")
    s = wallet_summary(sw, w0, w1)
    unit = sw["quote_name"].mode().iat[0] if len(sw) else "quote"
    if s["n_swaps"] == 0:
        missing.append("swap trong cửa sổ của ca (dữ liệu swap không phủ cửa sổ)")
        return "\n".join(out + ["", "Dữ liệu không có: không có swap đã thu nào trong cửa sổ này (swap đã thu nằm ngoài khoảng đó). "
                                "Chỉ có thể xem trang token/pool trên explorer.", ""]), [], []
    if w0 < cov0.floor("D") or w1 > cov1.floor("D") + pd.Timedelta(days=1):
        out.append("**Lưu ý:** cửa sổ của ca chỉ được phủ một phần bởi swap đã thu; số liệu dưới đây là của phần có dữ liệu.")
        missing.append("swap chỉ phủ một phần cửa sổ")
    if row["question"] == "silent_after_cutoff":
        out += ["", "Swap đã thu chỉ phủ tới cutoff: hành vi SAU cutoff (rút thanh khoản, bán lớn) không có trong các bảng dưới; xem explorer."]
        missing.append("swap sau cutoff (chỉ thu 7 ngày tới cutoff)")
    out += ["", f"- Số log swap: {s['n_swaps']} ({s['n_tx']} giao dịch duy nhất; mua {s['n_buy']}, bán {s['n_sell']}; tỷ lệ log mua {s['buy_ratio_count']:.2f}); "
                f"số ví duy nhất: {s['n_wallets']}. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).",
            f"- Volume mua {num(s['buy_quote'])} / bán {num(s['sell_quote'])} {unit} (tỷ lệ volume mua {s['buy_ratio_volume']:.2f}); "
            f"3 ví lớn nhất chiếm {s['top3_share'] * 100:.0f}% volume", ""]
    d = s["daily"]
    if len(d) > 1:
        out += [table([[r.day, int(r.n_swaps), int(r.n_tx), int(r.n_wallets), f"{r.buy_ratio_count:.2f}", num(r.volume_quote)] for r in d.itertuples()],
                      ["ngày", "log swap", "giao dịch duy nhất", "ví duy nhất", "tỷ lệ log mua", f"volume ({unit})"]), ""]
    g = s["wallets"].head(TOP_WALLETS)
    rows = [[addr_md(chain, r.trader), int(r.n_buy), int(r.n_sell), num(r.buy_quote), num(r.sell_quote), num(r.net_quote),
             f"{r.balance:.2f}", f"{r.share * 100:.1f}%"] for r in g.itertuples()]
    out += [f"### Top {len(g)} ví theo volume (đơn vị {unit})", "",
            table(rows, ["ví", "log mua", "log bán", f"mua ({unit})", f"bán ({unit})", "mua − bán", "cân bằng mua/bán", "% volume"]), "",
            "`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. "
            "Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).", ""]
    method = ""
    if "trader_method" in sw and sw["trader_method"].notna().any():
        method = f"EVM: ví ở đây là `{sw['trader_method'].mode().iat[0]}` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer)."
    elif "trader_status" in sw and sw["trader_status"].notna().any():
        method = (f"Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `{sw['trader_status'].mode().iat[0]}`); "
                  "ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.")
    if method:
        out += [method, ""]
    w = sw[(sw["block_time"] >= w0) & (sw["block_time"] < w1)].sort_values(["amount_quote", "tx_hash"], ascending=[False, True])
    return "\n".join(out), list(g["trader"].head(5)), list(w["tx_hash"].head(MAX_TX_LINKS))


def pf(x: str | None) -> str:
    """Chuỗi tỷ lệ (0..1) -> phần trăm dễ đọc; rỗng -> n/a; số cực nhỏ -> 0%."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "n/a"
    return "0%" if abs(v) < 1e-6 else f"{v * 100:.2f}%"


def section_liquidity(row: pd.Series, missing: list[str]) -> str:
    chain, token, pool = row["chain"], row["token_address"], row["pool_address"]
    cutoff = pd.Timestamp(row["cutoff"], tz="UTC")
    w0, w1 = window_for(row)
    after = w1 > cutoff + pd.Timedelta(days=1) or row["question"] == "silent_after_cutoff"
    if after:
        missing.append("không có sự kiện thanh khoản sau cutoff trong dữ liệu đã thu")
    out = ["## Thanh khoản", "",
           f"**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff ({row['cutoff']}, snapshot_time = cutoff)**; không có sự kiện thanh khoản "
           "sau cutoff." + (" Cửa sổ của ca nằm (một phần) sau cutoff nên bảng dưới KHÔNG cho biết có rút thanh khoản trong cửa sổ hay không: "
                            "xem lịch sử pool trên explorer." if after else ""), ""]
    if chain == "solana":
        missing.append("lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)")
        return "\n".join(out + ["Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.", ""])
    base = INTERIM / "evm_onchain" / chain
    lp = read_filtered(base / "lp_summary.csv", "token_address", token)
    lp = lp[lp["pool_address"] == pool] if len(lp) else lp
    if len(lp):
        r = lp.iloc[0]
        if r["lp_status"] in ("unsupported", ""):
            out.append(f"Trạng thái LP đã thu: không hỗ trợ ({r.get('reason') or r.get('sanity_status')}). Pool V3/V4 quản lý thanh khoản bằng "
                       "NFT/sổ cái singleton nên không có token LP để tra.")
        else:
            out.append(f"Token LP (tính đến cutoff): trạng thái `{r['lp_status']}`; số lần mint LP {r['n_lp_mints']}, burn {r['n_lp_burns']}; "
                       f"LP đã burn / đã mint = {pf(r['lp_burned_over_minted'])}; phần LP của creator {pf(r['creator_share'])}, "
                       f"của địa chỉ burn {pf(r['burn_share'])}, của factory {pf(r.get('factory_share'))}.")
    else:
        missing.append("tóm tắt LP (lp_summary)")
        out.append("Tóm tắt LP: dữ liệu không có cho token/pool này.")
    ev_path = base / "tokens" / token / "liquidity_events.csv"
    if not ev_path.exists():
        missing.append("sự kiện Mint/Burn/Sync của pool")
        return "\n".join(out + ["", "Sự kiện Mint/Burn/Sync: dữ liệu không có (pool V3/V4 hoặc chưa thu).", ""])
    pin(ev_path)
    ev = pd.read_csv(ev_path, dtype=str, keep_default_na=False)
    ev = ev[ev["pool_address"] == pool]
    mb = ev[ev["type"].isin(["mint", "burn"])].assign(_t=lambda d: d["block_ts"].astype(float)).sort_values("_t")
    if mb.empty:
        out += ["", "Không có sự kiện Mint/Burn đã thu cho pool này (có thể ngoài khoảng thu)."]
        return "\n".join(out + [""])
    n_mint, n_burn = int((mb["type"] == "mint").sum()), int((mb["type"] == "burn").sum())
    cover = f"{mb['block_time'].iat[0][:16].replace('T', ' ')} .. {mb['block_time'].iat[-1][:16].replace('T', ' ')} UTC"
    mid = w0.timestamp()
    near = mb.assign(_d=(mb["_t"] - mid).abs()).sort_values(["_d", "_t"]).head(14).sort_values("_t")
    rows = []
    for r in near.itertuples():
        rows.append([r.block_time[:16].replace("T", " "), r.type, addr_md(chain, r.actor) if r.actor else "n/a",
                     r.amount0_raw or "n/a", r.amount1_raw or "n/a", f"[tx]({tx_url(chain, r.tx_hash)})"])
    cut = f"hiển thị {len(near)}/{len(mb)} sự kiện gần ngày bắt đầu cửa sổ của ca nhất" if len(mb) > 14 else f"hiển thị đủ {len(mb)} sự kiện"
    out += ["", f"Sự kiện Mint/Burn đã thu: tổng {len(mb)} (mint {n_mint}, burn {n_burn}); khoảng phủ {cover}; {cut}. "
            "Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện "
            "(có thể là router/position manager).", "",
            table(rows, ["giờ UTC", "loại", "actor", "amount0 (raw)", "amount1 (raw)", "tx"]), ""]
    return "\n".join(out)


def section_holders(row: pd.Series, missing: list[str]) -> str:
    chain, token = row["chain"], row["token_address"]
    out = ["## Holder tại cutoff", ""]
    path = INTERIM / ("solana_holders" if chain == "solana" else f"evm_onchain/{chain}") / "holder_snapshots.csv"
    h = read_filtered(path, "token_address", token)
    if h.empty:
        missing.append("holder snapshot (chưa dựng cho token này)")
        return "\n".join(out + ["Dữ liệu không có: chưa dựng holder snapshot cho token này.", ""])
    q = h["quality"].iat[0]
    if q not in ("exact", "approx"):
        missing.append(f"holder snapshot không dùng được ({h['fail_reason'].iat[0]})")
        return "\n".join(out + [f"Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`{q}`, lý do: {h['fail_reason'].iat[0] or 'n/a'}). "
                                "Xem tab Holders của token trên explorer.", ""])
    h = h.assign(bal=h["balance_raw"].astype(float)).sort_values("bal", ascending=False)
    tot = float(h["bal"].sum())
    flags = lambda r: ",".join(n for n, c in (("pool", "is_pool"), ("burn", "is_burn"), ("creator", "is_creator"),  # noqa: E731
                                              ("contract", "is_contract")) if str(r.get(c, "")).lower() == "true")
    real = h[(h["is_pool"].str.lower() != "true") & (h["is_burn"].str.lower() != "true")]
    out.append(f"Snapshot tại {h['snapshot_time'].iat[0][:10]} (chất lượng dựng: `{q}`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; "
               f"{len(h)} ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm {real['bal'].head(10).sum() / tot * 100:.1f}% "
               f"tổng số dư đã dựng; top-1 {real['bal'].head(1).sum() / tot * 100:.1f}% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; "
               "có thể lệch nhẹ so với định nghĩa trong feature của đồ án).")
    rows = [[addr_md(chain, r["address"]), f"{r['bal'] / tot * 100:.2f}%", flags(r) or "-"] for _, r in h.head(8).iterrows()]
    out += ["", table(rows, ["ví", "% tổng số dư", "nhãn dựng tự động"]), ""]
    return "\n".join(out)


def section_creator(row: pd.Series, missing: list[str]) -> str:
    chain, token = row["chain"], row["token_address"]
    out = ["## Creator", ""]
    if chain == "solana":
        c = read_filtered(INTERIM / "solana_creator" / "creators.csv", "token_address", token)
        if c.empty or c["status"].iat[0] != "ok":
            missing.append("creator Solana")
            return "\n".join(out + ["Dữ liệu không có: chưa xác định creator của token này.", ""])
        r = c.iloc[0]
        return "\n".join(out + [f"- Creator (ví ký giao dịch tạo mint): {addr_md(chain, r['creator'])}; thời điểm tạo {r['create_time'][:16].replace('T', ' ')} UTC; "
                                f"số người ký {r['n_signers']}; tạo qua pump.fun: {r['is_pump_create']}",
                                f"- Giao dịch tạo: [tx]({tx_url(chain, r['create_signature'])})", ""])
    c = read_filtered(INTERIM / "evm_onchain" / chain / "creator_history.csv", "token_address", token)
    if c.empty:
        missing.append("creator EVM")
        return "\n".join(out + ["Dữ liệu không có: chưa thu creator của token này.", ""])
    r = c.iloc[0]
    allc = cached(("csv", str(INTERIM / "evm_onchain" / chain / "creator_history.csv")), lambda: None)
    same = allc[(allc["creator"] == r["creator"])] if allc is not None else pd.DataFrame()
    lines = [f"- Creator: {addr_md(chain, r['creator'])}; deploy lúc {r['deployed_at'][:16].replace('T', ' ')} UTC; giao dịch tạo "
             f"[tx]({tx_url(chain, r['creation_tx'])})" + (f"; factory {addr_md(chain, r['factory'])}" if r["factory"] else ""),
             f"- Số token của creator này trong dữ liệu đã thu của đồ án: {len(same)} (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)"]
    return "\n".join(out + lines + [""])


def section_links(row: pd.Series, wallets: list[str], txs: list[str]) -> str:
    chain, token, pool = row["chain"], row["token_address"], row["pool_address"]
    tok = f"{EXPLORER[chain]}/token/{token}"
    out = ["## Link explorer", "", f"- Token: {tok}"]
    out.append(f"- Pool: {addr_url(chain, pool)}" if (chain == "solana" or len(pool) == 42) else
               f"- Pool Uniswap V4 (không có trang địa chỉ), pool id: `{pool}` — xem qua token và giao dịch")
    out += [f"- Ví lớn nhất #{i}: {addr_url(chain, w)}" for i, w in enumerate(wallets, 1)]
    given = [p.split("=", 1)[1].rstrip("/").rsplit("/", 1)[-1] for p in str(row.get("links", "")).split(" ; ") if p.startswith("tx")]
    seen = []
    for t in given + txs:
        if t not in seen:
            seen.append(t)
    out += [f"- Giao dịch minh hoạ #{i}: {tx_url(chain, t)}" for i, t in enumerate(seen[:MAX_TX_LINKS], 1)]
    if not seen:
        out.append("- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.")
    return "\n".join(out + [""])


def dossier(row: pd.Series) -> tuple[str, list[str]]:
    """Hồ sơ markdown của một ca và danh sách mục dữ liệu thiếu. Không dùng stratum/evidence/tool_note/model_*."""
    missing: list[str] = []
    chain, pool = row["chain"], row["pool_address"]
    q = QUESTIONS[row["question"]]
    wallets_md, top_w, top_tx = section_wallets(row, missing)
    if any(m.startswith(("swap (", "swap trong cửa sổ")) for m in missing):  # như nhau cho mọi tầng/câu hỏi
        q += ("\n\n**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. "
              "Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.")
    head = [f"# Hồ sơ {row['sample_id']}", "",
            "> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook "
            "(`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.", "",
            "## Thông tin chung", "",
            f"- Chuỗi: {chain}; DEX: {load_dex(chain, pool)}",
            f"- Token: `{row['token_address']}`", f"- Pool: `{pool}`",
            f"- Cutoff của token: {row['cutoff']} (hết ngày UTC); ngày/khung cần xem: {row['event_day']} "
            f"(cửa sổ {row['win_start']} .. trước {row['win_end']})",
            f"- Dữ kiện ban đầu: {row['facts']}", "", "## Câu hỏi cần trả lời", "", q, ""]
    body = [section_candles(row, missing), wallets_md, section_liquidity(row, missing), section_holders(row, missing),
            section_creator(row, missing), section_links(row, top_w, top_tx)]
    tail = ["## Dữ liệu không có / hạn chế", ""]
    tail += [f"- {m}" for m in missing] if missing else ["- (không có mục nào thiếu)"]
    tail += ["", "Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. "
             "Ghi vào `note` ngắn gọn mục đã xem và thấy gì.", ""]
    return "\n".join(head + body + tail), missing


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", default=str(ROOT / "validation" / "sample.csv"))
    ap.add_argument("--out", default=str(ROOT / "validation" / "dossiers"))
    ap.add_argument("--force", action="store_true",
                    help="cho phép ghi đè hồ sơ đã có. KHÔNG dùng sau khi người đầu tiên bắt đầu gán nhãn (điểm đóng băng)")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists() and any(out.glob("*.md")) and not a.force:
        raise SystemExit(f"{out} đã có hồ sơ. Sau khi người đầu tiên bắt đầu gán nhãn thì KHÔNG sinh lại (hai người sẽ xem bằng chứng "
                         "khác nhau). Chỉ dùng --force trước khi gán, hoặc --out thư mục khác.")
    df = pd.read_csv(a.sample, dtype=str, keep_default_na=False)
    pin(Path(a.sample))
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for _, r in df.iterrows():
        text, missing = dossier(r)
        (out / f"{r['sample_id']}.md").write_text(text)
        rows.append((r["sample_id"], missing))
    import json
    from datetime import datetime, timezone
    (out.parent / "dossiers_meta.json").write_text(json.dumps(
        {"created_at": datetime.now(timezone.utc).isoformat(), "sample": a.sample, "n_dossiers": len(rows),
         "input_files": PINNED}, indent=2, ensure_ascii=False))
    keep = {f"{i}.md" for i, _ in rows}
    for old in out.glob("*.md"):  # hồ sơ của ca không còn trong mẫu (sinh lại mẫu với --force)
        if old.name not in keep:
            old.unlink()
    thin = [(i, m) for i, m in rows if m]
    print(f"Đã ghi {len(rows)} hồ sơ vào {out}; {len(thin)} hồ sơ có mục thiếu dữ liệu; sha256 {len(PINNED)} file đầu vào ở dossiers_meta.json.")
    from collections import Counter
    cnt = Counter(x.split(" (")[0] for _, m in thin for x in m)
    for k, v in cnt.most_common():
        print(f"  {v:3d}  {k}")


if __name__ == "__main__":
    main()
