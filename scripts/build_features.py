"""Dựng bảng feature (docs/FEATURES.md): 1 dòng mỗi token, chỉ dùng dữ liệu <= cutoff của token đó.

Năm nhóm: volume–price (mọi token), trading graph (A + B có swap đủ cửa sổ), holder concentration (EVM có
snapshot `exact`/`approx`), pool liquidity (pool V2 EVM), creator (EVM). Feature thiếu để trống (NaN).

Mặc định chỉ train + validation; script từ chối tập test (test chỉ chạy một lần ở bước model).
Chạy:   .venv/bin/python scripts/build_features.py
Đầu ra: data/processed/features/features.csv, run.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now  # noqa: E402
from memecoin.features.creator import (creator_deploy_features, creator_features, creator_swap_features,  # noqa: E402
                                       solana_creator_features)
from memecoin.features.fresh_wallet import first_receipts, fresh_wallet_features  # noqa: E402
from memecoin.features.holder import USABLE_QUALITY, holder_features, holder_growth  # noqa: E402
from memecoin.collect.raw_store import read_raw  # noqa: E402
from memecoin.collect.evm_swaps import dropped_log_share, usable_for_analysis  # noqa: E402
from memecoin.features.liquidity import liquidity_features, quote_usd_price  # noqa: E402
from memecoin.features.reserves import (concentrated_quote_reserve, concentrated_spot_price, decode_swap_state,  # noqa: E402
                                        find_log, find_transaction, quote_is_token1, v2_quote_reserves, vault_balance,
                                        virtual_quote_from_tx)
from memecoin.features.trading_graph import trading_graph_features  # noqa: E402
from memecoin.features.volume_price import volume_price_features  # noqa: E402
from memecoin.indicators import wash_trading as wt  # noqa: E402

INTERIM = ROOT / "data/interim"
SCREEN = INTERIM / "task2/screening"
OUT = ROOT / "data/processed/features"
CHAINS = ("ethereum", "base", "solana")
EVM = ("ethereum", "base")
ALLOWED = ("train", "validation")
KEYS = ["chain", "token_address", "pool_address", "split", "group", "cutoff"]
INPUTS: dict[str, dict[str, Any]] = {}  # file đầu vào đã đọc: số byte, sha256
HOLDER_SOURCE: dict[str, str] = {}  # token → nguồn holder snapshot (evm_logs / helius / solanatracker)
ST_HOLDER_GLOB = "solana_holders_st_2026-12-*"  # đầu ra collect_solana_holders.py --provider solanatracker (07–09/12)


def pinned(path: Path, **kwargs: Any) -> pd.DataFrame:
    """Đọc CSV từ một ảnh chụp byte duy nhất và ghi dấu vân tay vào INPUTS."""
    import io

    raw = path.read_bytes()
    INPUTS[str(path.relative_to(ROOT))] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    return pd.read_csv(io.BytesIO(raw), **kwargs)


def load_tokens(splits: list[str]) -> pd.DataFrame:
    """Token A/B (kèm `first_close` của ngày giao dịch đầy đủ đầu tiên) và nhóm C."""
    frames = []
    for chain in CHAINS:
        df = pinned(SCREEN / chain / "selected.csv", dtype=str)
        df = df[df["selected_group"].isin(["A", "B"])]
        frames.append(df[["chain", "pool_address", "token_address", "split", "cutoff", "selected_group", "first_close", "version"]])
    c = pinned(SCREEN / "group_c/selected_c.csv", dtype=str)
    c = c[c["selected_group"] == "C"].assign(first_close=None, version=None)
    frames.append(c[["chain", "pool_address", "token_address", "split", "cutoff", "selected_group", "first_close", "version"]])
    out = pd.concat(frames, ignore_index=True).rename(columns={"selected_group": "group"})
    out = out[out["split"].isin(splits)].reset_index(drop=True)
    out["cutoff"] = pd.to_datetime(out["cutoff"], utc=True)
    return out


def load_candles() -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Nến ngày (file sàng lọc) và nến giờ (file gộp), theo pool. Lọc as-of làm trong hàm feature."""
    cols = ["pool_address", "ts", "close", "volume_usd"]
    day = pd.concat([pinned(SCREEN / name / "ohlcv_day.csv", usecols=cols) for name in (*CHAINS, "group_c")])
    merged = pinned(INTERIM / "ohlcv_sample/merged/ohlcv.csv", usecols=[*cols, "timeframe"])
    hour = merged[merged["timeframe"] == "hour"]
    return ({p: g for p, g in day.groupby("pool_address")}, {p: g for p, g in hour.groupby("pool_address")})


def load_swaps(token: Any, window_start: pd.Timestamp, sol_manifest: pd.DataFrame) -> tuple[pd.DataFrame | None, bool, str]:
    """Swap của một pool, cờ "đã thu đủ cửa sổ", và lý do nếu chưa đủ.

    Nhóm C có thư mục riêng (`solana_swaps_c/`, `evm_swaps_c/`), cùng định dạng với A/B. Địa chỉ pool là duy nhất
    giữa các nhóm nên `sol_manifest` là bản gộp manifest A/B và C.
    """
    group_c = token.group == "C"
    if token.chain == "solana":
        path = INTERIM / ("solana_swaps_c" if group_c else "solana_swaps") / f"{token.pool_address}.csv"
        if not path.exists() or token.pool_address not in sol_manifest.index:
            return None, False, "no_swap_file"
        meta = sol_manifest.loc[token.pool_address]
        swaps = pinned(path)
        if len(swaps) != int(meta["swaps"]):
            return None, False, "row_count_mismatch"
        swaps["block_time"] = pd.to_datetime(swaps["block_time"], unit="s", utc=True)
        covered = pd.Timestamp(int(meta["window_start"]), unit="s", tz="UTC")
        if str(meta["swaps_partial"]).lower() == "true":
            covered = max(covered, pd.Timestamp(float(meta["covered_from"]), unit="s", tz="UTC"))
        return swaps, covered <= window_start, "ok" if covered <= window_start else "window_not_covered"
    base = INTERIM / ("evm_swaps_c" if group_c else "evm_swaps") / token.chain / "pools" / token.pool_address
    if not (base.with_suffix(".json").exists() and base.with_suffix(".csv").exists()):
        return None, False, "no_swap_file"
    meta = json.loads(base.with_suffix(".json").read_text())
    # Pool bỏ ≤ ngưỡng log Swap không giải mã được vẫn dùng (thresholds.yaml data_quality, chốt 2026-12-06)
    if not usable_for_analysis(meta, float(load_config("thresholds.yaml")["data_quality"]["evm_swap_max_dropped_log_share"])):
        return None, False, "incomplete_or_partial"
    swaps = pinned(base.with_suffix(".csv"))
    if len(swaps) != int(meta["swaps"]):
        return None, False, "row_count_mismatch"
    swaps["block_time"] = pd.to_datetime(swaps["block_time"], utc=True)
    covers = any(pd.Timestamp(a, tz="UTC") <= window_start and pd.Timestamp(b, tz="UTC") >= token.cutoff.floor("D")
                 for a, b in (r.split("..") for r in meta["ranges"]))
    return swaps, covers, "ok" if covers else "window_not_covered"


def load_holders() -> tuple[dict[str, pd.DataFrame], dict[str, str], dict[str, dict], dict[str, dict]]:
    """Holder snapshot, xếp loại `quality`, dòng creator và dòng LP của từng token.

    Snapshot + `quality` có cả EVM và Solana (`solana_holders/`); creator và LP chỉ EVM. Địa chỉ Solana phân biệt
    hoa thường nên không đổi chữ ở đây.
    """
    snaps: dict[str, pd.DataFrame] = {}
    quality: dict[str, str] = {}
    creators: dict[str, dict] = {}
    lps: dict[str, dict] = {}
    for chain in EVM:
        base = INTERIM / "evm_onchain" / chain
        snaps.update({t: g for t, g in pinned(base / "holder_snapshots.csv", dtype=str).groupby("token_address")})
        quality.update(pinned(base / "manifest.csv", dtype=str).set_index("token_address")["quality"].dropna().to_dict())
        creators.update(pinned(base / "creator_history.csv", dtype=str).set_index("token_address").to_dict("index"))
        lps.update(pinned(base / "lp_summary.csv", dtype=str).set_index("token_address").to_dict("index"))
    HOLDER_SOURCE.update({t: "evm_logs" for t in snaps})
    sol = INTERIM / "solana_holders"
    if (sol / "holder_snapshots.csv").exists() and (sol / "manifest.csv").exists():
        snaps.update({t: g for t, g in pinned(sol / "holder_snapshots.csv", dtype=str).groupby("token_address")})
        helius = pinned(sol / "manifest.csv", dtype=str).set_index("token_address")["quality"].dropna().to_dict()
        quality.update(helius)
        HOLDER_SOURCE.update({t: "helius" for t in helius})
    load_solanatracker_holders(snaps, quality)
    return snaps, quality, creators, lps


def load_solanatracker_holders(snaps: dict[str, pd.DataFrame], quality: dict[str, str]) -> None:
    """Holder Solana của 90 token mở rộng, dựng qua Solana Tracker (2026-12-07).

    Mỗi token chỉ lấy MỘT nguồn: token đã có kết quả Helius thì giữ Helius. Các thư mục Solana Tracker
    (lượt 07/12 và các luồng 09/12) có thể cùng chứa một token: bỏ dòng `collection_error` (lỗi mạng, không
    phải kết quả), còn lại lấy thư mục đầu theo thứ tự tên. Các bản trùng đọc từ cùng cache nên giống nhau.
    """
    picked: dict[str, tuple[str, str]] = {}  # token → (thư mục, quality)
    for folder in sorted(p for p in INTERIM.glob(ST_HOLDER_GLOB) if p.is_dir()):
        if not (folder / "manifest.csv").exists() or not (folder / "holder_snapshots.csv").exists():
            continue
        manifest = pinned(folder / "manifest.csv", dtype=str)
        manifest = manifest[manifest["fail_reason"].fillna("") != "collection_error"]
        for row in manifest.itertuples():
            if row.token_address not in quality and row.token_address not in picked:
                picked[row.token_address] = (folder.name, row.quality)
    for name in sorted({folder for folder, _ in picked.values()}):
        own = {t for t, (folder, _) in picked.items() if folder == name}
        table = pinned(INTERIM / name / "holder_snapshots.csv", dtype=str)
        snaps.update({t: g for t, g in table[table["token_address"].isin(own)].groupby("token_address")})
    quality.update({t: grade for t, (_, grade) in picked.items() if isinstance(grade, str)})
    HOLDER_SOURCE.update({t: "solanatracker" for t in picked})


def load_wallets() -> tuple[dict[str, pd.DataFrame], dict[str, dict]]:
    """Hoạt động đầu tiên của ví và dòng serial-deployer, theo chuỗi EVM; chuỗi chưa có file thì bỏ qua."""
    activity: dict[str, pd.DataFrame] = {}
    deployments: dict[str, dict] = {}
    for chain in EVM:
        base = INTERIM / "evm_wallets" / chain
        if (base / "address_first_activity.csv").exists():
            activity[chain] = pinned(base / "address_first_activity.csv", dtype=str)
        if (base / "creator_deployments.csv").exists():
            deployments.update(pinned(base / "creator_deployments.csv", dtype=str).set_index("token_address").to_dict("index"))
    return activity, deployments


def quote_decimals(swaps: pd.DataFrame | None) -> int | None:
    """Số chữ số thập phân của đồng quote, suy từ cột raw / cột đã chia của bảng swap; không suy được thì None."""
    if swaps is None or "amount_quote_raw" not in swaps:
        return None
    rows = swaps[pd.to_numeric(swaps["amount_quote"], errors="coerce") > 0].head(50)
    found = set()
    for raw, amount in zip(rows["amount_quote_raw"], rows["amount_quote"]):
        ratio = int(raw) / float(amount)
        exponent = round(math.log10(ratio))
        if abs(ratio / 10**exponent - 1) < 1e-6:
            found.add(exponent)
    return found.pop() if len(found) == 1 else None


def indicator_counts(base: Path = INTERIM / "indicators") -> pd.DataFrame:
    """Số ngày wash/LPI đã xác minh bằng swap, lấy từ kết quả indicator (đã cắt as-of cutoff).

    `base`: thư mục kết quả indicator; tập test dùng `indicators_test/` (run_wash_trading/run_lpi --test-prep).
    """
    def read(name: str, count: str, status: str, bad: Any) -> pd.DataFrame:
        """Kết quả A/B, cộng nhóm C (cùng schema). Pool trùng: file group_c thắng (có swap, file A/B chỉ có nến).

        Pool chưa có swap có dòng với số đếm 0, không phải "0 sự kiện" → đặt NaN theo cột trạng thái của file C.
        """
        columns = ["pool_address", count]
        frames = [pinned(base / name, usecols=columns)]
        group_c = base / "group_c" / name
        if group_c.exists():
            c = pinned(group_c, usecols=[*columns, status])
            c.loc[bad(c[status]), count] = float("nan")
            frames.insert(0, c[columns])
        return pd.concat(frames, ignore_index=True).drop_duplicates("pool_address", keep="first")

    wash = read("wash_trading/summary_by_token.csv", "event_days", "status", lambda x: x == "no_swap_file")
    lpi = read("lpi/tokens.csv", "n_confirmed", "swap_status", lambda x: x != "ok")
    out = wash.merge(lpi, on="pool_address", how="outer")
    return out.rename(columns={"event_days": "tg_n_wash_event_days", "n_confirmed": "tg_n_lpi_event_days"}).set_index("pool_address")


RAW_CACHE: dict[str, Any] = {}
SOLANA_CREATORS: dict[str, dict] = {}


def raw_json(raw_ref: str) -> Any:
    """Đọc một body thô đã lưu (có thể đã nén) đúng một lần."""
    if raw_ref not in RAW_CACHE:
        RAW_CACHE.clear() if len(RAW_CACHE) > 64 else None
        RAW_CACHE[raw_ref] = json.loads(read_raw(ROOT, raw_ref))
    return RAW_CACHE[raw_ref]


QA_SWAPS = 20  # số swap cuối trước cutoff dùng để tự kiểm giá (tham số kỹ thuật, không phải ngưỡng nghiên cứu)


def decode_reserve(token: Any, row: pd.Series, qdec: int | None, token_decimals: int | None,
                   virtual: float = 0.0) -> tuple[float, float, int] | None:
    """(dự trữ quote hiệu dụng, giá tức thời quote/token, thứ tự trong block) SAU một swap, giải mã từ raw đã lưu.

    PumpSwap: dự trữ quote hiệu dụng = số dư kho quote + `virtual` (dự trữ ảo ước lượng của pool).
    """
    raw = raw_json(row["raw_ref"])
    if token.chain == "solana":
        tx = find_transaction(raw, row["tx_hash"])
        quote = vault_balance(tx, row["pool_owner"], row["quote_mint"])
        base = vault_balance(tx, row["pool_owner"], token.token_address)
        if quote is None or base is None or base <= 0:
            return None
        return quote + virtual, (quote + virtual) / base, 0
    if qdec is None or token_decimals is None:
        return None
    sqrt_price, liquidity = decode_swap_state(find_log(raw, row["tx_hash"], int(row["event_index"]))["data"])
    token1 = quote_is_token1(token.token_address, row["quote_token"])
    quote = concentrated_quote_reserve(sqrt_price, liquidity, quote_token1=token1, quote_decimals=qdec)
    spot = concentrated_spot_price(sqrt_price, quote_token1=token1, token_decimals=token_decimals, quote_decimals=qdec)
    return quote, spot, int(row["event_index"])


def swap_reserve_points(token: Any, swaps: pd.DataFrame, th: dict, qdec: int | None) -> tuple[pd.DataFrame | None, float, float]:
    """Dự trữ quote ở swap cuối trước hết ngày cutoff và trước mốc `recent_days` ngày (pool V3/V4 và PumpSwap).

    Chỉ giải mã các swap cần, từ raw đã lưu (không gọi API). Trả (chuỗi dự trữ, độ lệch tự kiểm, dự trữ quote ảo).
    Tự kiểm V3/V4: trung vị |log(giá khớp / giá tức thời suy từ dự trữ)| trên `QA_SWAPS` swap cuối trước cutoff
    (lệch lớn = đọc sai chiều token0/token1 hoặc log không phản ánh giá thật, ví dụ hook của V4). Tự kiểm PumpSwap:
    trung vị |log(k sau / k trước)| tính bằng dự trữ hiệu dụng trên các swap KHÔNG dùng để ước lượng V
    (kiểm ngoài mẫu); mô hình đúng thì chỉ cỡ phí (vài phần nghìn).
    """
    token_decimals = None
    if token.chain != "solana":
        meta = json.loads((INTERIM / "evm_swaps" / token.chain / "pools" / f"{token.pool_address}.json").read_text())
        token_decimals = int(meta["token_decimals"])
    end = wt.cutoff_end(token.cutoff)
    ordered = swaps.assign(_t=wt.to_utc_ts(swaps["block_time"]))
    keys = ["_t", "event_index"] if "event_index" in ordered else ["_t"]
    ordered = ordered[ordered["_t"] < end].sort_values(keys)
    points, gaps = [], []
    sample = ordered.tail(QA_SWAPS)
    virtual = 0.0
    if token.chain == "solana":
        # Dự trữ quote ảo: trung vị ước lượng trên nửa lớn hơn (theo lượng quote) của các swap mẫu, vì lệnh bụi
        # bị làm tròn lamport chi phối. Tự kiểm = trung vị |log(k sau / k trước)| với dự trữ hiệu dụng (≈ phí nếu đúng).
        big = sample[pd.to_numeric(sample["amount_quote"]) >= pd.to_numeric(sample["amount_quote"]).median()]
        estimates = [virtual_quote_from_tx(find_transaction(raw_json(r["raw_ref"]), r["tx_hash"]), r["pool_owner"],
                                           r["quote_mint"], token.token_address) for _, r in big.iterrows()]
        estimates = [e for e in estimates if e is not None]
        virtual = float(pd.Series(estimates).median()) if estimates else 0.0
        # Kiểm NGOÀI mẫu: V ước lượng trên `QA_SWAPS` swap cuối, kiểm k trên `QA_SWAPS` swap ngay trước đó.
        older = ordered.iloc[-2 * QA_SWAPS:-QA_SWAPS]
        held_out = older[pd.to_numeric(older["amount_quote"]) >= pd.to_numeric(older["amount_quote"]).median()]
        for _, r in held_out.iterrows():
            tx = find_transaction(raw_json(r["raw_ref"]), r["tx_hash"])
            q0, q1 = (vault_balance(tx, r["pool_owner"], r["quote_mint"], k) for k in ("preTokenBalances", "postTokenBalances"))
            b0, b1 = (vault_balance(tx, r["pool_owner"], token.token_address, k) for k in ("preTokenBalances", "postTokenBalances"))
            if None not in (q0, q1, b0, b1) and min(q0 + virtual, q1 + virtual, b0, b1) > 0:
                gaps.append(abs(math.log((q1 + virtual) * b1 / ((q0 + virtual) * b0))))
    mark = end - pd.Timedelta(days=int(th["features"]["recent_days"]))
    for frame in (ordered[ordered["_t"] < mark].tail(1), ordered.tail(1)):
        for _, row in frame.iterrows():
            decoded = decode_reserve(token, row, qdec, token_decimals, virtual)
            if decoded is not None:
                points.append({"block_ts": int(row["_t"].timestamp()), "seq": decoded[2], "reserve_quote": decoded[0]})
    if token.chain != "solana":
        for _, row in sample.iterrows():
            decoded = decode_reserve(token, row, qdec, token_decimals)
            execution = float(row["amount_quote"]) / float(row["amount_token"]) if float(row["amount_token"]) > 0 else 0.0
            if decoded is not None and execution > 0 and decoded[1] > 0:
                gaps.append(abs(math.log(execution / decoded[1])))
    if not points:
        return None, float("nan"), virtual
    return pd.DataFrame(points), float(pd.Series(gaps).median()) if gaps else float("nan"), virtual


def build_row(token: Any, th: dict, day: dict, hour: dict, sol_manifest: pd.DataFrame,
              snaps: dict, quality: dict, creators: dict, lps: dict, activity: dict, deployments: dict) -> dict[str, Any]:
    empty = pd.DataFrame(columns=["ts", "close", "volume_usd"])
    daily, hourly = day.get(token.pool_address, empty), hour.get(token.pool_address, empty)
    first_close = float(token.first_close) if token.first_close not in (None, "") and pd.notna(token.first_close) else None
    row: dict[str, Any] = {key: getattr(token, key) for key in KEYS}
    stamps = []

    def take(features: dict[str, Any]) -> None:
        stamps.append(features.pop("max_input_ts"))
        row.update(features)

    take(volume_price_features(daily, hourly, token.cutoff, th, first_close))
    window_start = token.cutoff.floor("D") - pd.Timedelta(days=int(th["features"]["window_days"]) - 1)
    swaps, complete, reason = load_swaps(token, window_start, sol_manifest)
    past_days = wt.filter_as_of(daily, "ts", token.cutoff)
    usd = float(past_days.loc[wt.to_utc_ts(past_days["ts"]) >= window_start, "volume_usd"].sum())
    take(trading_graph_features(swaps, token.cutoff, th, window_complete=complete, volume_usd_window=usd))
    row["tg_status"] = reason
    meta_path = INTERIM / ("evm_swaps_c" if token.group == "C" else "evm_swaps") / token.chain / "pools" / f"{token.pool_address}.json"
    # không có tiền tố nhóm feature nên run_model không đưa vào model; chỉ để báo cáo chất lượng dữ liệu
    row["swap_dropped_log_share"] = (dropped_log_share(json.loads(meta_path.read_text()))
                                     if token.chain != "solana" and meta_path.exists() else None)

    snap, grade = snaps.get(token.token_address), quality.get(token.token_address)
    take(holder_features(snap, token.cutoff, th, quality=grade))
    row["hc_quality"] = grade
    row["hc_source"] = HOLDER_SOURCE.get(token.token_address)  # không có tiền tố feature số: chỉ để truy nguồn
    path = INTERIM / "evm_onchain" / token.chain / "tokens" / token.token_address / "transfers.csv"
    transfers = None
    if token.chain in EVM and token.group in ("A", "B") and path.exists():
        transfers = pinned(path, usecols=["block_ts", "from_address", "to_address", "amount_raw"], dtype=str)
    # Ví mới (chỉ EVM): thiếu dữ liệu thì truyền None để bảng vẫn đủ cột (NaN).
    receipts = first_receipts(transfers, token.cutoff) if transfers is not None else None
    take(fresh_wallet_features(snap, activity.get(token.chain), receipts, token.cutoff, th, quality=grade))
    growth = holder_growth(transfers, snap, token.cutoff, th) if row["hc_available"] and transfers is not None else float("nan")
    row[f"hc_holder_growth_{int(th['features']['recent_days'])}d"] = growth
    if token.chain == "solana":
        record = SOLANA_CREATORS.get(token.token_address)
        take(solana_creator_features(record, token.cutoff))
        creator = record.get("creator") if record else None
    else:
        record = creators.get(token.token_address)
        take(creator_features(record, transfers, snap, token.cutoff, quality=grade))
        creator = record.get("creator") if record else None
    creator = creator if isinstance(creator, str) and creator else None
    take(creator_deploy_features(deployments.get(token.token_address) if token.chain in EVM else None, token.cutoff, th))
    row.update(creator_swap_features(creator, swaps, token.cutoff, th, window_complete=complete))

    # Thanh khoản: V2 từ log Sync; V3/V4 từ dự trữ ảo trong log Swap; PumpSwap từ số dư kho (docs/FEATURES.md Mục 3.4).
    pool_swaps = swaps if complete else None
    qdec = 9 if token.chain == "solana" else quote_decimals(pool_swaps)  # Solana: số dư kho đã ở đơn vị nguyên
    events, reserves, gap, source, virtual = None, None, float("nan"), "none", float("nan")
    if token.group == "C":
        source = "group_c_not_supported"  # pool nhóm C không phải PumpSwap/V2 và đường dẫn raw A/B không áp dụng
    events_path = path.with_name("liquidity_events.csv")
    if token.group in ("A", "B") and token.version == "v2" and token.chain in EVM and events_path.exists():
        events = pinned(events_path, dtype=str)
        # Thiếu decimals (chưa có swap) thì vẫn tính được mức đổi dự trữ; phần USD để trống vì không có giá quote.
        reserves, source = v2_quote_reserves(events, token.token_address, qdec if qdec is not None else 0), "v2_sync"
    elif token.group in ("A", "B") and pool_swaps is not None and not pool_swaps.empty:
        reserves, gap, virtual = swap_reserve_points(token, pool_swaps, th, qdec)
        source = "pumpswap_vault" if token.chain == "solana" else "concentrated_virtual"
    quote_usd = quote_usd_price(pool_swaps, hourly, token.cutoff, int(th["features"]["window_days"])) if reserves is not None else float("nan")
    take(liquidity_features(reserves, token.cutoff, th, quote_usd=quote_usd, volume_usd_window=usd, events=events,
                            lp_row=lps.get(token.token_address) if events is not None else None))
    row.update({"lq_quote_usd": quote_usd, "lq_source": source, "qa_lq_model_error": gap, "lq_virtual_quote": virtual})

    used = [s for s in stamps if s is not None]
    row["max_input_ts"] = max(used) if used else None
    if used and row["max_input_ts"] >= wt.cutoff_end(token.cutoff):
        raise wt.LeakageError(f"{token.pool_address}: dữ liệu sau cutoff lọt vào feature")
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--splits", nargs="+", default=list(ALLOWED))
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--test-prep", action="store_true",
                        help="CHỈ chuẩn bị tập test (docs/TEST_PROTOCOL.md bước 3): A/B split test, feature <= cutoff, "
                             "không tính nhãn; ghi vào data/processed/test_run/features_test/")
    args = parser.parse_args()
    indicator_base = INTERIM / "indicators"
    if args.test_prep:
        if args.output != OUT:
            raise SystemExit("--test-prep có thư mục đầu ra cố định, không dùng --output.")
        args.splits, args.output = ["test"], ROOT / "data/processed/test_run/features_test"
        indicator_base = INTERIM / "indicators_test"
    elif set(args.splits) - set(ALLOWED):
        raise SystemExit(f"Chỉ được chạy {ALLOWED}; tập test chuẩn bị bằng --test-prep.")
    th = load_config("thresholds.yaml")
    tokens = load_tokens(args.splits)
    if args.test_prep:
        tokens = tokens[tokens["group"].isin(["A", "B"])].reset_index(drop=True)
    day, hour = load_candles()
    sol_manifest = pd.concat([pinned(INTERIM / name / "manifest.csv", dtype=str)
                              for name in ("solana_swaps", "solana_swaps_c") if (INTERIM / name / "manifest.csv").exists()]
                             ).drop_duplicates("pool_address").set_index("pool_address")
    snaps, quality, creators, lps = load_holders()
    activity, deployments = load_wallets()
    creator_file = INTERIM / "solana_creator/creators.csv"
    if creator_file.exists():
        SOLANA_CREATORS.update(pinned(creator_file, dtype=str).set_index("token_address").to_dict("index"))
    rows = [build_row(t, th, day, hour, sol_manifest, snaps, quality, creators, lps, activity, deployments) for t in tokens.itertuples()]
    table = pd.DataFrame(rows).merge(indicator_counts(indicator_base), left_on="pool_address", right_index=True, how="left")
    table.loc[table["tg_available"] != 1, ["tg_n_wash_event_days", "tg_n_lpi_event_days"]] = float("nan")
    args.output.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.output / "features.csv", index=False)
    available = table.groupby(["chain", "group"])[["vp_available", "tg_available", "hc_available", "hc_fresh_available", "lq_available", "cr_available",
                                                    "cr_deploys_available"]].sum().astype(int)
    report = {"created_at": utc_now(), "splits": args.splits, "tokens": len(table),
              "feature_params": th["features"], "thresholds_version": th.get("version"),
              "available_by_chain_group": {f"{c}/{g}": r.to_dict() for (c, g), r in available.iterrows()},
              "tokens_by_chain_group": {f"{c}/{g}": int(n) for (c, g), n in table.groupby(["chain", "group"]).size().items()},
              "tg_status": table["tg_status"].value_counts().to_dict(), "inputs": INPUTS}
    (args.output / "run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"{len(table)} token → {args.output / 'features.csv'}")
    print(available.assign(tokens=table.groupby(["chain", "group"]).size()).to_string())
    print("tg_status:", report["tg_status"])


if __name__ == "__main__":
    main()
