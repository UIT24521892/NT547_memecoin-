"""Độ nhạy bộ lọc "còn hoạt động tại cutoff" (PLAN 4.1): ngưỡng volume trung bình 7 ngày $100 / $1.000 / $10.000.

Chỉ ĐẾM trên tập token đã sàng lọc có cutoff ở train/validation. Không chọn lại mẫu A/B, không gọi API, không
dùng split test. Tập này là tập sàng lọc (do trần sàng lọc và lọc trước), KHÔNG phải mẫu thay thế.
Chạy: .venv/bin/python scripts/active_filter_sensitivity.py
Đầu ra: data/processed/active_filter/ (by_threshold.csv, by_threshold_all_chains.csv, ab_subset_by_threshold.csv,
by_volume_band.csv, tokens.csv, run.json).
"Sụp từ đỉnh trước cutoff" báo theo hai định nghĩa đỉnh: đỉnh giá đóng cửa (mặc định của bảng nhãn) và đỉnh giá cao nhất (high).
Ngưỡng volume: --thresholds (mặc định 100 1000 10000, PLAN 4.1); ngưỡng sụp đọc từ configs/thresholds.yaml.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now  # noqa: E402

CHAINS = ("ethereum", "base", "solana")
SCREEN = ROOT / "data/interim/task2/screening"
LABELS = ROOT / "data/interim/task2/gate_1811/final_2026-11-20/labels_pre_t2.csv"
OUT = ROOT / "data/processed/active_filter"
THRESHOLDS = (100.0, 1000.0, 10000.0)
LABELS_PATH = LABELS  # main có thể đổi theo --labels
COLLAPSE = 0.8  # PLAN 5.2: sụp >= 80% (main đọc lại từ configs/thresholds.yaml, target.severe_crash_min_drop)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson 95% cho tỷ lệ k/n; n = 0 trả (nan, nan)."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return centre - half, centre + half


def summarize(tokens: pd.DataFrame, threshold: float, collapse: float = COLLAPSE) -> dict:
    """Đếm ở một ngưỡng volume trên tập sàng lọc `tokens` (mỗi dòng một token có cutoff).

    Cột cần: active_volume_usd, pre_cutoff_drop_from_peak (số âm, -0,9 = giảm 90% từ đỉnh), min_close_drop
    (số âm), rug_pull_day, label_status, group_a (bool). Token đạt = active_volume_usd >= threshold.
    Ca dương = min_close_drop <= -collapse hoặc có rug_pull_day; chỉ tính trên label_status == "ok".
    """
    t = tokens[tokens["active_volume_usd"] >= threshold]
    n = len(t)
    pre = int((t["pre_cutoff_drop_from_peak"] <= -collapse).sum())
    lab = t[t["label_status"] == "ok"]
    pos = int(((lab["min_close_drop"] <= -collapse) | lab["rug_pull_day"].notna()).sum())
    out_high: dict = {}
    if "pre_cutoff_drop_from_peak_high" in t:
        pre_h = int((t["pre_cutoff_drop_from_peak_high"] <= -collapse).sum())
        out_high = {"n_pre_collapse_high": pre_h, "share_pre_collapse_high": pre_h / n if n else float("nan")}
    lo_pre, hi_pre = wilson(pre, n)
    lo_pos, hi_pos = wilson(pos, len(lab))
    return {"threshold_usd": threshold, "n_screened": int(len(tokens)), "n_pass": n,
            "share_pass": n / len(tokens) if len(tokens) else float("nan"),
            "n_group_a_eligible": int(t["group_a"].fillna(False).astype(bool).sum()),
            "n_pre_collapse": pre, "share_pre_collapse": pre / n if n else float("nan"),
            "pre_collapse_ci_lo": lo_pre, "pre_collapse_ci_hi": hi_pre,
            "n_label_ok": int(len(lab)), "n_positive": pos,
            "positive_rate": pos / len(lab) if len(lab) else float("nan"),
            "positive_ci_lo": lo_pos, "positive_ci_hi": hi_pos, **out_high}


def band_table(tokens: pd.DataFrame, edges: tuple[float, ...], collapse: float = COLLAPSE) -> pd.DataFrame:
    """Theo dải volume [edge_i, edge_{i+1}): số token có nhãn, trung vị số nến trong cửa sổ nhãn và số ca dương.

    Dùng để xem tỷ lệ dương tăng theo ngưỡng có phải một phần do token volume thấp có ít nến trong cửa sổ nhãn.
    """
    lab = tokens[tokens["label_status"] == "ok"]
    bounds = list(edges) + [float("inf")]
    rows = []
    for lo, hi in zip([0.0] + list(edges), bounds):
        b = lab[(lab["active_volume_usd"] >= lo) & (lab["active_volume_usd"] < hi)]
        pos = int(((b["min_close_drop"] <= -collapse) | b["rug_pull_day"].notna()).sum())
        rows.append({"band_lo_usd": lo, "band_hi_usd": hi, "n_label_ok": int(len(b)),
                     "median_candles_in_window": float(b["candles_in_window"].median()) if len(b) else float("nan"),
                     "n_positive": pos})
    return pd.DataFrame(rows)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def peak_high_drop(chains=CHAINS) -> pd.DataFrame:
    """Mức thay đổi từ đỉnh HIGH (nến ngày <= ngày cutoff) đến close tại cutoff, số âm; cột pre_cutoff_drop_from_peak_high."""
    sel = load_screened(with_high=False)
    frames = [pd.read_csv(SCREEN / c / "ohlcv_day.csv", usecols=["pool_address", "ts", "high", "close"]) for c in chains]
    oh = pd.concat(frames, ignore_index=True)
    oh["day"] = pd.to_datetime(oh["ts"], utc=True).dt.normalize()
    oh = oh.merge(sel[["pool_address", "cutoff"]].assign(cutoff=lambda d: pd.to_datetime(d["cutoff"], utc=True).dt.normalize()),
                  on="pool_address")
    oh = oh[oh["day"] <= oh["cutoff"]]
    peak = oh.groupby("pool_address")["high"].max()
    at_cut = oh[oh["day"] == oh["cutoff"]].drop_duplicates("pool_address", keep="last").set_index("pool_address")["close"]
    return (at_cut / peak - 1).rename("pre_cutoff_drop_from_peak_high").reset_index()


def load_screened(with_high: bool = True) -> pd.DataFrame:
    scr = pd.concat([pd.read_csv(SCREEN / c / "screened.csv") for c in CHAINS], ignore_index=True)
    scr = scr[scr["split"].isin(["train", "validation"]) & scr["cutoff"].notna()]
    scr = scr[["chain", "pool_address", "split", "cutoff", "active_volume_usd", "active", "group_a", "price_ratio"]]
    lab = pd.read_csv(LABELS_PATH)[["chain", "pool_address", "pre_cutoff_drop_from_peak", "min_close_drop", "rug_pull_day",
                                    "label_status", "candles_in_window", "selected_group"]]
    out = scr.merge(lab, on=["chain", "pool_address"], how="left", validate="one_to_one")
    if out["label_status"].isna().any():
        raise ValueError("Có token sàng lọc không có trong bảng nhãn")
    if with_high:
        out = out.merge(peak_high_drop(), on="pool_address", how="left", validate="one_to_one")
    return out


def main(argv: list[str] | None = None) -> None:
    global LABELS_PATH
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--labels", type=Path, default=LABELS)
    ap.add_argument("--thresholds", type=float, nargs="+", default=list(THRESHOLDS))
    args = ap.parse_args(argv)
    LABELS_PATH = args.labels
    thresholds = tuple(args.thresholds)
    collapse = float(load_config("thresholds.yaml")["target"]["severe_crash_min_drop"])
    cfg = load_config("split.yaml")["sampling"]
    base = float(cfg["active_min_mean_volume_usd"])
    tokens = load_screened()
    # Kiểm tra: cột `active` đã lưu phải khớp ngưỡng cấu hình.
    mismatch = int(((tokens["active_volume_usd"] >= base) != tokens["active"].astype(bool)).sum())

    def table(frame: pd.DataFrame, ths: tuple[float, ...]) -> pd.DataFrame:
        rows = []
        for chain, g in list(frame.groupby("chain")) + [("all", frame)]:
            for th in ths:
                r = summarize(g, th, collapse)
                r["chain"] = chain
                rows.append(r)
        t = pd.DataFrame(rows)
        return t[["chain"] + [c for c in t.columns if c != "chain"]]

    # Thêm dòng "không lọc" (ngưỡng 0) để so sánh.
    tab = table(tokens, (0.0,) + thresholds)
    # Tập con A + B đã chọn (92 + 2 token): KHÔNG chọn lại ở từng ngưỡng; ngưỡng khác $1.000 chỉ lọc bớt tập con này.
    ab = table(tokens[tokens["selected_group"].notna()], thresholds)
    bands = band_table(tokens, thresholds, collapse)

    args.out.mkdir(parents=True, exist_ok=True)
    tab[tab["chain"] != "all"].to_csv(args.out / "by_threshold.csv", index=False)
    tab[tab["chain"] == "all"].to_csv(args.out / "by_threshold_all_chains.csv", index=False)
    ab.to_csv(args.out / "ab_subset_by_threshold.csv", index=False)
    bands.to_csv(args.out / "by_volume_band.csv", index=False)
    tokens.to_csv(args.out / "tokens.csv", index=False)
    inputs = [LABELS_PATH] + [SCREEN / c / "screened.csv" for c in CHAINS] + [SCREEN / c / "ohlcv_day.csv" for c in CHAINS]
    meta = {"run_at": utc_now(), "splits": ["train", "validation"], "n_screened_with_cutoff": int(len(tokens)),
            "collapse_threshold": collapse, "config_active_min_mean_volume_usd": base,
            "active_flag_mismatch_vs_config": mismatch, "thresholds_usd": list(thresholds),
            "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in inputs}}
    (args.out / "run.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("n_screened_with_cutoff", "active_flag_mismatch_vs_config")}))
    pd.set_option("display.width", 250)
    print(tab.round(3).to_string())
    print("A+B subset"); print(ab[ab.chain.isin(["all"])].round(3).to_string())
    print(ab.round(3)[["chain", "threshold_usd", "n_pass", "n_label_ok", "n_positive", "positive_rate", "positive_ci_lo", "positive_ci_hi"]].to_string())
    print(bands.to_string())


if __name__ == "__main__":
    main()
