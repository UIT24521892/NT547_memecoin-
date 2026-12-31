"""Chạy bước risk score / mô hình trên train -> validation (docs/MODEL.md). TỪ CHỐI split test.

Làm gì: gán nhãn (PLAN 5.2), baseline ngây thơ, rule score 0-100, logistic regression, gradient boosting;
đánh giá trên validation kèm bootstrap CI; ablation theo nhóm feature (RQ3); chấm nhóm C (RQ4).
Chạy lại được khi features.csv đổi (cột thiếu tự được xử lý).

Chạy:   .venv/bin/python scripts/run_model.py
Đầu ra: data/processed/model/{predictions.csv, metrics.json, ablation.csv, group_c_scores.csv, labels.csv, run.json}
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now  # noqa: E402
from scipy.stats import fisher_exact  # noqa: E402
from memecoin.model import baselines, labels as lab, rule_score as rs, rule_score_v2 as r2, train_eval as te  # noqa: E402

FEATURES = ROOT / "data/processed/features/features.csv"
SCREEN = ROOT / "data/interim/task2/screening"
RUG = ROOT / "data/interim/indicators/rug_pull/tokens.csv"
OUT = ROOT / "data/processed/model"
CHAINS = ("ethereum", "base", "solana")
ALL_GROUPS = ["vp", "tg", "hc", "lq", "cr"]
INPUTS: dict[str, dict[str, Any]] = {}


def pinned(path: Path, **kwargs: Any) -> pd.DataFrame:
    """Đọc CSV từ một ảnh chụp byte và ghi SHA-256 vào INPUTS."""
    import io
    raw = path.read_bytes()
    INPUTS[str(path.relative_to(ROOT))] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    return pd.read_csv(io.BytesIO(raw), **kwargs)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(obj: Any) -> Any:
    """NaN -> None để JSON hợp lệ."""
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return None if math.isnan(float(obj)) else float(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    return obj


def load_labels(feat: pd.DataFrame, horizon: int, severe: float, silent_days: int | None = None) -> pd.DataFrame:
    cols = ["pool_address", "ts", "close"]
    candles = pd.concat([pinned(SCREEN / n / "ohlcv_day.csv", usecols=cols) for n in (*CHAINS, "group_c")])
    candles = candles[candles["pool_address"].isin(set(feat["pool_address"]))]
    candles["ts"] = pd.to_datetime(candles["ts"], utc=True)
    by_pool = {p: g for p, g in candles.groupby("pool_address")}
    rug = pinned(RUG)
    confirmed = set(rug.loc[rug["confirmed"] > 0, "pool_address"])
    tokens = feat[["chain", "pool_address", "cutoff"]].copy()
    tokens["cutoff"] = pd.to_datetime(tokens["cutoff"], utc=True)
    return lab.build_labels(tokens, by_pool, confirmed, horizon, severe, silent_days)


def fp(kind: str, train: pd.DataFrame, y: pd.Series, others: list[pd.DataFrame], groups: dict[str, list[str]],
       cfg: dict, seed: int) -> list[np.ndarray]:
    """fit_predict; với GB lấy trung bình xác suất qua các seed cố định trong config (không chọn seed)."""
    if kind != "gb":
        return te.fit_predict(kind, train, y, others, groups, cfg, seed)
    runs = [te.fit_predict("gb", train, y, others, groups, cfg, int(sd)) for sd in cfg["gb_seeds"]]
    return [np.mean([r[i] for r in runs], axis=0) for i in range(len(runs[0]))]


def boof(kind: str, train: pd.DataFrame, y: pd.Series, groups: dict[str, list[str]], cfg: dict, seed: int,
         n_blocks: int) -> np.ndarray:
    if kind != "gb":
        return te.blocked_oof(kind, train, y, groups, cfg, seed, n_blocks)
    return np.mean([te.blocked_oof("gb", train, y, groups, cfg, int(sd), n_blocks) for sd in cfg["gb_seeds"]], axis=0)


def check_no_label_features(cfg: dict, cfg2: dict) -> None:
    """Chốt chặn rò rỉ: không cột nhãn nào được nằm trong feature/cờ; mọi feature có tiền tố nhóm hợp lệ."""
    names = [c for cols in cfg["model_features"].values() for c in cols] + [f["feature"] for f in cfg["flags"]] \
        + [f["feature"] for f in cfg2["candidates"]] + ["vp_ret_total"]
    bad = [n for n in names if n.startswith("label") or not n.startswith(("vp_", "tg_", "hc_", "lq_", "cr_"))]
    if bad:
        raise SystemExit(f"Feature không hợp lệ (nhãn hoặc sai tiền tố): {bad}")


def group_metrics(y: np.ndarray, scores: dict[str, np.ndarray], n_boot: int, seed: int, min_pos: int = 3) -> dict[str, Any]:
    """PR-AUC (kèm CI) trên một nhóm con; ít hơn min_pos ca dương thì ghi "không đánh giá được"."""
    out: dict[str, Any] = {"n": int(len(y)), "pos": int(y.sum()), "base_rate": float(y.mean()) if len(y) else None}
    if y.sum() < min_pos:
        out["note"] = f"không đánh giá được: < {min_pos} ca dương"
        return out
    boot = te.bootstrap(y, scores, {"pr_auc": te.pr_auc}, n_boot, seed)
    out["pr_auc"] = {k: {"value": te.pr_auc(y, v), "ci95": te.ci(boot[f"{k}/pr_auc"])} for k, v in scores.items()}
    return out


def eval_method(name: str, y_val: np.ndarray, s_val: np.ndarray, thr: float, ks: list[int], prob: bool,
                n_boot: int, seed: int, y_tr: np.ndarray, s_tr: np.ndarray) -> dict[str, Any]:
    """Chỉ số validation + CI bootstrap; train: chỉ số trên điểm truyền vào (in-sample hoặc OOF)."""
    m = te.point_metrics(y_val, s_val, thr, ks, prob)
    fns = {"pr_auc": te.pr_auc, **{f"p@{k}": (lambda y, s, k=k: te.precision_at_k(y, s, k)) for k in ks}}
    boot = te.bootstrap(y_val, {name: s_val}, fns, n_boot, seed)
    m["ci95"] = {f: te.ci(boot[f"{name}/{f}"]) for f in fns}
    pred = (s_val >= thr).astype(float)
    rec = lambda y, s: float(((s == 1) & (y == 1)).sum() / y.sum()) if y.sum() else float("nan")
    prec = lambda y, s: float(((s == 1) & (y == 1)).sum() / (s == 1).sum()) if (s == 1).any() else float("nan")
    b2 = te.bootstrap(y_val, {name: pred}, {"recall": rec, "precision": prec}, n_boot, seed)
    m["ci95"]["recall"], m["ci95"]["precision"] = te.ci(b2[f"{name}/recall"]), te.ci(b2[f"{name}/precision"])
    m["train_pr_auc"] = te.pr_auc(y_tr, s_tr)
    return m


def run_v2(tr: pd.DataFrame, va: pd.DataFrame, ytr: pd.Series, yva: pd.Series, c: pd.DataFrame, cfg1: dict,
           cfg2: dict, seed: int, ks: list[int], n_boot: int, sc_other: dict[str, np.ndarray]) -> dict[str, Any]:
    """Rule score bản 2: chọn cờ/hệ số/ngưỡng CHỈ trên train; validation chỉ để đánh giá, không dùng để chọn gì (docs/MODEL.md)."""
    cands = cfg2["candidates"]
    card = r2.fit_scorecard(tr, ytr, cands, cfg2, seed)
    s_oof, b_oof = r2.oof_scores(tr, ytr, cands, cfg2, seed)
    ok = ~np.isnan(s_oof)
    cuts = r2.choose_cuts(s_oof[ok], b_oof[ok], ytr.to_numpy()[ok], cfg2["cut_grid"], cfg2["medium_fbeta"], cfg2["high_fbeta"])
    s_tr, s_va = card.score(tr), card.score(va)
    b_tr, b_va = card.behavior_ok(tr), card.behavior_ok(va)
    hi, me = cuts["high_cut"], cuts["medium_cut"]
    y, pred_hi = yva.to_numpy(), ((s_va >= hi) & b_va).to_numpy().astype(float)
    m = eval_method("v2", y, s_va.to_numpy(), hi, ks, False, n_boot, seed, ytr.to_numpy(), s_tr.to_numpy())
    mb = eval_method("v2bin", y, pred_hi, 0.5, ks, False, n_boot, seed, ytr.to_numpy(), s_tr.to_numpy())
    for k in ("confusion", "recall", "precision"):   # chỉ số ngưỡng tính trên mức "cao" (có ràng buộc cờ hành vi)
        m[k] = mb[k]
    m["ci95"]["recall"], m["ci95"]["precision"] = mb["ci95"]["recall"], mb["ci95"]["precision"]
    m["threshold"] = hi
    n_pred = int(pred_hi.sum())
    m["n_flagged_high"] = n_pred
    if n_pred < 5:   # n quá nhỏ: CI precision vô nghĩa
        m["ci95"]["precision"] = None
        m["ci95_precision_note"] = f"không ghi CI: chỉ {n_pred} token mức cao (< 5)"
    sc = {"v2": s_va.to_numpy(), **sc_other}
    pb = te.bootstrap(y, sc, {"pr_auc": te.pr_auc}, n_boot, seed)
    paired = {k: {"delta": te.pr_auc(y, sc["v2"]) - te.pr_auc(y, sc[k]), "ci95": te.ci(pb["v2/pr_auc"] - pb[f"{k}/pr_auc"])}
              for k in sc_other}
    out: dict[str, Any] = {
        "cuts_from_train_oof": cuts, "metrics_validation": m, "paired_pr_auc_v2_minus": paired,
        "oof_train_pr_auc": te.pr_auc(ytr.to_numpy()[ok], s_oof[ok]) if ok.sum() else None,
        "train_in_sample_pr_auc": te.pr_auc(ytr.to_numpy(), s_tr.to_numpy()),
        "levels_validation": level_counts(r2.level(s_va, b_va, me, hi), yva),
        "levels_train": level_counts(r2.level(s_tr, b_tr, me, hi), ytr),
        "n_high_blocked_no_behavior_validation": int(((s_va >= hi) & ~b_va).sum()),
        "flags_selected": [{k: f[k] for k in ("id", "kind", "group", "feature", "op", "value", "n_flagged_train",
                                              "n_pos_flagged_train", "lift", "coef", "points")} for f in card.flags],
        "flags_flag_rates_validation": {f["id"]: int(rs.flag_matrix(va, [f])[f["id"]].sum()) for f in card.flags}}
    stats = r2.flag_stats(tr, ytr, cands, cfg2)
    # nhóm C: chỉ chấm nếu mọi cờ đã chọn thuộc vp/tg; nếu không, fit lại bản vp+tg (chỉ trên train) và nói rõ
    c_info: dict[str, Any] = {"n": int(len(c))}
    vt = [x for x in cands if x["group"] in ("vp", "tg")]
    full_ok = bool(card.flags) and all(f["group"] in ("vp", "tg") for f in card.flags)
    c_info["full_card_scorable"] = full_ok
    if full_ok:
        c_card, c_cuts, c_cands = card, cuts, cands
    else:
        c_cands = vt
        c_card = r2.fit_scorecard(tr, ytr, vt, cfg2, seed)
        so, bo = r2.oof_scores(tr, ytr, vt, cfg2, seed)
        ok2 = ~np.isnan(so)
        c_cuts = r2.choose_cuts(so[ok2], bo[ok2], ytr.to_numpy()[ok2], cfg2["cut_grid"], cfg2["medium_fbeta"], cfg2["high_fbeta"])
        c_info["note"] = ("Bảng điểm đầy đủ cần cờ holder/liquidity/creator mà nhóm C không có: KHÔNG CHẤM ĐƯỢC. "
                          "Số dưới đây là bản vp+tg riêng, chọn cờ chỉ trên train A+B.")
        c_info["vptg_flags"] = [{k: f[k] for k in ("id", "kind", "n_flagged_train", "n_pos_flagged_train", "lift", "coef", "points")}
                                for f in c_card.flags]
        c_info["vptg_cuts"] = c_cuts
    cs = c_card.score(c)
    c_lvl = r2.level(cs, c_card.behavior_ok(c), c_cuts["medium_cut"], c_cuts["high_cut"])
    c_info["scored_with"] = "full" if full_ok else "vp+tg"
    c_info["levels"] = c_lvl.value_counts().to_dict()
    c_info["high"] = int((c_lvl == "cao").sum())
    va_lvl = r2.level(c_card.score(va), c_card.behavior_ok(va), c_cuts["medium_cut"], c_cuts["high_cut"])
    c_info["reference_AB_validation_high"] = int((va_lvl == "cao").sum())
    out["group_c"] = c_info
    out["_objs"] = {"s_oof": s_oof, "card": card, "cuts": cuts, "stats": stats, "c_score": cs, "c_level": c_lvl,
                    "c_reasons": c_card.reasons(c), "c_card": c_card}
    return out


def level_counts(lvl: pd.Series, y: pd.Series) -> dict[str, Any]:
    return {k: {"n": int((lvl == k).sum()), "pos": int(y[lvl == k].sum())} for k in ("thấp", "trung bình", "cao")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits", nargs="+", default=list(te.ALLOWED_SPLITS))
    parser.add_argument("--skip-label-check", action="store_true", help="Chỉ để gỡ lỗi; mặc định dừng nếu lệch thresholds.yaml model.label_check")
    args = parser.parse_args()
    te.require_no_test(args.splits)

    thr_cfg, split_cfg = load_config("thresholds.yaml"), load_config("split.yaml")
    cfg = thr_cfg["risk_score"]
    seed, horizon = int(split_cfg["seed"]), int(split_cfg["horizon_days"])
    ks, n_boot, n_blocks = cfg["evaluation"]["precision_at_k"], cfg["evaluation"]["n_bootstrap"], cfg["evaluation"]["cv_blocks"]

    feat = pinned(FEATURES, low_memory=False)
    te.require_no_test(feat["split"].unique())
    feat = feat.reset_index(drop=True)
    silent_days = int(thr_cfg["target"]["sensitivity_silent_days"])
    labels = load_labels(feat, horizon, float(thr_cfg["target"]["severe_crash_min_drop"]), silent_days)
    feat = feat.merge(labels.drop(columns=["chain"]), on="pool_address", how="left", validate="one_to_one")

    ab = feat[feat["group"].isin(["A", "B"])].reset_index(drop=True)
    check = lab.label_check(ab, cfg["label_check"])
    print("Kiểm tra nhãn (label_check):", "KHỚP" if check["ok"] else "LỆCH", json.dumps(check["actual"]))
    if not check["ok"] and not args.skip_label_check:
        raise SystemExit(f"Nhãn tính lại lệch cổng đã chốt.\nThực tế: {check['actual']}\nMong đợi: {check['expected']}")
    n_no_label = int(ab["label"].isna().sum())
    ab = ab[ab["label"].notna()].reset_index(drop=True)
    tr, va = ab[ab["split"] == "train"].reset_index(drop=True), ab[ab["split"] == "validation"].reset_index(drop=True)
    ytr, yva = tr["label"].astype(int), va["label"].astype(int)
    mf = cfg["model_features"]
    check_no_label_features(cfg, thr_cfg["risk_score_v2"])
    for d in (tr, va):
        for ch in CHAINS:
            d[f"chain_{ch}"] = (d["chain"] == ch).astype(float)
    metrics: dict[str, Any] = {
        "label_check": check, "n_ab_without_label": n_no_label,
        "counts": {s: {"n": int((ab.split == s).sum()), "pos": int(ab.loc[ab.split == s, "label"].sum())} for s in args.splits},
        "validation_by_chain": {c: {"n": int((g.chain == c).sum()), "pos": int(g["label"].sum())}
                                 for c, g in va.groupby("chain") for c in [c]},
        "methods": {}, "cv_train": {},
    }

    # --- baseline ngây thơ ---
    naive_tr, naive_va = baselines.naive_flag(tr, cfg["naive_ret_gt"]).astype(float), baselines.naive_flag(va, cfg["naive_ret_gt"]).astype(float)
    metrics["methods"]["naive"] = eval_method("naive", yva.to_numpy(), naive_va.to_numpy(), 0.5, ks, False, n_boot, seed,
                                              ytr.to_numpy(), naive_tr.to_numpy())
    ret_fill = float(tr["vp_ret_total"].median())
    ret_tr, ret_va = tr["vp_ret_total"].fillna(ret_fill), va["vp_ret_total"].fillna(ret_fill)
    metrics["methods"]["ret_continuous"] = eval_method("ret_continuous", yva.to_numpy(), ret_va.to_numpy(), cfg["naive_ret_gt"], ks,
                                                       False, n_boot, seed, ytr.to_numpy(), ret_tr.to_numpy())
    metrics["naive_false_alarms"] = {
        s: baselines.naive_false_alarms(baselines.naive_flag(d, cfg["naive_ret_gt"]), d["label"])
        for s, d in {"train": tr, "validation": va, "train+validation": ab}.items()}
    metrics["naive_false_alarms"]["by_group"] = {
        g: baselines.naive_false_alarms(baselines.naive_flag(d, cfg["naive_ret_gt"]), d["label"]) for g, d in ab.groupby("group")}

    # --- rule score ---
    flags = cfg["flags"]
    rs_tr, rs_va = rs.rule_score(tr, flags), rs.rule_score(va, flags)
    high_cut = rs.choose_high_cut(rs_tr, ytr, cfg["high_cut_grid"])
    metrics["methods"]["rule"] = eval_method("rule", yva.to_numpy(), rs_va.to_numpy(), high_cut, ks, False, n_boot, seed,
                                             ytr.to_numpy(), rs_tr.to_numpy())
    def fisher_p(f: dict) -> float:
        on = rs.flag_matrix(tr, [f])[f["id"]].to_numpy()
        yy = ytr.to_numpy()
        return float(fisher_exact([[int(yy[on].sum()), int((1 - yy[on]).sum())],
                                   [int(yy[~on].sum()), int((1 - yy[~on]).sum())]])[1])
    metrics["flag_fisher_p_train"] = {f["id"]: fisher_p(f) for f in flags}   # hai phía, không hiệu chỉnh đa phép thử
    metrics["rule_levels"] = {"medium_cut": cfg["medium_cut"], "high_cut_chosen_on_train": high_cut,
                              "flag_rates_train": {f["id"]: int(rs.flag_matrix(tr, [f])[f["id"]].sum()) for f in flags},
                              "flag_rates_validation": {f["id"]: int(rs.flag_matrix(va, [f])[f["id"]].sum()) for f in flags}}

    # --- LR / GB (đủ 5 nhóm) ---
    groups_all = te.feature_groups(mf, ALL_GROUPS)
    probs: dict[str, dict[str, np.ndarray]] = {}
    for kind in ("lr", "gb"):
        p_tr, p_va = fp(kind, tr, ytr, [va], groups_all, cfg, seed)
        oof = boof(kind, tr, ytr, groups_all, cfg, seed, n_blocks)
        ok = ~np.isnan(oof)
        thr = te.choose_threshold(ytr.to_numpy()[ok], oof[ok]) if ok.sum() and ytr.to_numpy()[ok].sum() else float(ytr.mean())
        probs[kind] = {"train": p_tr, "val": p_va, "oof": oof}
        metrics["methods"][kind] = eval_method(kind, yva.to_numpy(), p_va, thr, ks, True, n_boot, seed, ytr.to_numpy(), p_tr)
        blocks = te.cutoff_blocks(tr["cutoff"], n_blocks)
        metrics["cv_train"][kind] = {
            "pooled_oof_pr_auc": te.pr_auc(ytr.to_numpy()[ok], oof[ok]) if ok.sum() else None,
            "per_block": [{"block": b, "n": int((blocks == b).sum()), "pos": int(ytr.to_numpy()[blocks == b].sum()),
                           "pr_auc": te.pr_auc(ytr.to_numpy()[blocks == b], oof[blocks == b])
                           if ytr.to_numpy()[blocks == b].sum() and not np.isnan(oof[blocks == b]).any() else None}
                          for b in range(n_blocks)],
            "threshold_from_oof": thr,
            "note": "Cửa sổ nhãn 30 ngày dài hơn khoảng cutoff của train (35 ngày): các khối không tách sạch về thời gian."}
    per_seed = [te.pr_auc(yva.to_numpy(), te.fit_predict("gb", tr, ytr, [va], groups_all, cfg, int(sd))[1]) for sd in cfg["gb_seeds"]]
    metrics["gb_seed_pr_auc_validation"] = {"seeds": [int(x) for x in cfg["gb_seeds"]], "values": per_seed,
                                            "median": float(np.median(per_seed)), "min": float(min(per_seed)),
                                            "max": float(max(per_seed)),
                                            "note": "metrics.methods.gb dùng xác suất trung bình của 20 seed"}
    # CV cho rule (không fit): PR-AUC theo khối để so sánh cùng khuôn
    metrics["cv_train"]["rule_in_train"] = {"pr_auc": te.pr_auc(ytr.to_numpy(), rs_tr.to_numpy())}
    metrics["cv_train"]["baseline_prevalence_train"] = float(ytr.mean())
    metrics["cv_train"]["baseline_prevalence_validation"] = float(yva.mean())

    metrics["lr_top_coefficients_train"] = te.lr_coefficients(tr, ytr, groups_all, cfg, seed)
    # So sánh cặp (bootstrap chung): hiệu PR-AUC của từng cách so với baseline ngây thơ trên validation
    sc = {"naive": naive_va.to_numpy(), "ret_continuous": ret_va.to_numpy(), "rule": rs_va.to_numpy(),
          "lr": probs["lr"]["val"], "gb": probs["gb"]["val"]}
    pb = te.bootstrap(yva.to_numpy(), sc, {"pr_auc": te.pr_auc}, n_boot, seed)
    metrics["paired_pr_auc_vs_ret_continuous"] = {
        k: {"delta": te.pr_auc(yva.to_numpy(), sc[k]) - te.pr_auc(yva.to_numpy(), sc["ret_continuous"]),
            "ci95": te.ci(pb[f"{k}/pr_auc"] - pb["ret_continuous/pr_auc"])} for k in ("naive", "rule", "lr", "gb")}
    metrics["paired_pr_auc_vs_naive"] = {
        k: {"delta": te.pr_auc(yva.to_numpy(), sc[k]) - te.pr_auc(yva.to_numpy(), sc["naive"]),
            "ci95": te.ci(pb[f"{k}/pr_auc"] - pb["naive/pr_auc"])} for k in ("rule", "lr", "gb")}

    # --- rule score bản 2 (scorecard): chọn trên train, validation không dùng để chọn ---
    c_all = feat[feat["group"] == "C"].reset_index(drop=True)
    v2 = run_v2(tr, va, ytr, yva, c_all, cfg, thr_cfg["risk_score_v2"], seed, ks, n_boot,
                {"naive": naive_va.to_numpy(), "ret_continuous": ret_va.to_numpy(),
                                     "rule_v1": rs_va.to_numpy(), "lr": probs["lr"]["val"], "gb": probs["gb"]["val"]})
    objs = v2.pop("_objs")
    metrics["rule_score_v2"] = v2

    # --- chỉ số riêng nhóm B (review F5: vp_ret_total gần như là tiêu chí nhóm A) ---
    sv = {"naive": naive_va.to_numpy(), "ret_continuous": ret_va.to_numpy(), "rule_v1": rs_va.to_numpy(),
          "rule_v2": objs["card"].score(va).to_numpy(), "lr": probs["lr"]["val"], "gb": probs["gb"]["val"]}
    st_ = {"naive": naive_tr.to_numpy(), "ret_continuous": ret_tr.to_numpy(), "rule_v1": rs_tr.to_numpy(),
           "rule_v2": objs["s_oof"], "lr": probs["lr"]["oof"], "gb": probs["gb"]["oof"]}
    mb_v, mb_t = (va["group"] == "B").to_numpy(), (tr["group"] == "B").to_numpy()
    metrics["group_B"] = {
        "validation": group_metrics(yva.to_numpy()[mb_v], {k: v[mb_v] for k, v in sv.items()}, n_boot, seed),
        "train_oof": group_metrics(ytr.to_numpy()[mb_t], {k: v[mb_t] for k, v in st_.items()}, n_boot, seed),
        "note": "train: LR/GB/rule v2 dùng điểm out-of-fold; naive, ret_continuous, rule v1 không có tham số fit"}

    # --- độ nhạy nhãn: im lặng >= N ngày (target chính KHÔNG đổi; mô hình giữ fit trên nhãn chính) ---
    ytr_s, yva_s = tr["label_silent14"].astype(int), va["label_silent14"].astype(int)
    def flips(d: pd.DataFrame) -> dict[str, Any]:
        f = d[(d["label"] == 0) & (d["label_silent14"] == 1)]
        return {"n": int(len(d)), "pos_main": int(d["label"].sum()), "pos_variant": int(d["label_silent14"].sum()),
                "flipped_neg_to_pos": int(len(f)),
                "rate_main": float(d["label"].mean()), "rate_variant": float(d["label_silent14"].mean())}
    sens: dict[str, Any] = {"silent_days": silent_days,
                            "by_split": {"train": flips(tr), "validation": flips(va), "A+B": flips(ab)},
                            "by_chain": {c: flips(g) for c, g in ab.groupby("chain")},
                            "by_group": {c: flips(g) for c, g in ab.groupby("group")},
                            "by_split_chain": {f"{sp}/{c}": flips(g) for (sp, c), g in ab.groupby(["split", "chain"])},
                            "silent_ge_7_negatives": int(((ab["label"] == 0) & (ab["label_silent_gap_days"] >= 7)).sum()),
                            "silent_ge_21_negatives": int(((ab["label"] == 0) & (ab["label_silent_gap_days"] >= 21)).sum())}
    sens["validation_scored_by_variant"] = group_metrics(yva_s.to_numpy(), sv, n_boot, seed)
    sens["validation_scored_by_main"] = {k: te.pr_auc(yva.to_numpy(), v) for k, v in sv.items()}
    p_lr_s = fp("lr", tr, ytr_s, [va], groups_all, cfg, seed)[1]
    p_gb_s = fp("gb", tr, ytr_s, [va], groups_all, cfg, seed)[1]
    sens["refit_on_variant_train"] = {
        "lr_pr_auc_val_variant_label": te.pr_auc(yva_s.to_numpy(), p_lr_s),
        "gb_pr_auc_val_variant_label": te.pr_auc(yva_s.to_numpy(), p_gb_s),
        "lr_pr_auc_val_main_label": te.pr_auc(yva.to_numpy(), p_lr_s),
        "note": "fit trên nhãn biến thể của train; ngưỡng/CV không chạy lại"}
    metrics["label_sensitivity_silent"] = sens
    flip_rows = ab[(ab["label"] == 0) & (ab["label_silent14"] == 1)]
    flip_out = flip_rows[["chain", "token_address", "pool_address", "split", "group", "cutoff", "label_silent_gap_days",
                          "label_last_close_over_cutoff", "label_n_candles", "label_min_drop"]].rename(
        columns={"label_silent_gap_days": "silent_gap_days", "label_last_close_over_cutoff": "last_close_over_cutoff_close"})

    # --- ablation (RQ3) ---
    rows = []
    for kind in ("lr", "gb"):
        full = probs[kind]["val"]
        chain_cols = [f"chain_{ch}" for ch in CHAINS]
        proxy = set(cfg["chain_proxy_cols"])
        variants = [(f"drop_{g}", te.feature_groups(mf, [x for x in ALL_GROUPS if x != g])) for g in ALL_GROUPS] + \
                   [(f"only_{g}", te.feature_groups(mf, [g])) for g in ALL_GROUPS] + \
                   [("only_chain_dummies", {"chain": chain_cols}),
                    ("full_minus_chain_proxy_cols", {g: [c for c in cols if c not in proxy] for g, cols in groups_all.items()})]
        for label, grp in variants:
            p = fp(kind, tr, ytr, [va], grp, cfg, seed)[1]
            boot = te.bootstrap(yva.to_numpy(), {"full": full, "abl": p}, {"pr_auc": te.pr_auc}, n_boot, seed)
            delta = boot["abl/pr_auc"] - boot["full/pr_auc"]
            d_ci = te.ci(delta)
            rows.append({"model": kind, "variant": label, "pr_auc_val": te.pr_auc(yva.to_numpy(), p),
                         "pr_auc_full": te.pr_auc(yva.to_numpy(), full),
                         "delta_vs_full": te.pr_auc(yva.to_numpy(), p) - te.pr_auc(yva.to_numpy(), full),
                         "delta_ci_lo": d_ci[0], "delta_ci_hi": d_ci[1],
                         "within_noise": bool(d_ci[0] <= 0 <= d_ci[1])})
    ablation = pd.DataFrame(rows)

    # --- nhóm C (RQ4): chỉ vp + tg, mô hình vp+tg train trên A+B ---
    vt = ["vp", "tg"]
    g_vt = te.feature_groups(mf, vt)
    flags_vt = [f for f in flags if f["group"] in vt]
    rs_vt_tr = rs.rule_score(tr, flags, vt)
    cut_vt = rs.choose_high_cut(rs_vt_tr, ytr, cfg["high_cut_grid"])
    c = feat[feat["group"] == "C"].reset_index(drop=True)
    cscores = c[["chain", "token_address", "pool_address", "split", "cutoff", "label_min_drop", "label"]].copy()
    cscores["naive_flag"] = baselines.naive_flag(c, cfg["naive_ret_gt"]).astype(int)
    cscores["rule_vptg_score"] = rs.rule_score(c, flags, vt).to_numpy()
    cscores["rule_vptg_level"] = rs.risk_level(cscores["rule_vptg_score"], cfg["medium_cut"], cut_vt).to_numpy()
    cscores["rule_vptg_reasons"] = rs.top_reasons(c, flags, vt).to_numpy()
    cscores["rule_full_score"] = rs.rule_score(c, flags).to_numpy()
    summary_c: dict[str, Any] = {"n": int(len(c)), "n_with_label": int(c["label"].notna().sum()),
                                 "labelled_positive": int(c["label"].sum()), "rule_vptg_high_cut": cut_vt}
    summary_c["naive_flagged"] = int(cscores["naive_flag"].sum())
    summary_c["rule_vptg_high"] = int((cscores["rule_vptg_level"] == "cao").sum())
    ab_ref: dict[str, Any] = {
        "naive_flagged_validation": int(naive_va.sum()), "n_validation": int(len(va)),
        "rule_vptg_high_validation": int((rs.rule_score(va, flags, vt) >= cut_vt).sum())}
    for kind in ("lr", "gb"):
        oof = boof(kind, tr, ytr, g_vt, cfg, seed, n_blocks)
        ok = ~np.isnan(oof)
        thr = te.choose_threshold(ytr.to_numpy()[ok], oof[ok]) if ok.sum() and ytr.to_numpy()[ok].sum() else float(ytr.mean())
        p_tr, p_va, p_c = fp(kind, tr, ytr, [va, c], g_vt, cfg, seed)
        cscores[f"{kind}_vptg_prob"] = p_c
        cscores[f"{kind}_vptg_flag"] = (p_c >= thr).astype(int)
        summary_c[f"{kind}_vptg_threshold"] = thr
        summary_c[f"{kind}_vptg_high"] = int((p_c >= thr).sum())
        ab_ref[f"{kind}_vptg_high_validation"] = int((p_va >= thr).sum())
        ab_ref[f"{kind}_vptg_pr_auc_validation"] = te.pr_auc(yva.to_numpy(), p_va)
    ab_ref["rule_vptg_pr_auc_validation"] = te.pr_auc(yva.to_numpy(), rs.rule_score(va, flags, vt).to_numpy())
    metrics["group_c"] = {"summary": summary_c, "reference_AB_validation": ab_ref,
                          "note": "C không dùng để train và không vào chỉ số chính; C chỉ có nhóm vp + tg."}

    # --- predictions A+B ---
    pred = ab[["chain", "token_address", "pool_address", "split", "group", "cutoff", "label", "label_min_drop"]].copy()
    pred["naive_flag"] = baselines.naive_flag(ab, cfg["naive_ret_gt"]).astype(int)
    pred["risk_score"] = rs.rule_score(ab, flags).to_numpy()
    pred["risk_level"] = rs.risk_level(pred["risk_score"], cfg["medium_cut"], high_cut).to_numpy()
    pred["top_reasons"] = rs.top_reasons(ab, flags).to_numpy()
    card, vcuts = objs["card"], objs["cuts"]
    pred["risk_score_v2"] = card.score(ab).to_numpy()
    pred["risk_level_v2"] = r2.level(pred["risk_score_v2"], card.behavior_ok(ab), vcuts["medium_cut"], vcuts["high_cut"]).to_numpy()
    pred["top_reasons_v2"] = card.reasons(ab).to_numpy()
    cscores["risk_score_v2"] = objs["c_score"].to_numpy()
    cscores["risk_level_v2"] = objs["c_level"].to_numpy()
    cscores["top_reasons_v2"] = objs["c_reasons"].to_numpy()
    cscores["risk_v2_scored_with"] = v2["group_c"]["scored_with"]
    stats = objs["stats"]
    stats["selected"] = stats["id"].isin([f["id"] for f in card.flags])
    pts = {f["id"]: (f["coef"], f["points"]) for f in card.flags}
    stats["coef"] = stats["id"].map(lambda i: pts.get(i, (np.nan, np.nan))[0])
    stats["points"] = stats["id"].map(lambda i: pts.get(i, (np.nan, np.nan))[1])
    for kind in ("lr", "gb"):
        pred[f"{kind}_prob"] = np.where(ab["split"] == "train", 0.0, 0.0)
        pred.loc[pred["split"] == "train", f"{kind}_prob"] = probs[kind]["train"]
        pred.loc[pred["split"] == "validation", f"{kind}_prob"] = probs[kind]["val"]
        pred[f"{kind}_prob_is_in_sample"] = (pred["split"] == "train").astype(int)
        pred[f"{kind}_oof_prob"] = np.nan
        pred.loc[pred["split"] == "train", f"{kind}_oof_prob"] = probs[kind]["oof"]
        pred[f"{kind}_flag"] = (pred[f"{kind}_prob"] >= metrics["methods"][kind]["threshold"]).astype(int)

    if sha(FEATURES) != INPUTS[str(FEATURES.relative_to(ROOT))]["sha256"]:
        raise SystemExit("features.csv đổi trong lúc chạy: không ghi kết quả, hãy chạy lại.")
    OUT.mkdir(parents=True, exist_ok=True)
    stats.to_csv(OUT / "rule_v2_flags.csv", index=False)
    flip_out.to_csv(OUT / "label_silent14_flips.csv", index=False)
    pred.to_csv(OUT / "predictions.csv", index=False)
    ablation.to_csv(OUT / "ablation.csv", index=False)
    cscores.to_csv(OUT / "group_c_scores.csv", index=False)
    feat[["chain", "token_address", "pool_address", "split", "group", "cutoff", "label_min_drop", "label_n_candles",
          "label_rug_confirmed", "label", "label_silent_gap_days", "label_silent14",
          "label_last_close_over_cutoff"]].to_csv(OUT / "labels.csv", index=False)
    (OUT / "metrics.json").write_text(json.dumps(clean(metrics), ensure_ascii=False, indent=2), encoding="utf-8")
    run = {"created_at": utc_now(), "splits": args.splits, "seed": seed, "horizon_days": horizon,
           "n_bootstrap": n_boot, "inputs": INPUTS,
           "configs": {n: sha(ROOT / "configs" / n) for n in ("thresholds.yaml", "split.yaml")},
           "risk_score_config": cfg, "risk_score_v2_config": thr_cfg["risk_score_v2"], "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__,
                                                  "pandas": pd.__version__, "numpy": np.__version__},
           "label_check_ok": check["ok"]}
    (OUT / "run.json").write_text(json.dumps(clean(run), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps(clean({k: metrics["methods"][k] for k in metrics["methods"]}), ensure_ascii=False, indent=1)[:3000])
    print(json.dumps(clean(metrics["rule_score_v2"]), ensure_ascii=False, indent=1)[:9000])


if __name__ == "__main__":
    main()
