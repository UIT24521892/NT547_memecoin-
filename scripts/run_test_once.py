"""Chạy tập test MỘT LẦN theo docs/TEST_PROTOCOL.md (đọc file đó trước khi chạy).

Nguồn nhãn: nến ngày "đợt 1" (data/interim/task2/screening/*/ohlcv_day.csv, tới hết ngày cuối của đợt 1) gộp với nến
ngày "đợt 2" (data/interim/ohlcv_sample/round2/ohlcv.csv, chỉ timeframe day) để phủ hết cửa sổ nhãn của tập test.
Trùng (pool, ngày) thì đợt 1 thắng nên nhãn train/validation không đổi. coverage.json của đợt 2 được dùng làm chốt chặn
trong --check: token test cần đợt 2 mà không có series day phủ hết cửa sổ (hoặc có lỗi) thì không ghi freeze.json.

Hai chế độ:
  --check  Chuẩn bị, KHÔNG đọc nhãn test. Kiểm tra feature test, số nến trong cửa sổ nhãn (chỉ đếm), chạy thử
           toàn bộ quy trình với validation đóng vai "test" (fit trên train) và so với
           data/processed/model/metrics.json (phải khớp). Đạt thì ghi data/processed/test_run/freeze.json
           (SHA-256 của code, config, feature, nguồn nhãn).
  --run    Chạy thật. Từ chối nếu chưa có freeze.json, nếu bất kỳ file nào đổi so với freeze.json, hoặc nếu
           LOCK.json đã tồn tại (đã chạy rồi). Tạo LOCK.json trước khi đọc nhãn test.

Lần chạy thứ hai: script từ chối. Nếu lần đầu dừng giữa chừng vì lỗi code (LOCK có status "started", chưa có
kết quả) thì chỉ được chạy lại bằng --after-crash "<lý do>", không đổi tham số; lý do được ghi vào LOCK.json.

Chạy:   .venv/bin/python scripts/run_test_once.py --check
        .venv/bin/python scripts/run_test_once.py --run
Đầu ra: data/processed/test_run/{freeze.json, LOCK.json, check.json, results/}
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import run_model as rm  # noqa: E402
from memecoin.collect.common import load_config, utc_now  # noqa: E402
from memecoin.indicators import rugpull  # noqa: E402
from memecoin.model import baselines, labels as lab, rule_score as rs, rule_score_v2 as r2, train_eval as te  # noqa: E402

RUN_DIR = ROOT / "data/processed/test_run"
TEST_FEATURES = RUN_DIR / "features_test/features.csv"
FREEZE, LOCK, RESULTS = RUN_DIR / "freeze.json", RUN_DIR / "LOCK.json", RUN_DIR / "results"
DAILY_SOURCES = [rm.SCREEN / n / "ohlcv_day.csv" for n in (*rm.CHAINS, "group_c")]      # nến ngày đợt 1
ROUND2_DAY = ROOT / "data/interim/ohlcv_sample/round2/ohlcv.csv"                         # nến đợt 2 (day + hour)
ROUND2_COVERAGE = ROOT / "data/interim/ohlcv_sample/round2/coverage.json"
LABEL_SOURCES = [*DAILY_SOURCES, ROUND2_DAY, ROUND2_COVERAGE, rm.RUG]
FROZEN_FILES = [
    ROOT / "docs/TEST_PROTOCOL.md", Path(__file__).resolve(), ROOT / "scripts/run_model.py",
    *sorted((ROOT / "src/memecoin/model").glob("*.py")), ROOT / "src/memecoin/indicators/rugpull.py",
    ROOT / "configs/thresholds.yaml", ROOT / "configs/split.yaml",
    rm.FEATURES, TEST_FEATURES, *LABEL_SOURCES,
]
PRIMARY_FIT = ("train", "validation")   # mô hình chính: fit lại trên train + validation (TEST_PROTOCOL.md mục 3)
SECONDARY_FIT = ("train",)              # độ nhạy: đúng mô hình đã đánh giá trên validation
METHODS = ("naive", "ret_continuous", "rule_v1", "rule_v2", "lr", "gb")


def rel(p: Path) -> str:
    return str(p.resolve().relative_to(ROOT))


def fingerprints() -> dict[str, str]:
    return {rel(p): rm.sha(p) for p in FROZEN_FILES}


# ---------------- dữ liệu ----------------

def load_frames() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(train+validation A/B, test A/B, nhóm C) từ hai bảng feature. Chưa gắn nhãn."""
    trva = rm.pinned(rm.FEATURES, low_memory=False)
    test = rm.pinned(TEST_FEATURES, low_memory=False)
    if set(trva["split"]) - {"train", "validation"} or set(test["split"]) != {"test"}:
        raise SystemExit("Bảng feature lẫn split: features.csv chỉ được có train/validation, features_test chỉ có test.")
    if set(test["group"]) - {"A", "B"}:
        raise SystemExit("features_test chỉ được có nhóm A/B.")
    cfg = load_config("thresholds.yaml")["risk_score"]
    need = {c for cols in cfg["model_features"].values() for c in cols} | {"vp_ret_total"}
    missing = sorted(need - set(test.columns))
    if missing:
        raise SystemExit(f"features_test thiếu cột feature: {missing}")
    c = trva[trva["group"] == "C"].reset_index(drop=True)
    ab = trva[trva["group"].isin(["A", "B"])].reset_index(drop=True)
    return ab, test.reset_index(drop=True), c


def load_label_candles(usecols: list[str], daily_paths: list[Path] | None = None,
                       round2_path: Path | None = None) -> pd.DataFrame:
    """Nến ngày dùng gán nhãn: đợt 1 (`daily_paths`) gộp đợt 2 (`round2_path`, chỉ timeframe day). `ts` là datetime UTC.

    Trùng (pool_address, ts) thì giữ đợt 1 (lab.extend_candles). `usecols` phải có pool_address và ts."""
    daily_paths = DAILY_SOURCES if daily_paths is None else daily_paths
    round2_path = ROUND2_DAY if round2_path is None else round2_path
    base = pd.concat([pd.read_csv(p, usecols=usecols) for p in daily_paths], ignore_index=True)
    base["ts"] = pd.to_datetime(base["ts"], utc=True)
    r2 = pd.read_csv(round2_path, usecols=list(dict.fromkeys([*usecols, "timeframe"])))
    r2 = r2[r2["timeframe"] == "day"][usecols].copy()
    r2["ts"] = pd.to_datetime(r2["ts"], utc=True)
    return lab.extend_candles(base, r2)


def last_round1_day() -> pd.Timestamp:
    """Ngày nến cuối của đợt 1 (max ts ở file sàng lọc ba chuỗi, không tính group_c)."""
    ts = pd.concat([pd.read_csv(rm.SCREEN / ch / "ohlcv_day.csv", usecols=["ts"])["ts"] for ch in rm.CHAINS])
    return pd.to_datetime(ts, utc=True).max().normalize()


def _day(x: Any) -> pd.Timestamp:
    t = pd.Timestamp(x)
    return (t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")).normalize()


def pools_needing_round2(test: pd.DataFrame, last_day: pd.Timestamp, horizon: int) -> dict[str, pd.Timestamp]:
    """{pool: ngày cuối cửa sổ nhãn} của token test có cutoff + H vượt ngày nến cuối đợt 1. Chỉ so theo ngày."""
    ends = {t.pool_address: _day(t.cutoff) + pd.Timedelta(days=horizon) for t in test.itertuples()}
    return {p: e for p, e in ends.items() if e > _day(last_day)}


def round2_coverage_gaps(test: pd.DataFrame, series: list[dict], last_day: pd.Timestamp, horizon: int) -> list[str]:
    """Pool test cần đợt 2 nhưng không có series `day` đạt: error rỗng, requested_start <= last_day + 1 ngày,
    requested_end_exclusive > cutoff + H. Trả danh sách pool không đạt (đã sắp)."""
    bad = []
    for pool, end in pools_needing_round2(test, last_day, horizon).items():
        ok = any(s.get("pool_address") == pool and s.get("timeframe") == "day" and not s.get("error")
                 and s.get("requested_start") and s.get("requested_end_exclusive")
                 and _day(s["requested_start"]) <= _day(last_day) + pd.Timedelta(days=1)
                 and _day(s["requested_end_exclusive"]) > end for s in series)
        if not ok:
            bad.append(pool)
    return sorted(bad)


def round2_candle_counts(test: pd.DataFrame, candle_ts: pd.DataFrame, last_day: pd.Timestamp, horizon: int) -> dict[str, int]:
    """Chỉ đếm: số token cần đợt 2 có / không có nến trong phần thiếu (last_day, cutoff + H]. `candle_ts` có pool_address, ts."""
    need = pools_needing_round2(test, last_day, horizon)
    by_pool = {p: g["ts"] for p, g in candle_ts.groupby("pool_address")}
    with_c = 0
    for pool, end in need.items():
        ts = by_pool.get(pool)
        if ts is not None and ((ts > _day(last_day)) & (ts <= end)).any():
            with_c += 1
    return {"tokens_need_round2": len(need), "tokens_with_round2_candles": with_c, "tokens_no_candles_in_gap": len(need) - with_c}


def label_window_counts(test: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """CHỈ ĐẾM số nến ngày trong (cutoff, cutoff + H] của token test; không tính giá trị nhãn."""
    daily = load_label_candles(["pool_address", "ts"]).drop_duplicates()
    rows = []
    for t in test.itertuples():
        cut = pd.Timestamp(t.cutoff)
        ts = daily.loc[daily["pool_address"] == t.pool_address, "ts"]
        rows.append({"chain": t.chain, "group": t.group, "n_window": int(((ts > cut) & (ts <= cut + pd.Timedelta(days=horizon))).sum()),
                     "last_candle": ts.max()})
    return pd.DataFrame(rows)


def test_rug_confirmed(test: pd.DataFrame, horizon: int, rug_cfg: dict) -> set[str]:
    """Rug pull đã xác nhận trong (cutoff, cutoff + H] cho token test (cùng hàm với run_outcome_rules.py)."""
    df = load_label_candles(["chain", "pool_address", "ts", "close", "volume_usd"])
    df = df.drop_duplicates(["chain", "pool_address", "ts"], keep="last")   # như run_lpi.load_daily
    daily = {k: g.drop(columns=["chain", "pool_address"]) for k, g in df.groupby(["chain", "pool_address"])}
    out = set()
    for t in test.itertuples():
        d = daily.get((t.chain, t.pool_address))
        if d is None:
            continue
        ev = rugpull.rug_pull_in_window(d, pd.Timestamp(t.cutoff), horizon, rug_cfg)
        if len(ev) and (ev["status"] == "confirmed").any():
            out.add(t.pool_address)
    return out


def attach_labels(df: pd.DataFrame, extra_rug: set[str], thr_cfg: dict, horizon: int) -> pd.DataFrame:
    """Gắn nhãn chính + biến thể im lặng; rug đã xác nhận = file indicator (train/val) ∪ `extra_rug` (test)."""
    cols = ["pool_address", "ts", "close"]
    candles = load_label_candles(cols)
    candles = candles[candles["pool_address"].isin(set(df["pool_address"]))]
    by_pool = {p: g for p, g in candles.groupby("pool_address")}
    rug = pd.read_csv(rm.RUG)
    confirmed = set(rug.loc[rug["confirmed"] > 0, "pool_address"]) | extra_rug
    tok = df[["chain", "pool_address", "cutoff"]].copy()
    tok["cutoff"] = pd.to_datetime(tok["cutoff"], utc=True)
    labels = lab.build_labels(tok, by_pool, confirmed, horizon, float(thr_cfg["target"]["severe_crash_min_drop"]),
                              int(thr_cfg["target"]["sensitivity_silent_days"]))
    return df.merge(labels.drop(columns=["chain"]), on="pool_address", how="left", validate="one_to_one")


# ---------------- đánh giá ----------------

def evaluate(fit: pd.DataFrame, ev: pd.DataFrame, c: pd.DataFrame, ablation: bool) -> tuple[dict[str, Any], pd.DataFrame]:
    """Fit mọi tham số trên `fit` (ngưỡng, cờ, mô hình), chấm `ev` đúng một lần. Trả (chỉ số, dự đoán từng token)."""
    thr_cfg, split_cfg = load_config("thresholds.yaml"), load_config("split.yaml")
    cfg = thr_cfg["risk_score"]
    seed = int(split_cfg["seed"])
    ks, n_boot, n_blocks = cfg["evaluation"]["precision_at_k"], cfg["evaluation"]["n_bootstrap"], cfg["evaluation"]["cv_blocks"]
    rm.check_no_label_features(cfg, thr_cfg["risk_score_v2"])
    fit, ev = fit.reset_index(drop=True).copy(), ev.reset_index(drop=True).copy()
    for d in (fit, ev):
        for ch in rm.CHAINS:
            d[f"chain_{ch}"] = (d["chain"] == ch).astype(float)
    yf, ye = fit["label"].astype(int), ev["label"].astype(int)
    y = ye.to_numpy()
    mf, flags = cfg["model_features"], cfg["flags"]
    groups_all = te.feature_groups(mf, rm.ALL_GROUPS)
    out: dict[str, Any] = {"n_fit": int(len(fit)), "pos_fit": int(yf.sum()), "n_eval": int(len(ev)), "pos_eval": int(y.sum()),
                           "methods": {}}
    scores: dict[str, np.ndarray] = {}

    naive_f = baselines.naive_flag(fit, cfg["naive_ret_gt"]).astype(float).to_numpy()
    scores["naive"] = baselines.naive_flag(ev, cfg["naive_ret_gt"]).astype(float).to_numpy()
    out["methods"]["naive"] = rm.eval_method("naive", y, scores["naive"], 0.5, ks, False, n_boot, seed, yf.to_numpy(), naive_f)
    fill = float(fit["vp_ret_total"].median())
    scores["ret_continuous"] = ev["vp_ret_total"].fillna(fill).to_numpy()
    out["methods"]["ret_continuous"] = rm.eval_method("ret_continuous", y, scores["ret_continuous"], cfg["naive_ret_gt"], ks, False,
                                                      n_boot, seed, yf.to_numpy(), fit["vp_ret_total"].fillna(fill).to_numpy())
    rs_f = rs.rule_score(fit, flags)
    high_cut = rs.choose_high_cut(rs_f, yf, cfg["high_cut_grid"])
    scores["rule_v1"] = rs.rule_score(ev, flags).to_numpy()
    out["methods"]["rule_v1"] = rm.eval_method("rule_v1", y, scores["rule_v1"], high_cut, ks, False, n_boot, seed, yf.to_numpy(), rs_f.to_numpy())

    probs: dict[str, np.ndarray] = {}
    for kind in ("lr", "gb"):
        p_f, p_e = rm.fp(kind, fit, yf, [ev], groups_all, cfg, seed)
        oof = rm.boof(kind, fit, yf, groups_all, cfg, seed, n_blocks)
        ok = ~np.isnan(oof)
        thr = te.choose_threshold(yf.to_numpy()[ok], oof[ok]) if ok.sum() and yf.to_numpy()[ok].sum() else float(yf.mean())
        scores[kind], probs[kind] = p_e, oof
        out["methods"][kind] = rm.eval_method(kind, y, p_e, thr, ks, True, n_boot, seed, yf.to_numpy(), p_f)
        out["methods"][kind]["fit_oof_pr_auc"] = te.pr_auc(yf.to_numpy()[ok], oof[ok]) if ok.sum() else None

    v2 = rm.run_v2(fit, ev, yf, ye, c, cfg, thr_cfg["risk_score_v2"], seed, ks, n_boot,
                   {k: scores[k] for k in ("naive", "ret_continuous", "rule_v1", "lr", "gb")})
    objs = v2.pop("_objs")
    v2.pop("group_c", None)
    card, cuts = objs["card"], objs["cuts"]
    scores["rule_v2"] = card.score(ev).to_numpy()
    out["methods"]["rule_v2"] = v2.pop("metrics_validation")
    out["rule_v2_details"] = v2

    pb = te.bootstrap(y, scores, {"pr_auc": te.pr_auc}, n_boot, seed)
    for ref in ("ret_continuous", "naive"):
        out[f"paired_pr_auc_vs_{ref}"] = {
            k: {"delta": te.pr_auc(y, scores[k]) - te.pr_auc(y, scores[ref]), "ci95": te.ci(pb[f"{k}/pr_auc"] - pb[f"{ref}/pr_auc"])}
            for k in METHODS if k != ref}
    mb = (ev["group"] == "B").to_numpy()
    out["group_B"] = rm.group_metrics(y[mb], {k: v[mb] for k, v in scores.items()}, n_boot, seed)
    out["by_chain_descriptive"] = {ch: rm.group_metrics(y[(ev["chain"] == ch).to_numpy()],
                                                        {k: v[(ev["chain"] == ch).to_numpy()] for k, v in scores.items()}, n_boot, seed)
                                   for ch in rm.CHAINS}
    out["by_chain_note"] = "Chỉ mô tả; không kết luận theo từng chuỗi (PLAN Mục 7, cổng 13/12)."
    yv = ev["label_silent14"].astype(int).to_numpy()
    out["label_variant_silent14"] = rm.group_metrics(yv, scores, n_boot, seed)
    out["label_variant_silent14"]["flipped_neg_to_pos"] = int(((ev["label"] == 0) & (ev["label_silent14"] == 1)).sum())
    out["naive_false_alarms"] = baselines.naive_false_alarms(baselines.naive_flag(ev, cfg["naive_ret_gt"]), ev["label"])
    out["rule_v1_high_cut_from_fit"] = high_cut
    out["levels_rule_v1"] = rm.level_counts(rs.risk_level(pd.Series(scores["rule_v1"]), cfg["medium_cut"], high_cut), ye)

    pred = ev[["chain", "token_address", "pool_address", "split", "group", "cutoff", "label", "label_min_drop",
               "label_silent14"]].copy()
    pred["naive_flag"] = scores["naive"].astype(int)
    pred["risk_score"] = scores["rule_v1"]
    pred["risk_level"] = rs.risk_level(pd.Series(scores["rule_v1"]), cfg["medium_cut"], high_cut).to_numpy()
    pred["top_reasons"] = rs.top_reasons(ev, flags).to_numpy()
    pred["risk_score_v2"] = scores["rule_v2"]
    pred["risk_level_v2"] = r2.level(card.score(ev), card.behavior_ok(ev), cuts["medium_cut"], cuts["high_cut"]).to_numpy()
    pred["top_reasons_v2"] = card.reasons(ev).to_numpy()
    for kind in ("lr", "gb"):
        pred[f"{kind}_prob"] = scores[kind]
        pred[f"{kind}_flag"] = (scores[kind] >= out["methods"][kind]["threshold"]).astype(int)

    if ablation:
        rows = []
        for kind in ("lr", "gb"):
            proxy = set(cfg["chain_proxy_cols"])
            variants = [(f"drop_{g}", te.feature_groups(mf, [x for x in rm.ALL_GROUPS if x != g])) for g in rm.ALL_GROUPS] + \
                       [(f"only_{g}", te.feature_groups(mf, [g])) for g in rm.ALL_GROUPS] + \
                       [("only_chain_dummies", {"chain": [f"chain_{ch}" for ch in rm.CHAINS]}),
                        ("full_minus_chain_proxy_cols", {g: [x for x in cols if x not in proxy] for g, cols in groups_all.items()})]
            for name, grp in variants:
                p = rm.fp(kind, fit, yf, [ev], grp, cfg, seed)[1]
                boot = te.bootstrap(y, {"full": scores[kind], "abl": p}, {"pr_auc": te.pr_auc}, n_boot, seed)
                d_ci = te.ci(boot["abl/pr_auc"] - boot["full/pr_auc"])
                rows.append({"model": kind, "variant": name, "pr_auc_test": te.pr_auc(y, p), "pr_auc_full": te.pr_auc(y, scores[kind]),
                             "delta_vs_full": te.pr_auc(y, p) - te.pr_auc(y, scores[kind]),
                             "delta_ci_lo": d_ci[0] if d_ci else None, "delta_ci_hi": d_ci[1] if d_ci else None,
                             "within_noise": bool(d_ci and d_ci[0] <= 0 <= d_ci[1])})
        out["_ablation"] = pd.DataFrame(rows)
    return out, pred


def with_labels(ab: pd.DataFrame, thr_cfg: dict, horizon: int) -> pd.DataFrame:
    lab_ab = attach_labels(ab, set(), thr_cfg, horizon)
    check = lab.label_check(lab_ab, thr_cfg["risk_score"]["label_check"])
    if not check["ok"]:
        raise SystemExit(f"Nhãn train/validation lệch cổng đã chốt: {check}")
    return lab_ab[lab_ab["label"].notna()].reset_index(drop=True)


# ---------------- hai chế độ ----------------

def check() -> None:
    thr_cfg, horizon = load_config("thresholds.yaml"), int(load_config("split.yaml")["horizon_days"])
    ab, test, c = load_frames()
    report: dict[str, Any] = {"created_at": utc_now()}
    avail = [x for x in test.columns if x.endswith("_available")]
    report["test_tokens"] = {f"{k[0]}/{k[1]}": int(n) for k, n in test.groupby(["chain", "group"]).size().items()}
    report["test_available"] = {f"{k[0]}/{k[1]}": {a: int(v) for a, v in r.items()}
                                for k, r in test.groupby(["chain", "group"])[avail].sum().iterrows()}
    win = label_window_counts(test, horizon)
    report["label_window_candles"] = {   # chỉ đếm nến, không tính nhãn
        "tokens_without_candles": int((win["n_window"] == 0).sum()),
        "tokens_lt_20_candles": int((win["n_window"] < 20).sum()),
        "median_candles": float(win["n_window"].median()),
        "latest_candle": str(win["last_candle"].max())}
    last_day = last_round1_day()
    series = json.loads(ROUND2_COVERAGE.read_text(encoding="utf-8"))["series"]
    r2 = pd.read_csv(ROUND2_DAY, usecols=["pool_address", "ts", "timeframe"])
    r2 = r2[r2["timeframe"] == "day"].assign(ts=lambda d: pd.to_datetime(d["ts"], utc=True))
    gaps = round2_coverage_gaps(test, series, last_day, horizon)
    report["round2_coverage"] = {"last_round1_day": str(last_day.date()),
                                 **round2_candle_counts(test, r2[["pool_address", "ts"]], last_day, horizon),
                                 "tokens_failing": len(gaps), "failing_pools": gaps}
    # chạy thử: validation đóng vai test, fit trên train → phải khớp metrics.json của run_model.py
    lab_ab = with_labels(ab, thr_cfg, horizon)
    tr, va = lab_ab[lab_ab["split"] == "train"], lab_ab[lab_ab["split"] == "validation"]
    dry, _ = evaluate(tr, va, c, ablation=False)
    ref = json.loads((rm.OUT / "metrics.json").read_text())
    want = {"naive": ref["methods"]["naive"]["pr_auc"], "ret_continuous": ref["methods"]["ret_continuous"]["pr_auc"],
            "rule_v1": ref["methods"]["rule"]["pr_auc"], "lr": ref["methods"]["lr"]["pr_auc"], "gb": ref["methods"]["gb"]["pr_auc"],
            "rule_v2": ref["rule_score_v2"]["metrics_validation"]["pr_auc"]}
    got = {k: dry["methods"][k]["pr_auc"] for k in METHODS}
    report["dry_run_validation_pr_auc"] = {"got": got, "metrics_json": want}
    report["dry_run_matches"] = all(abs(got[k] - want[k]) < 1e-9 for k in METHODS)
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "check.json").write_text(json.dumps(rm.clean(report), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps(rm.clean(report), ensure_ascii=False, indent=1, default=str))
    if gaps:
        raise SystemExit(f"{len(gaps)} token test cần đợt 2 nhưng coverage không đạt: không ghi freeze.json.")
    if not report["dry_run_matches"]:
        raise SystemExit("Chạy thử trên validation KHÔNG khớp metrics.json: không ghi freeze.json.")
    if LOCK.exists():
        raise SystemExit("LOCK.json đã có (test đã chạy): không ghi lại freeze.json.")
    FREEZE.write_text(json.dumps({"frozen_at": utc_now(), "files": fingerprints()}, indent=2), encoding="utf-8")
    print(f"Đạt. Đã ghi {rel(FREEZE)}. Commit freeze.json + TEST_PROTOCOL.md trước khi --run.")


def acquire_lock(after_crash: str | None) -> dict[str, Any]:
    """Tạo LOCK.json nguyên tử. Đã có lock: từ chối, trừ ca lần trước dừng vì lỗi và có --after-crash."""
    payload = {"started_at": utc_now(), "status": "started", "user": os.environ.get("USER", "?"), "attempts": []}
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        old = json.loads(LOCK.read_text())
        if old.get("status") == "completed" or RESULTS.exists():
            raise SystemExit(f"TỪ CHỐI: tập test đã chạy xong lúc {old.get('completed_at')}. Không chạy lại "
                             "(xem docs/TEST_PROTOCOL.md mục 6).")
        if not after_crash:
            raise SystemExit("TỪ CHỐI: LOCK.json có status 'started' (lần trước dừng giữa chừng). Chỉ chạy lại bằng "
                             "--after-crash \"<lý do>\" nếu lỗi là lỗi code, và ghi vào docs/LOG.md.")
        old["attempts"].append({"at": utc_now(), "after_crash_reason": after_crash})
        LOCK.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding="utf-8")
        return old
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return payload


def run(after_crash: str | None) -> None:
    if not FREEZE.exists():
        raise SystemExit("Chưa có freeze.json: chạy --check trước.")
    frozen = json.loads(FREEZE.read_text())["files"]
    now = fingerprints()
    changed = sorted(k for k in set(frozen) | set(now) if frozen.get(k) != now.get(k))
    if changed:
        raise SystemExit(f"File đã đổi sau khi đóng băng: {changed}. Không chạy.")
    lock = acquire_lock(after_crash)
    thr_cfg, split_cfg = load_config("thresholds.yaml"), load_config("split.yaml")
    horizon = int(split_cfg["horizon_days"])
    ab, test, c = load_frames()
    lab_ab = with_labels(ab, thr_cfg, horizon)
    lab_test = attach_labels(test, test_rug_confirmed(test, horizon, thr_cfg["rug_pull"]), thr_cfg, horizon)
    n_no_label = int(lab_test["label"].isna().sum())
    lab_test = lab_test[lab_test["label"].notna()].reset_index(drop=True)
    pos = int(lab_test["label"].sum())
    gate = {"criterion": "test có >= 10 ca dương (PLAN Mục 7, 13/12)", "n": int(len(lab_test)), "positives": pos,
            "passed": pos >= 10, "n_without_label": n_no_label,
            "by_chain": {ch: [int(g["label"].sum()), int(len(g))] for ch, g in lab_test.groupby("chain")}}
    print("Cổng:", json.dumps(gate, ensure_ascii=False))

    fit_primary = lab_ab[lab_ab["split"].isin(PRIMARY_FIT)]
    fit_secondary = lab_ab[lab_ab["split"].isin(SECONDARY_FIT)]
    primary, pred = evaluate(fit_primary, lab_test, c, ablation=True)
    ablation = primary.pop("_ablation")
    secondary, pred2 = evaluate(fit_secondary, lab_test, c, ablation=False)
    for kind in ("lr", "gb"):
        pred[f"{kind}_prob_fit_train_only"] = pred2[f"{kind}_prob"].to_numpy()
    metrics = {"gate_13_12": gate, "primary_fit_train_validation": primary, "secondary_fit_train_only": secondary,
               "note": "Chỉ số chính = primary (TEST_PROTOCOL.md mục 3). by_chain chỉ để mô tả."}
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "metrics.json").write_text(json.dumps(rm.clean(metrics), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    pred.to_csv(RESULTS / "predictions.csv", index=False)
    ablation.to_csv(RESULTS / "ablation.csv", index=False)
    (RESULTS / "run.json").write_text(json.dumps({
        "created_at": utc_now(), "frozen_files": frozen, "inputs": rm.INPUTS,
        "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__, "pandas": pd.__version__,
                     "numpy": np.__version__}}, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    lock.update(status="completed", completed_at=utc_now())
    LOCK.write_text(json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rm.clean({k: {m: v["pr_auc"] for m, v in metrics[k]["methods"].items()}
                               for k in ("primary_fit_train_validation", "secondary_fit_train_only")}), ensure_ascii=False, indent=1))
    print(f"Xong. Kết quả ở {rel(RESULTS)}; LOCK.json = completed.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--run", action="store_true")
    ap.add_argument("--after-crash", default=None, help="chỉ dùng khi lần --run trước dừng vì lỗi code (LOCK status started)")
    a = ap.parse_args()
    check() if a.check else run(a.after_crash)


if __name__ == "__main__":
    main()
