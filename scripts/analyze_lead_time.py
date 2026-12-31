"""Phân tích lead time: dấu hiệu <= cutoff xuất hiện trước sụp giá bao nhiêu ngày.

Chỉ dữ liệu đã thu (không gọi API), chỉ split train + validation, chỉ token A + B đã chọn.
Sự kiện sụp = ngày đầu tiên trong (cutoff, cutoff + H] mà close <= (1 - 0,8) * close tại cutoff
(hoặc ngày rug pull xác nhận nếu sớm hơn). Ca dương = có sự kiện sụp (khớp nhãn kết cục, docs/METHODOLOGY.md).
Dấu hiệu (mọi dấu hiệu chỉ dùng dữ liệu <= cutoff):
  wash_screen   ngày nến gắn cờ sàng lọc wash (volume tăng > 500% và |giá| < 5%)
  wash_event    ngày wash được xác minh bằng swap (events.csv, is_event)
  lpi_screen    ngày nến gắn cờ LPI pha 1
  lpi_confirmed ngày LPI xác nhận pha 2 (events.csv, confirmed)
  pump_dump     đợt pump & dump nến giờ kết thúc <= cutoff (ngày = ngày dump_end)
  holder_top10  hc_top10_gt_threshold = 1 (thời điểm = cutoff)
  holder_fresh  hc_fresh_gt_threshold = 1 (thời điểm = cutoff)
Chạy: .venv/bin/python scripts/analyze_lead_time.py
Đầu ra: data/processed/lead_time/ (tokens.csv, collapse_distribution.csv, signals_2x2.csv,
signals_2x2_by_group.csv, lead_times.csv, run.json). Ngưỡng sụp đọc từ configs/thresholds.yaml (target.severe_crash_min_drop).
Tham số: --out, --labels. Script dừng (không ghi gì) nếu số ca dương/mẫu khác 25/92 (mẫu trước khi mở rộng, tháng 11), trừ khi --no-check.
Lead time tách hai phần: (ngày dấu hiệu -> cutoff) và (cutoff -> sụp).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now  # noqa: E402
from memecoin.indicators import lpi as lpi_rules  # noqa: E402
from memecoin.indicators import pump_dump as pd_rules  # noqa: E402
from memecoin.indicators import wash_trading as wt  # noqa: E402

CHAINS = ("ethereum", "base", "solana")
SCREEN = ROOT / "data/interim/task2/screening"
LABELS = ROOT / "data/interim/task2/gate_1811/final_2026-11-20/labels_pre_t2.csv"
IND = ROOT / "data/interim/indicators"
FEATURES = ROOT / "data/processed/features/features.csv"
HOURLY = ROOT / "data/interim/ohlcv_sample/merged/ohlcv.csv"
OUT = ROOT / "data/processed/lead_time"
DAY = pd.Timedelta(days=1)
EXPECTED = (92, 25)  # (mẫu có nhãn, ca dương) mẫu trước khi mở rộng (chốt 20/11, đo lại 30/11)
SIGNALS = ("wash_screen", "wash_event", "lpi_screen", "lpi_confirmed", "pump_dump", "holder_top10", "holder_fresh")


# ---------- Hàm tính thuần (có unit test) ----------

def collapse_day(daily: pd.DataFrame, cutoff: pd.Timestamp, horizon_days: int, drop: float = 0.8,
                 rug_day: pd.Timestamp | None = None) -> tuple[pd.Timestamp | None, str]:
    """Ngày sụp đầu tiên trong (cutoff, cutoff + H] và loại sự kiện.

    `daily`: cột `ts` (UTC), `close`. Sụp = close <= (1 - drop) * close tại cutoff (nến ngày cutoff).
    Trả (None, "no_cutoff_close") nếu không có nến ngày cutoff, (None, "none") nếu không sụp.
    `rug_day` nếu có và nằm trong cửa sổ thì lấy sớm hơn.
    """
    cutoff = pd.Timestamp(cutoff).tz_convert("UTC").normalize() if pd.Timestamp(cutoff).tzinfo else pd.Timestamp(cutoff, tz="UTC").normalize()
    d = daily.copy()
    d["day"] = pd.to_datetime(d["ts"], utc=True).dt.normalize()
    d = d.drop_duplicates("day", keep="last").sort_values("day")
    base = d.loc[d["day"] == cutoff, "close"]
    if base.empty or not base.iloc[0] > 0:
        return None, "no_cutoff_close"
    end = cutoff + horizon_days * DAY
    win = d[(d["day"] > cutoff) & (d["day"] <= end)]
    # Sai số 1e-9 để biên đúng 80% (ví dụ 0,2 so với 1 - 0,8) không bị lệch do số thực.
    hit = win[win["close"] / float(base.iloc[0]) - 1 <= -drop + 1e-9]
    first = hit["day"].iloc[0] if len(hit) else None
    kind = "price_drop" if first is not None else "none"
    if rug_day is not None and pd.notna(rug_day):
        rug = pd.Timestamp(rug_day)
        rug = rug.tz_convert("UTC") if rug.tzinfo else rug.tz_localize("UTC")
        rug = rug.normalize()
        if cutoff < rug <= end:
            if first is None or rug < first:
                first, kind = rug, "rug_pull"
            elif rug == first:
                kind = "price_drop_and_rug_pull"  # rug pull xác nhận trùng ngày sụp giá
    return first, kind


def first_signal(days: list[pd.Timestamp], cutoff: pd.Timestamp) -> pd.Timestamp | None:
    """Ngày dấu hiệu sớm nhất nhưng không muộn hơn ngày cutoff (chống rò rỉ); không có thì None."""
    c = pd.Timestamp(cutoff)
    c = (c.tz_convert("UTC") if c.tzinfo else c.tz_localize("UTC")).normalize()
    ok = [d for d in days if pd.notna(d) and d <= c]
    return min(ok) if ok else None


def hourly_as_of(hourly: pd.DataFrame | None, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Nến giờ có ts < 00:00 UTC ngày cutoff + 1; rỗng nếu không có nến giờ nào <= cutoff (không xét được pump & dump)."""
    if hourly is None or not len(hourly):
        return pd.DataFrame(columns=["ts", "close", "volume_usd"])
    return hourly[pd.to_datetime(hourly["ts"], utc=True) < cutoff + DAY]


def two_by_two(has_signal: pd.Series, positive: pd.Series) -> dict:
    """Bảng 2x2 (dấu hiệu x ca dương) và Fisher exact hai phía. Hai Series cùng index bool."""
    s, p = has_signal.astype(bool), positive.astype(bool)
    a, b = int((s & p).sum()), int((~s & p).sum())     # dương: có / không dấu hiệu
    c, d = int((s & ~p).sum()), int((~s & ~p).sum())   # âm: có / không dấu hiệu
    if a + b == 0 or c + d == 0 or a + c == 0:  # thiếu một nhóm, hoặc không token nào có dấu hiệu
        odds, pval = float("nan"), float("nan")
    else:
        odds, pval = fisher_exact([[a, b], [c, d]], alternative="two-sided")
    return {"pos_with": a, "pos_without": b, "neg_with": c, "neg_without": d,
            "rate_pos": a / (a + b) if a + b else float("nan"),
            "rate_neg": c / (c + d) if c + d else float("nan"),
            "odds_ratio": odds, "fisher_p": pval}


# ---------- Nạp dữ liệu ----------

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_selected(labels_path: Path = LABELS) -> pd.DataFrame:
    """Token A + B đã chọn, có nhãn đọc được, split train/validation."""
    lab = pd.read_csv(labels_path)
    sel = lab[lab["selected_group"].notna() & lab["split"].isin(["train", "validation"])].copy()
    sel["cutoff"] = pd.to_datetime(sel["cutoff"], utc=True)
    sel["rug_pull_day"] = pd.to_datetime(sel["rug_pull_day"], utc=True)
    return sel


def load_daily(chains) -> pd.DataFrame:
    frames = [pd.read_csv(SCREEN / c / "ohlcv_day.csv", usecols=["chain", "pool_address", "ts", "close", "volume_usd"])
              for c in chains]
    out = pd.concat(frames, ignore_index=True)
    out["ts"] = pd.to_datetime(out["ts"], utc=True)
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--labels", type=Path, default=LABELS)
    ap.add_argument("--no-check", action="store_true", help="bỏ kiểm 25/92 (chỉ để thử nghiệm)")
    args = ap.parse_args(argv)
    out_dir, labels_path = args.out, args.labels
    cfg = load_config("thresholds.yaml")
    drop = float(cfg["target"]["severe_crash_min_drop"])
    split_cfg = load_config("split.yaml")
    horizon = int(split_cfg["horizon_days"])
    sel = load_selected(labels_path)
    daily_all = load_daily(CHAINS)
    daily_by = {k: g for k, g in daily_all.groupby("pool_address")}

    flagged = pd.read_csv(IND / "wash_trading/flagged_days.csv", parse_dates=["day"])  # để biết ngày nào chưa xác minh được
    wash_ev = pd.read_csv(IND / "wash_trading/events.csv", parse_dates=["day"])
    wash_ev = wash_ev[wash_ev["is_event"]]
    lpi_ev = pd.read_csv(IND / "lpi/events.csv", parse_dates=["day"])
    lpi_conf = lpi_ev[lpi_ev["confirmed"]]
    feats = pd.read_csv(FEATURES).set_index("pool_address")

    hourly = pd.read_csv(HOURLY, usecols=["pool_address", "ts", "timeframe", "close", "volume_usd"])
    hourly = hourly[hourly["timeframe"] == "hour"]
    hourly_by = {k: g for k, g in hourly.groupby("pool_address")}

    rows, cross = [], {"wash_screen_mismatch": 0, "lpi_screen_mismatch": 0, "pump_dump_mismatch": 0}
    for t in sel.itertuples():
        daily = daily_by.get(t.pool_address)
        cut = t.cutoff.normalize()
        rec = {"chain": t.chain, "pool_address": t.pool_address, "group": t.selected_group, "split": t.split,
               "cutoff": cut.date().isoformat(), "label_status": t.label_status}
        d_collapse, kind = (None, "no_daily")
        if daily is not None and t.label_status == "ok":
            d_collapse, kind = collapse_day(daily, cut, horizon, drop, t.rug_pull_day)
        rec["collapse_kind"] = kind
        rec["positive"] = d_collapse is not None
        rec["collapse_day"] = d_collapse.date().isoformat() if d_collapse is not None else ""
        rec["days_cutoff_to_collapse"] = (d_collapse - cut).days if d_collapse is not None else None

        sig: dict[str, list[pd.Timestamp]] = {k: [] for k in SIGNALS}
        evaluable = {k: True for k in SIGNALS}
        if daily is not None:
            dd = daily[daily["ts"].dt.normalize() <= cut]
            scr = wt.screen_daily(dd, cfg["wash_trading"])
            sig["wash_screen"] = list(scr.loc[scr["flagged"], "day"])
            lp = lpi_rules.lpi_asof(daily, cut, cfg["lpi"]["screening"])
            sig["lpi_screen"] = list(lp["day"])
        else:
            evaluable["wash_screen"] = evaluable["lpi_screen"] = False
        sig["wash_event"] = list(wash_ev.loc[wash_ev["pool_address"] == t.pool_address, "day"])
        sig["lpi_confirmed"] = list(lpi_conf.loc[lpi_conf["pool_address"] == t.pool_address, "day"])
        # Xác minh bằng swap chỉ xét được nếu MỌI ngày gắn cờ của token đều xác minh được (không có ngày gắn cờ
        # thì không có gì để xác minh: xét được, kết quả là không có dấu hiệu).
        fl = flagged[flagged["pool_address"] == t.pool_address]
        evaluable["wash_event"] = bool(fl["verifiable"].all()) if len(fl) else True
        le = lpi_ev[lpi_ev["pool_address"] == t.pool_address]
        evaluable["lpi_confirmed"] = bool(le["verifiable"].all()) if len(le) else True
        # Pump & dump nến giờ: chỉ nến <= hết ngày cutoff; cần có nến giờ.
        h = hourly_by.get(t.pool_address)
        hh = hourly_as_of(h, cut)
        if len(hh):
            ev = pd_rules.detect_pump_dumps(hh, cfg["pump_and_dump"])
            sig["pump_dump"] = [pd.Timestamp(x).normalize() for x in ev["dump_end"]] if len(ev) else []
        else:  # không có nến giờ nào <= cutoff: không xét được (tách khỏi mẫu số)
            evaluable["pump_dump"] = False
        # Holder: chỉ token có snapshot dùng được (cờ không NaN); thời điểm = cutoff.
        f = feats.loc[t.pool_address] if t.pool_address in feats.index else None
        for key, col in (("holder_top10", "hc_top10_gt_threshold"), ("holder_fresh", "hc_fresh_gt_threshold")):
            val = f[col] if f is not None else float("nan")
            if pd.isna(val):
                evaluable[key] = False
            elif val == 1:
                sig[key] = [cut]
        # Đối chiếu số đếm với bảng feature (ngày tính lại phải khớp số cờ đã lưu).
        if f is not None:
            if "vp_n_wash_screen_days" in f and len(sig["wash_screen"]) != int(f["vp_n_wash_screen_days"]):
                cross["wash_screen_mismatch"] += 1
            if len(sig["lpi_screen"]) != int(f["vp_n_lpi_screen_days"]):
                cross["lpi_screen_mismatch"] += 1
            if evaluable["pump_dump"] and len(sig["pump_dump"]) != int(f["vp_n_pump_dump_before"]):
                cross["pump_dump_mismatch"] += 1

        for k in SIGNALS:
            fs = first_signal(sig[k], cut)
            rec[f"{k}_evaluable"] = evaluable[k]
            rec[f"{k}_n"] = len([d for d in sig[k] if d <= cut]) if evaluable[k] else None
            rec[f"{k}_first"] = fs.date().isoformat() if fs is not None else ""
            rec[f"{k}_lead_days"] = (d_collapse - fs).days if (fs is not None and d_collapse is not None) else None
            rec[f"{k}_signal_to_cutoff_days"] = (cut - fs).days if fs is not None else None
        rows.append(rec)

    tok = pd.DataFrame(rows)
    tok["days_cutoff_to_collapse"] = tok["days_cutoff_to_collapse"].astype("Int64")
    ok = tok[tok["label_status"] == "ok"].copy()
    pos = ok["positive"]
    check_ok = (len(ok), int(pos.sum())) == EXPECTED
    if not check_ok and not args.no_check:
        raise SystemExit(f"Kiểm cổng thất bại: (mẫu, ca dương) = {(len(ok), int(pos.sum()))}, cần {EXPECTED}. Không ghi đầu ra.")

    dist = ok[pos].groupby("days_cutoff_to_collapse").size().rename("n_positive").reset_index()
    dist["cumulative_share"] = dist["n_positive"].cumsum() / dist["n_positive"].sum()

    def stats(x: pd.Series, name: str) -> dict:
        x = x.dropna().astype(float)
        return {f"{name}_n": int(len(x)), f"{name}_median": x.median() if len(x) else float("nan"),
                f"{name}_min": x.min() if len(x) else float("nan"), f"{name}_max": x.max() if len(x) else float("nan")}

    t2, lead_rows = [], []
    for k in SIGNALS:
        sub = ok[ok[f"{k}_evaluable"].astype(bool)]
        has = sub[f"{k}_n"].fillna(0) > 0
        row = {"signal": k, "n_evaluable": int(len(sub)), "n_pos_evaluable": int(sub["positive"].sum())}
        row.update(two_by_two(has, sub["positive"]))
        # Hai phần của lead: (dấu hiệu -> cutoff) cho ca dương và ca âm có dấu hiệu; (cutoff -> sụp) cho ca dương có dấu hiệu.
        row.update(stats(sub.loc[has & sub["positive"], f"{k}_signal_to_cutoff_days"], "sig_to_cutoff_pos"))
        row.update(stats(sub.loc[has & ~sub["positive"], f"{k}_signal_to_cutoff_days"], "sig_to_cutoff_neg"))
        row.update(stats(sub.loc[has & sub["positive"], "days_cutoff_to_collapse"], "cutoff_to_collapse_pos"))
        row.update(stats(sub.loc[has & sub["positive"], f"{k}_lead_days"], "lead_total_pos"))
        t2.append(row)
        for tk in sub[has].itertuples():
            lead_rows.append({"signal": k, "pool_address": tk.pool_address, "chain": tk.chain, "group": tk.group,
                              "positive": tk.positive, "first_signal": getattr(tk, f"{k}_first"),
                              "signal_to_cutoff_days": getattr(tk, f"{k}_signal_to_cutoff_days"),
                              "cutoff": tk.cutoff, "collapse_day": tk.collapse_day,
                              "cutoff_to_collapse_days": tk.days_cutoff_to_collapse,
                              "lead_total_days": getattr(tk, f"{k}_lead_days")})
    # Gộp: có ít nhất một dấu hiệu giá/volume (không tính holder). Chỉ token xét được ở cả 3 loại.
    trio = ("wash_screen", "lpi_screen", "pump_dump")
    sub = ok[ok[[f"{k}_evaluable" for k in trio]].astype(bool).all(axis=1)]
    anyflag = sub[[f"{k}_n" for k in trio]].fillna(0).sum(axis=1) > 0
    row = {"signal": "any_price_volume (wash_screen|lpi_screen|pump_dump)", "n_evaluable": int(len(sub)),
           "n_pos_evaluable": int(sub["positive"].sum())}
    row.update(two_by_two(anyflag, sub["positive"]))
    t2.append(row)
    sig_tab = pd.DataFrame(t2)

    # Phân tầng theo nhóm A/B cho lpi_screen, và "thuộc nhóm A" như một dấu hiệu (giá đã tăng >= 2 lần trước cutoff).
    strata = []
    for g, part in list(ok.groupby("group")) + [("A+B", ok)]:
        r = {"stratum": g, "signal": "lpi_screen", "n": int(len(part))}
        r.update(two_by_two(part["lpi_screen_n"].fillna(0) > 0, part["positive"]))
        strata.append(r)
    r = {"stratum": "A+B", "signal": "group_is_A (giá >= 2x ngày đầu trước cutoff)", "n": int(len(ok))}
    r.update(two_by_two(ok["group"] == "A", ok["positive"]))
    strata.append(r)
    by_group = pd.DataFrame(strata)

    out_dir.mkdir(parents=True, exist_ok=True)
    tok.to_csv(out_dir / "tokens.csv", index=False)
    dist.to_csv(out_dir / "collapse_distribution.csv", index=False)
    sig_tab.to_csv(out_dir / "signals_2x2.csv", index=False)
    by_group.to_csv(out_dir / "signals_2x2_by_group.csv", index=False)
    pd.DataFrame(lead_rows).to_csv(out_dir / "lead_times.csv", index=False)

    inputs = [labels_path, IND / "wash_trading/flagged_days.csv", IND / "wash_trading/events.csv", IND / "lpi/events.csv",
              FEATURES, HOURLY] + [SCREEN / c / "ohlcv_day.csv" for c in CHAINS]
    meta = {"run_at": utc_now(), "splits": ["train", "validation"], "horizon_days": horizon, "drop": drop,
            "n_selected": int(len(tok)), "n_label_ok": int(len(ok)), "n_positive": int(pos.sum()),
            "check_25_of_92": bool(check_ok),
            "positive_by_collapse_kind": ok[pos].groupby("collapse_kind").size().to_dict(),
            "cross_check_vs_features": cross,
            "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in inputs}}
    (out_dir / "run.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("n_label_ok", "n_positive", "check_25_of_92", "positive_by_collapse_kind", "cross_check_vs_features")}))
    print(sig_tab.round(3).to_string())
    print(by_group.round(4).to_string())
    print(dist.to_string())


if __name__ == "__main__":
    main()
