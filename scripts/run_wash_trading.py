"""Chạy IND-1 wash trading trên dữ liệu đã thu (mặc định train + validation).

Không chạy tập test trong giai đoạn thiết kế (test chỉ chạy một lần ở cuối).
Ghi vào data/interim/indicators/wash_trading/: events.csv, flagged_days.csv,
summary_by_token.csv, summary_by_chain.csv, recurrence.csv, sensitivity.csv, run_meta.json.

Cách chạy: .venv/bin/python scripts/run_wash_trading.py [--splits train validation]

Nhóm C (token hợp lệ tham chiếu, chỉ đo false positive, không tính vào chỉ số chính):
    .venv/bin/python scripts/run_wash_trading.py --group-c
đọc selected_c.csv + nến group_c + swap *_c, ghi vào data/interim/indicators/group_c/wash_trading/
(cùng schema; cột `status` cho biết pool có swap hay không). Không đụng kết quả A/B.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config  # noqa: E402
from memecoin.collect.evm_swaps import dropped_log_share, usable_for_analysis  # noqa: E402
from memecoin.indicators import wash_trading as wt  # noqa: E402

INTERIM = ROOT / "data" / "interim"
CHAINS = ["ethereum", "base", "solana"]
GROUP_C = False  # bật bằng --group-c: đổi nguồn danh sách token, nến và thư mục swap sang nhóm C
PINNED: dict[str, dict] = {}  # tệp đầu vào đã đọc: số dòng, mtime, sha256
SWAP_COLS = ["chain", "pool_address", "block_time", "trader", "side", "amount_quote", "amount_usd"]


def read_pinned(f: Path, **kw) -> pd.DataFrame:
    """Đọc CSV từ một ảnh chụp byte duy nhất và ghi dấu vết (dòng, mtime, sha256) vào PINNED."""
    raw = f.read_bytes()
    df = pd.read_csv(io.BytesIO(raw), **kw)
    PINNED[str(f.relative_to(ROOT))] = {
        "rows": len(df), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "mtime": datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).isoformat()}
    return df


def load_selection(splits: list[str]) -> pd.DataFrame:
    """Token A/B đã chọn của 3 chuỗi, lọc theo split (hoặc nhóm C nếu GROUP_C)."""
    parts, files = [], []
    if GROUP_C:
        f = INTERIM / "task2" / "screening" / "group_c" / "selected_c.csv"
        d = read_pinned(f, dtype=str)
        sel = d[(d["selected_group"] == "C") & d["split"].isin(splits)].copy()
        sel["cutoff"] = pd.to_datetime(sel["cutoff"], utc=True)
        sel.attrs["files"] = [str(f.relative_to(ROOT))]
        return sel.reset_index(drop=True)
    for c in CHAINS:
        f = INTERIM / "task2" / "screening" / c / "selected.csv"
        files.append(f)
        d = read_pinned(f, dtype=str)
        parts.append(d[d["selected_group"].isin(["A", "B"]) & d["split"].isin(splits)])
    sel = pd.concat(parts, ignore_index=True)
    sel["cutoff"] = pd.to_datetime(sel["cutoff"], utc=True)
    sel.attrs["files"] = [str(f.relative_to(ROOT)) for f in files]
    return sel


def load_ohlcv(sel: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Nến ngày của các pool đã chọn, cắt as-of theo cutoff của từng token."""
    parts, files = [], []
    for c in CHAINS:
        f = INTERIM / "task2" / "screening" / ("group_c" if GROUP_C else c) / "ohlcv_day.csv"
        files.append(str(f.relative_to(ROOT)))
        d = read_pinned(f, usecols=["chain", "pool_address", "ts", "close", "volume_usd"])
        parts.append(d[((d["chain"] == c) | (not GROUP_C)) & d["pool_address"].isin(sel.loc[sel["chain"] == c, "pool_address"])])
    d = pd.concat(parts, ignore_index=True)
    # as-of qua cửa vào đã test (apply_cutoffs): lọc rồi assert lại
    return wt.apply_cutoffs(d, "ts", sel.set_index("pool_address")["cutoff"]), files


def _days(first: pd.Timestamp, last_excl: pd.Timestamp) -> list[pd.Timestamp]:
    return list(pd.date_range(first, last_excl - wt.DAY, freq="D", tz="UTC"))


def load_swaps(sel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str]]:
    """Swap, bảng trạng thái từng pool, và bảng (pool, ngày) có swap đầy đủ."""
    swaps, cover, files = [], [], []
    sol_dir = INTERIM / ("solana_swaps_c" if GROUP_C else "solana_swaps")
    evm_dir = INTERIM / ("evm_swaps_c" if GROUP_C else "evm_swaps")
    man_f = sol_dir / "manifest.csv"
    man = read_pinned(man_f).set_index("pool_address")
    files.append(str(man_f.relative_to(ROOT)))
    for r in sel.itertuples():
        cut = r.cutoff
        rec = {"pool_address": r.pool_address, "days": [], "status": "no_swap_file"}
        if r.chain == "solana":
            f = sol_dir / f"{r.pool_address}.csv"
            if f.exists() and r.pool_address in man.index:
                m = man.loc[r.pool_address]
                s = read_pinned(f)
                files.append(str(f.relative_to(ROOT)))
                if len(s) != int(m["swaps"]):  # collector có thể đang ghi thêm
                    rec["status"] = f"row_count_mismatch(csv={len(s)},manifest={int(m['swaps'])})"
                    cover.append(rec)
                    continue
                s["block_time"] = pd.to_datetime(s["block_time"], unit="s", utc=True)
                swaps.append(s.assign(amount_usd=float("nan")))
                first = pd.Timestamp(int(m["window_start"]), unit="s", tz="UTC")
                last = pd.Timestamp(int(m["window_end_exclusive"]), unit="s", tz="UTC")
                rec["status"] = "complete"
                if bool(m["swaps_partial"]):  # chỉ ngày nằm trọn trong phần đã phủ
                    cf = pd.Timestamp(float(m["covered_from"]), unit="s", tz="UTC")
                    first = max(first, cf.ceil("D"))
                    rec["status"] = "partial_covered_days_only"
                rec["days"] = _days(first, last)
        else:
            base = evm_dir / r.chain / "pools" / r.pool_address
            fj, fc = base.with_suffix(".json"), base.with_suffix(".csv")
            if fj.exists() and fc.exists():
                meta = json.loads(fj.read_text())
                rec["dropped_log_share"] = round(dropped_log_share(meta), 6)
                # bỏ ≤ ngưỡng log Swap không giải mã được vẫn dùng (thresholds.yaml data_quality, chốt 2026-12-06)
                if usable_for_analysis(meta, float(load_config("thresholds.yaml")["data_quality"]["evm_swap_max_dropped_log_share"])):
                    s = read_pinned(fc)
                    files.append(str(fc.relative_to(ROOT)))
                    if len(s) != int(meta["swaps"]):
                        rec["status"] = f"row_count_mismatch(csv={len(s)},json={int(meta['swaps'])})"
                        cover.append(rec)
                        continue
                    s["block_time"] = pd.to_datetime(s["block_time"], utc=True)
                    swaps.append(s)
                    a, b = meta["ranges"][0].split("..")
                    rec["days"] = _days(pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC") + wt.DAY)
                    rec["status"] = "complete"
                else:
                    rec["status"] = "incomplete_or_partial"
        cover.append(rec)
    sw = pd.concat([s.reindex(columns=SWAP_COLS) for s in swaps], ignore_index=True) if swaps else pd.DataFrame(columns=SWAP_COLS)
    sw = wt.apply_cutoffs(sw, "block_time", sel.set_index("pool_address")["cutoff"])
    cov = pd.DataFrame(cover)
    ver = cov.explode("days").dropna(subset=["days"]).rename(columns={"days": "day"})[["pool_address", "day"]]
    ver["day"] = pd.to_datetime(ver["day"], utc=True)
    return sw, cov.drop(columns="days"), ver, files


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--splits", nargs="+", default=["train", "validation"])
    ap.add_argument("--group-c", action="store_true", help="chạy cho nhóm C (đo false positive), ghi vào indicators/group_c/")
    ap.add_argument("--out", default=None)
    ap.add_argument("--test-prep", action="store_true",
                    help="CHỈ chuẩn bị tập test (docs/TEST_PROTOCOL.md bước 2): A/B split test, ghi vào indicators_test/; "
                         "chỉ dùng dữ liệu <= cutoff nên không đụng nhãn")
    a = ap.parse_args()
    global GROUP_C
    GROUP_C = a.group_c
    if a.test_prep:
        if a.group_c or a.out:
            sys.exit("--test-prep không đi cùng --group-c / --out (thư mục đầu ra cố định).")
        a.splits, a.out = ["test"], str(INTERIM / "indicators_test" / "wash_trading")
    elif "test" in a.splits:
        sys.exit("Không chạy tập test ở giai đoạn này (test chỉ chạy một lần cuối; chuẩn bị bằng --test-prep).")
    if a.out is None:
        a.out = str(INTERIM / "indicators" / ("group_c" if GROUP_C else "") / "wash_trading")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load((ROOT / "configs" / "thresholds.yaml").read_text())
    th = cfg["wash_trading"]

    sel = load_selection(a.splits)
    ohlcv, ohlcv_files = load_ohlcv(sel)
    swaps, cov, ver, swap_files = load_swaps(sel)
    res = wt.run_pipeline(ohlcv, swaps, ver, th)

    info = sel[["chain", "pool_address", "token_address", "split", "selected_group", "cutoff"]]
    flagged = res["flagged"].merge(info, on="pool_address").merge(cov[["pool_address", "status"]], on="pool_address")
    flagged["unverifiable_reason"] = flagged.apply(_reason, axis=1)
    flagged = flagged.rename(columns={"status": "swap_status"})
    cov_status = cov
    events = res["events"].merge(info, on="pool_address")
    scr = res["screen"]
    summ = wt.summarize(res["events"], res["flagged"], info.merge(cov[["pool_address", "status"]], on="pool_address"),
                        swaps, th)
    summ["screened_days"] = summ["pool_address"].map(scr.groupby("pool_address").size()).fillna(0).astype(int)
    chain = _chain_summary(summ, events, swaps, th, res)
    rec = wt.recurrence(res["events"])
    sens = wt.sensitivity(ohlcv, swaps, ver, cfg)

    flagged.to_csv(out / "flagged_days.csv", index=False)
    events.to_csv(out / "events.csv", index=False)
    summ.to_csv(out / "summary_by_token.csv", index=False)
    chain.to_csv(out / "summary_by_chain.csv", index=False)
    rec.to_csv(out / "recurrence.csv", index=False)
    sens.to_csv(out / "sensitivity.csv", index=False)
    meta = {
        "run_at": datetime.now(timezone.utc).isoformat(), "splits": a.splits,
        "thresholds": th, "sensitivity_grid": {k: v for k, v in cfg["sensitivity"].items() if k.startswith("wash_trading.")},
        "unit": th["zero_risk"]["unit"],
        "flagged_unverifiable_reasons": flagged["unverifiable_reason"].value_counts().to_dict(),
        "input_files": PINNED,
        "pools_selected": len(sel), "swap_status": cov["status"].value_counts().to_dict(),
        "date_range_ohlcv": [str(scr["day"].min()), str(scr["day"].max())],
        "note": "Test split không chạy. Swap chỉ có 7 ngày trước cutoff nên chỉ ngày gắn cờ trong cửa sổ đó xác minh được.",
    }
    (out / "run_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str))
    print(chain.to_string(index=False))
    print(sens.to_string(index=False))


def _reason(r: pd.Series) -> str:
    """Vì sao một ngày gắn cờ chưa xác minh được."""
    if r["verifiable"]:
        return "verifiable"
    if r["status"] not in ("complete", "partial_covered_days_only"):
        return f"no_usable_swap_data:{r['status'].split('(')[0]}"
    return "outside_swap_window"


def _chain_summary(summ: pd.DataFrame, events: pd.DataFrame, swaps: pd.DataFrame, th: dict, res: dict) -> pd.DataFrame:
    rows = []
    for ch, g in list(summ.groupby("chain")) + [("all", summ)]:
        pools = set(g["pool_address"])
        ev = events[events["pool_address"].isin(pools)]
        e = ev[ev["is_event"]]
        mk = wt._event_makers(res["events"][res["events"]["pool_address"].isin(pools)], swaps, th)
        rows.append({
            "chain": ch, "pools": len(g), "pools_with_swaps": int(g["status"].isin(["complete", "partial_covered_days_only"]).sum()),
            "screened_days": int(g["screened_days"].sum()), "flagged_days": int(g["flagged_days"].sum()),
            "tokens_with_flag": int((g["flagged_days"] > 0).sum()),
            "verifiable_flagged_days": int(g["verifiable_days"].sum()),
            "event_days": len(e), "event_tokens": e["pool_address"].nunique(),
            "zero_risk_days": int(ev["is_zero_risk"].sum()), "circular_days": int(ev["is_circular"].sum()),
            "coordinated_days": int(ev["is_coordinated"].sum()), "event_makers": mk["maker"].nunique(),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()
