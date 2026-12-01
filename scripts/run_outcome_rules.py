"""Chạy hai quy tắc kết cục (rug pull trên nến ngày, pump & dump trên nến giờ) cho cửa sổ (cutoff, cutoff + H].

Đây là NHÃN KẾT CỤC mô tả hình dạng giá/volume, không phải kết luận thao túng.
Rug pull: nến ngày từ data/interim/task2/screening/*/ohlcv_day.csv. Pump & dump: nến giờ round 1
(data/interim/ohlcv_sample/round1/ohlcv.csv). H lấy từ configs/split.yaml.

Mặc định chỉ train + validation. Tập test KHÔNG được chạy trong phiên này (script từ chối).
Chạy:   .venv/bin/python scripts/run_outcome_rules.py
Đầu ra: data/interim/indicators/{rug_pull,pump_dump}/{events,tokens}.csv, summary_by_group.csv, run.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from memecoin.collect.common import load_config, utc_now  # noqa: E402
from memecoin.indicators import pump_dump, rugpull  # noqa: E402
from run_lpi import ALLOWED, SCREEN, CHAINS, fingerprint, load_daily, load_tokens  # noqa: E402

HOURLY = ROOT / "data/interim/ohlcv_sample/round1/ohlcv.csv"
OUT = ROOT / "data/interim/indicators"


def summarize(per_token: pd.DataFrame, count_cols: list[str]) -> pd.DataFrame:
    """Gộp theo chuỗi/tập/nhóm: số token, số token có dữ liệu và số token có sự kiện."""
    agg = {"tokens": ("pool_address", "size"), "with_data": ("has_data", "sum")}
    for c in count_cols:
        agg[f"{c}_events"] = (c, "sum")
        agg[f"tokens_with_{c}"] = (c, lambda s: int((s.astype(float) > 0).sum()))
    return per_token.groupby(["chain", "split", "group"]).agg(**agg).reset_index()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--splits", nargs="+", default=list(ALLOWED))
    args = ap.parse_args()
    if any(s not in ALLOWED for s in args.splits):
        sys.exit("Từ chối: chỉ train/validation được chạy trong phiên này (test chạy một lần ở cuối).")
    cfg = load_config("thresholds.yaml")
    horizon = int(load_config("split.yaml")["horizon_days"])
    tokens = load_tokens()
    tokens = tokens[tokens["split"].isin(args.splits)].reset_index(drop=True)
    daily, daily_paths = load_daily()
    hourly_all = pd.read_csv(HOURLY, usecols=["chain", "pool_address", "ts", "close", "volume_usd"])
    hourly = {k: g.drop(columns=["chain", "pool_address"]) for k, g in hourly_all.groupby(["chain", "pool_address"])}

    pd_th = cfg["pump_and_dump"]
    # biến thể độ nhạy P&D: cơ sở lùi x dấu so sánh x gộp/không gộp
    variants = [{"lookback_basis": lb, "comparison": cmp_, "merge_overlapping_events": mg}
                for mg in (False, True) for lb in ("time", "candles") for cmp_ in (">=", ">")]
    rug_events, rug_rows, pd_events, pd_raw_events, pd_rows = [], [], [], [], []
    variant_events: list[list[pd.DataFrame]] = [[] for _ in variants]
    for t in tokens.itertuples():
        key = (t.chain, t.pool_address)
        meta = {"chain": t.chain, "pool_address": t.pool_address, "token_address": t.token_address,
                "split": t.split, "group": t.group, "cutoff": t.cutoff}
        d = daily.get(key)
        row = {**meta, "has_data": False, "daily_candles_in_window": 0, "rug_label": False,
               "rug_unconfirmed_only": False, "rug_events": 0}
        if d is not None:
            ts = pd.to_datetime(d["ts"], utc=True)
            n_in = int(((ts > t.cutoff) & (ts <= t.cutoff + pd.Timedelta(days=horizon))).sum())
            ev = rugpull.rug_pull_in_window(d, t.cutoff, horizon, cfg["rug_pull"])
            for col, v in meta.items():
                ev[col] = v
            rug_events.append(ev)
            row.update(has_data=n_in > 0, daily_candles_in_window=n_in, rug_events=len(ev),
                       rug_label=rugpull.token_rug_label(ev), rug_unconfirmed_only=rugpull.token_rug_unconfirmed(ev),
                       confirmed=int((ev["status"] == "confirmed").sum()),
                       unconfirmed_missing=int((ev["status"] == "unconfirmed_missing").sum()))
        rug_rows.append(row)
        h = hourly.get(key)
        prow = {**meta, "has_data": False, "hourly_candles_in_window": 0, "events": 0, "detections_unmerged": 0, "events_with_gaps": 0}
        if h is not None:
            ev = pump_dump.pump_dump_in_window(h, t.cutoff, horizon, pd_th)
            raw = pump_dump.pump_dump_in_window(h, t.cutoff, horizon, {**pd_th, "merge_overlapping_events": False})
            for frame in (ev, raw):
                for col, v in meta.items():
                    frame[col] = v
            pd_events.append(ev)
            pd_raw_events.append(raw)
            for k, var in enumerate(variants):
                variant_events[k].append(pump_dump.pump_dump_in_window(h, t.cutoff, horizon, {**pd_th, **var}).assign(pool_address=t.pool_address))
            hts = pd.to_datetime(h["ts"], utc=True)
            n_hours = int(((hts >= t.cutoff + pd.Timedelta(days=1)) & (hts < t.cutoff + pd.Timedelta(days=horizon + 1))).sum())
            prow.update(has_data=n_hours > 0, hourly_candles_in_window=n_hours, events=len(ev), detections_unmerged=len(raw),
                        events_with_gaps=int(ev["has_gaps"].sum()) if len(ev) else 0)
        pd_rows.append(prow)

    paths = daily_paths + [HOURLY] + [SCREEN / c / "selected.csv" for c in CHAINS] + [SCREEN / "group_c/selected_c.csv"]
    inputs = [fingerprint(p) for p in paths]
    for name, events, rows, th_key, cols in (
            ("rug_pull", rug_events, rug_rows, "rug_pull", ["rug_label", "rug_unconfirmed_only", "rug_events"]),
            ("pump_dump", pd_events, pd_rows, "pump_and_dump", ["events", "detections_unmerged"])):
        out = OUT / name
        out.mkdir(parents=True, exist_ok=True)
        pd.concat(events, ignore_index=True).to_csv(out / "events.csv", index=False)
        per_token = pd.DataFrame(rows)
        per_token.to_csv(out / "tokens.csv", index=False)
        summ = summarize(per_token, cols)
        summ.to_csv(out / "summary_by_group.csv", index=False)
        extra = {}
        if name == "pump_dump":
            pd.concat(pd_raw_events, ignore_index=True).to_csv(out / "events_unmerged.csv", index=False)
            sens = []
            for var, parts in zip(variants, variant_events):
                allv = pd.concat(parts, ignore_index=True)
                sens.append({**var, "default": all(var[k] == pd_th[k] for k in var), "events": len(allv),
                             "tokens": int(allv["pool_address"].nunique()),
                             "events_AB": int(len(allv.merge(per_token[per_token["group"].isin(["A", "B"])][["pool_address"]], on="pool_address"))),
                             "with_gaps": int(allv["has_gaps"].sum()) if len(allv) else 0})
            pd.DataFrame(sens).to_csv(out / "sensitivity.csv", index=False)
            print(pd.DataFrame(sens).to_string())
        (out / "run.json").write_text(json.dumps({
            "run_at": utc_now(), "splits": args.splits, "horizon_days": horizon, "thresholds": {th_key: cfg[th_key]},
            "inputs": inputs, "tokens": len(tokens),
            "note": "nhãn kết cục trong (cutoff, cutoff + H]; thiếu nến không coi là volume 0; nhãn rug chỉ tính `confirmed`"}, indent=2, ensure_ascii=False))
        print(f"== {name}\n{summ.to_string()}")


if __name__ == "__main__":
    main()
