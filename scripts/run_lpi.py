"""Chạy LPI (IND-2) trên dữ liệu thật đã thu; chỉ dùng dữ liệu <= cutoff của từng token.

Pha 1: nến ngày của mọi token đã chọn (A/B từ sàng lọc, C từ group_c), ngày <= cutoff.
Pha 2: swap theo ngày (Solana, Base, Ethereum) cho các ngày bị gắn cờ nằm trong cửa sổ 7 ngày đã thu
swap; token `swaps_partial` chỉ tin các ngày đủ dữ liệu. Có lưới độ nhạy (mục `sensitivity:` của config).

Mặc định chỉ train + validation. Tập test KHÔNG được chạy trong phiên này (script từ chối).
Chạy:   .venv/bin/python scripts/run_lpi.py
Đầu ra: data/interim/indicators/lpi/{events,tokens,sensitivity}.csv, summary.json, run.json

Nhóm C (đo false positive, không tính vào chỉ số chính):  .venv/bin/python scripts/run_lpi.py --group-c
chỉ xét token C, đọc swap từ solana_swaps_c / evm_swaps_c, ghi vào data/interim/indicators/group_c/lpi/
(cùng schema; cột `swap_status` cho biết pool có swap dùng được hay không). Không đụng kết quả A/B.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now  # noqa: E402
from memecoin.collect.evm_swaps import dropped_log_share, usable_for_analysis  # noqa: E402
from memecoin.indicators import lpi  # noqa: E402

CHAINS = ("ethereum", "base", "solana")
SCREEN = ROOT / "data/interim/task2/screening"
SOLANA_SWAPS = ROOT / "data/interim/solana_swaps"
EVM_SWAPS = ROOT / "data/interim/evm_swaps"
OUT = ROOT / "data/interim/indicators/lpi"
ALLOWED = ("train", "validation")


def fingerprint(path: Path) -> dict:
    """Dấu vân tay file đầu vào để gắn kết quả với đúng phiên bản dữ liệu (collector vẫn đang ghi thêm)."""
    data = path.read_bytes() if path.is_file() else b""
    if path.is_dir():
        return {"path": str(path.relative_to(ROOT)), "files": len(list(path.glob("*")))}
    rows = max(data.count(b"\n") - 1, 0) if path.suffix == ".csv" else None
    return {"path": str(path.relative_to(ROOT)), "rows": rows, "bytes": len(data),
            "mtime": pd.Timestamp(path.stat().st_mtime, unit="s", tz="UTC").isoformat(), "sha256": hashlib.sha256(data).hexdigest()}


def load_tokens(only_c: bool = False) -> pd.DataFrame:
    """Danh sách token đã chọn (A/B + C) kèm split, cutoff, group; `only_c` chỉ giữ nhóm C."""
    frames = []
    for chain in () if only_c else CHAINS:
        df = pd.read_csv(SCREEN / chain / "selected.csv")
        frames.append(df[["chain", "pool_address", "token_address", "split", "cutoff", "selected_group"]])
    c = pd.read_csv(SCREEN / "group_c/selected_c.csv")
    c = c[c["selected_group"] == "C"]
    frames.append(c[["chain", "pool_address", "token_address", "split", "cutoff", "selected_group"]])
    out = pd.concat(frames, ignore_index=True).rename(columns={"selected_group": "group"})
    out["cutoff"] = pd.to_datetime(out["cutoff"], utc=True)
    return out


def load_daily() -> tuple[dict[tuple[str, str], pd.DataFrame], list[Path]]:
    """Nến ngày theo (chain, pool) từ các file sàng lọc; trả cả danh sách file đã đọc."""
    paths = [SCREEN / c / "ohlcv_day.csv" for c in CHAINS] + [SCREEN / "group_c/ohlcv_day.csv"]
    df = pd.concat([pd.read_csv(p, usecols=["chain", "pool_address", "ts", "close", "volume_usd"]) for p in paths])
    df = df.drop_duplicates(["chain", "pool_address", "ts"], keep="last")
    return {k: g.drop(columns=["chain", "pool_address"]) for k, g in df.groupby(["chain", "pool_address"])}, paths


def load_swap_sources(tokens: pd.DataFrame) -> dict[tuple[str, str], dict]:
    """Swap đã thu theo (chain, pool): đường dẫn, cửa sổ, cờ partial. Chỉ đọc, không sửa."""
    sources: dict[tuple[str, str], dict] = {}
    man = pd.read_csv(SOLANA_SWAPS / "manifest.csv")
    for _, r in man.iterrows():
        covered = pd.to_datetime(r["covered_from"], unit="s", utc=True) if pd.notna(r["covered_from"]) else None
        sources[("solana", r["pool_address"])] = {
            "path": SOLANA_SWAPS / f"{r['pool_address']}.csv", "window_start": pd.to_datetime(r["window_start"], unit="s", utc=True),
            "cutoff": pd.Timestamp(r["cutoff"], tz="UTC"), "partial": bool(r["swaps_partial"]), "covered_from": covered,
            "complete": True, "expected_rows": int(r["swaps"])}
    # EVM: pools.csv bị ghi đè bởi lần chạy gần nhất nên lấy sự thật từ file JSON của từng pool
    for t in tokens[tokens["chain"].isin(["base", "ethereum"])].itertuples():
        meta_path = EVM_SWAPS / t.chain / "pools" / f"{t.pool_address}.json"
        if not meta_path.exists():
            continue
        meta = json.loads(meta_path.read_text())
        sources[(t.chain, t.pool_address)] = {
            "path": EVM_SWAPS / t.chain / "pools" / f"{t.pool_address}.csv",
            "window_start": pd.Timestamp(meta["ranges"][0].split("..")[0], tz="UTC"),
            "cutoff": pd.Timestamp(meta["ranges"][-1].split("..")[1], tz="UTC"),
            "partial": bool(meta["swaps_partial"]), "covered_from": None,
            # bỏ ≤ ngưỡng log Swap không giải mã được vẫn dùng (thresholds.yaml data_quality, chốt 2026-12-06)
            "complete": usable_for_analysis(meta, float(load_config("thresholds.yaml")["data_quality"]["evm_swap_max_dropped_log_share"])),
            "dropped_log_share": dropped_log_share(meta),
            "expected_rows": int(meta["swaps"])}
    return sources


def swap_stats(src: dict | None, unit: str) -> tuple[pd.DataFrame | None, str]:
    """Thống kê swap theo ngày của một pool và lý do nếu không dùng được ("ok" nếu dùng được).

    Bỏ pool khi chưa có file/chưa thu xong hoặc số dòng CSV lệch với manifest/JSON (collector đang ghi)."""
    if src is None:
        return None, "no_swap_source"
    if not src["complete"]:
        return None, "collection_incomplete"
    if not src["path"].exists():
        return None, "swap_file_missing"
    df = pd.read_csv(src["path"], usecols=["block_time", "trader", "side", "amount_quote"] +
                     (["quote_mint"] if "solana" in str(src["path"]) else []) +
                     (["amount_usd"] if unit == "usd" else []))
    if len(df) != src["expected_rows"]:
        return None, f"row_count_mismatch(csv={len(df)},expected={src['expected_rows']})"
    if not len(df):
        return None, "empty_swap_file"
    return lpi.daily_swap_stats(df, unit), "ok"


def evaluate(daily: pd.DataFrame, cutoff: pd.Timestamp, src: dict | None, stats: pd.DataFrame | None,
             status: str, screen_th: dict, verify_th: dict) -> pd.DataFrame:
    """Các ngày bị gắn cờ pha 1 (<= cutoff) kèm trạng thái kiểm chứng, lý do chưa kiểm chứng và xác nhận pha 2."""
    ev = lpi.lpi_asof(daily, cutoff, screen_th)
    ev["verifiable"] = False
    ev["confirmed"] = False
    ev["unverifiable_reason"] = ""
    ev["in_7d_window"] = (ev["day"] >= cutoff - pd.Timedelta(days=6)) & (ev["day"] <= cutoff)
    if ev.empty:
        return ev
    if src is None or stats is None:
        ev["unverifiable_reason"] = status
        return ev
    ev["verifiable"] = lpi.verifiable_days(ev["day"], src["window_start"], src["cutoff"], src["partial"], src["covered_from"])
    ev["unverifiable_reason"] = ["" if v else ("outside_swap_window" if not (src["window_start"] <= d <= src["cutoff"]) else "partial_not_covered")
                                 for d, v in zip(ev["day"], ev["verifiable"])]
    ver = lpi.verify_days(stats, verify_th)[["day", "n_swaps", "buy_ratio", "unique_traders", "confirmed"]]
    ev = ev.drop(columns="confirmed").merge(ver, on="day", how="left")
    ev["confirmed"] = (ev["confirmed"].fillna(False).astype(bool)) & ev["verifiable"]
    return ev


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--splits", nargs="+", default=list(ALLOWED))
    ap.add_argument("--group-c", action="store_true", help="chỉ nhóm C, swap *_c, ghi vào indicators/group_c/lpi")
    ap.add_argument("--test-prep", action="store_true",
                    help="CHỈ chuẩn bị tập test (docs/TEST_PROTOCOL.md bước 2): A/B split test, ghi vào indicators_test/lpi; "
                         "chỉ dùng dữ liệu <= cutoff nên không đụng nhãn")
    args = ap.parse_args()
    global SOLANA_SWAPS, EVM_SWAPS, OUT
    if args.test_prep:
        if args.group_c:
            sys.exit("--test-prep không đi cùng --group-c.")
        args.splits, OUT = ["test"], ROOT / "data/interim/indicators_test/lpi"
    if args.group_c:
        SOLANA_SWAPS = ROOT / "data/interim/solana_swaps_c"
        EVM_SWAPS = ROOT / "data/interim/evm_swaps_c"
        OUT = ROOT / "data/interim/indicators/group_c/lpi"
    if any(s not in ALLOWED for s in args.splits) and not args.test_prep:
        sys.exit("Từ chối: chỉ train/validation được chạy trong phiên này (test chạy một lần ở cuối).")
    cfg = load_config("thresholds.yaml")
    th = cfg["lpi"]
    tokens = load_tokens(only_c=args.group_c)
    tokens = tokens[tokens["split"].isin(args.splits)].reset_index(drop=True)
    if args.test_prep:
        tokens = tokens[tokens["group"].isin(["A", "B"])].reset_index(drop=True)
    daily, daily_paths = load_daily()
    sources = load_swap_sources(tokens)
    unit = th["verification"]["volume_unit"]
    keys = set(zip(tokens["chain"], tokens["pool_address"]))
    stats_cache = {k: swap_stats(sources.get(k), unit) for k in keys}

    def run(screen_th: dict, verify_th: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
        events, rows = [], []
        for t in tokens.itertuples():
            key = (t.chain, t.pool_address)
            d = daily.get(key)
            if d is None:
                rows.append({**t._asdict(), "n_candles": 0, "n_flagged": 0, "n_verifiable": 0, "n_confirmed": 0, "missed_by_gap": 0})
                continue
            stats, status = stats_cache[key]
            ev = evaluate(d, t.cutoff, sources.get(key), stats, status, screen_th, verify_th)
            asof = d[pd.to_datetime(d["ts"], utc=True).dt.normalize() <= t.cutoff]
            for col in ("chain", "pool_address", "token_address", "split", "group"):
                ev[col] = getattr(t, col)
            ev["cutoff"] = t.cutoff
            events.append(ev)
            rows.append({**t._asdict(), "n_candles": len(asof), "n_flagged": len(ev), "n_verifiable": int(ev["verifiable"].sum()),
                         "n_confirmed": int(ev["confirmed"].sum()), "missed_by_gap": lpi.missed_by_gap(asof, screen_th),
                         "swaps_available": stats is not None, "swap_status": status})
        return (pd.concat(events, ignore_index=True) if events else pd.DataFrame()), pd.DataFrame(rows).drop(columns="Index")

    events, per_token = run(th["screening"], th["verification"])
    # lưới độ nhạy: đổi MỘT tham số mỗi lần, giữ các tham số khác ở mặc định
    sens_rows = []
    for key, values in cfg["sensitivity"].items():
        if not key.startswith("lpi."):
            continue
        _, phase, name = key.split(".")
        for v in values:
            s_th, v_th = dict(th["screening"]), dict(th["verification"])
            (s_th if phase == "screening" else v_th)[name] = v
            ev, pt = run(s_th, v_th)
            sens_rows.append({"parameter": key, "value": v, "default": v == th[phase][name], "flagged_days": int(pt["n_flagged"].sum()),
                              "tokens_flagged": int((pt["n_flagged"] > 0).sum()), "verifiable_days": int(pt["n_verifiable"].sum()),
                              "confirmed_days": int(pt["n_confirmed"].sum()),
                              "tokens_confirmed": int((pt["n_confirmed"] > 0).sum())})
    OUT.mkdir(parents=True, exist_ok=True)
    events.to_csv(OUT / "events.csv", index=False)
    per_token.to_csv(OUT / "tokens.csv", index=False)
    pd.DataFrame(sens_rows).to_csv(OUT / "sensitivity.csv", index=False)
    grp = per_token.groupby(["chain", "split", "group"]).agg(
        tokens=("pool_address", "size"), candles=("n_candles", "sum"), flagged_days=("n_flagged", "sum"),
        tokens_flagged=("n_flagged", lambda s: int((s > 0).sum())), verifiable_days=("n_verifiable", "sum"),
        confirmed_days=("n_confirmed", "sum"), missed_by_gap=("missed_by_gap", "sum")).reset_index()
    grp.to_csv(OUT / "summary_by_group.csv", index=False)
    used = [sources[k]["path"] for k in sorted(keys) if stats_cache[k][0] is not None]
    inputs = [fingerprint(p) for p in daily_paths + [SCREEN / c / "selected.csv" for c in CHAINS] +
              [SCREEN / "group_c/selected_c.csv", SOLANA_SWAPS / "manifest.csv"] + used]
    skipped = {f"{k[0]}:{k[1]}": stats_cache[k][1] for k in sorted(keys) if stats_cache[k][0] is None}
    (OUT / "run.json").write_text(json.dumps({
        "run_at": utc_now(), "splits": args.splits, "thresholds": {"lpi": th}, "sensitivity_grid": {k: v for k, v in cfg["sensitivity"].items() if k.startswith("lpi.")},
        "inputs": inputs, "swap_pools_skipped": skipped, "tokens": len(tokens),
        "note": "swap EVM/Solana không có USD: buy_ratio tính trên lượng quote; chỉ cửa sổ 7 ngày đến cutoff"}, indent=2, ensure_ascii=False))
    print(grp.to_string())
    print(pd.DataFrame(sens_rows).to_string())


if __name__ == "__main__":
    main()
