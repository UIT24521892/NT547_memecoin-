"""Rule score bản 2 (scorecard): cờ nhị phân chọn bằng lift trên TRAIN, điểm nguyên từ logistic regression L2.

Không dùng validation/test ở bất kỳ bước chọn nào: mọi hàm chỉ nhận train (hoặc một bảng cần chấm điểm).
Cờ `behavior` = bằng chứng hành vi từ ví/pool/giao dịch (KHÔNG gồm dấu hiệu chỉ từ nến OHLCV); `price_pattern` = dấu hiệu từ nến OHLCV; `price` = chỉ bối cảnh giá; `protective` = trạng thái
được phép có trọng số âm. Token chỉ được xếp "cao" nếu có >= 1 cờ hành vi đang bật với điểm dương.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from memecoin.model import rule_score as rs
from memecoin.model import train_eval as te


def shrunk_lift(pos: int, n: int, base: float, k: float) -> float:
    """Lift = tỷ lệ sụp khi có cờ / tỷ lệ nền, tỷ lệ co về nền với sức mạnh k (tránh 0 hoặc vô cực)."""
    if base <= 0:
        return math.nan
    return ((pos + base * k) / (n + k)) / base


def flag_stats(train: pd.DataFrame, y: pd.Series, cands: list[dict[str, Any]], cfg: dict) -> pd.DataFrame:
    """Thống kê từng cờ ứng viên trên train: số token mang cờ, ca dương, lift, tính nhất quán, có đạt không."""
    if float(cfg["lift_prior_strength"]) <= 0:
        raise ValueError("lift_prior_strength phải > 0 (lift co về nền; 0 làm log(0) khi nửa train không có ca dương)")
    y = y.astype(int).reset_index(drop=True)
    train = train.reset_index(drop=True)
    mat = rs.flag_matrix(train, cands)
    base, k = float(y.mean()), float(cfg["lift_prior_strength"])
    halves = te.cutoff_blocks(train["cutoff"], int(cfg["consistency_halves"]))
    rows = []
    for c in cands:
        on = mat[c["id"]].to_numpy()
        n, pos = int(on.sum()), int(y[on].sum())
        lift = shrunk_lift(pos, n, base, k) if n else math.nan
        log_lift = math.log(lift) if lift and not math.isnan(lift) and lift > 0 else math.nan
        consistent = True
        for h in range(int(cfg["consistency_halves"])):
            m = on & (halves == h)
            base_h = float(y[halves == h].mean()) if (halves == h).any() else 0.0
            if m.sum() == 0 or base_h <= 0 or math.isnan(log_lift):
                continue
            lh = shrunk_lift(int(y[m].sum()), int(m.sum()), base_h, k)
            if math.log(lh) * log_lift < 0:   # nửa này đảo chiều so với tổng
                consistent = False
        ok = (n >= int(cfg["min_flagged_train"]) and not math.isnan(log_lift)
              and abs(log_lift) >= float(cfg["min_abs_log_lift"]) and consistent)
        rows.append({"id": c["id"], "kind": c["kind"], "group": c["group"], "n_flagged": n, "n_pos_flagged": pos,
                     "rate_flagged": pos / n if n else math.nan, "base_rate": base, "lift": lift, "log_lift": log_lift,
                     "consistent": consistent, "passes": bool(ok)})
    return pd.DataFrame(rows)


def select_flags(stats: pd.DataFrame, max_flags: int) -> list[str]:
    """Tối đa max_flags cờ đạt, ưu tiên |log lift| lớn nhất, hoà thì nhiều token mang cờ hơn rồi theo id."""
    ok = stats[stats["passes"]].copy()
    ok["abs_ll"] = ok["log_lift"].abs()
    ok = ok.sort_values(["abs_ll", "n_flagged", "id"], ascending=[False, False, True])
    return ok["id"].head(max_flags).tolist()


@dataclass
class ScoreCard:
    """Bảng điểm đã fit: danh sách cờ được chọn kèm hệ số và điểm nguyên."""
    flags: list[dict[str, Any]] = field(default_factory=list)   # mỗi cờ: định nghĩa + coef + points + lift
    intercept: float = 0.0
    scale: float = 0.0

    def _mat(self, df: pd.DataFrame) -> pd.DataFrame:
        return rs.flag_matrix(df, self.flags) if self.flags else pd.DataFrame(index=df.index)

    def score(self, df: pd.DataFrame) -> pd.Series:
        """Tổng điểm các cờ bật, kẹp về [0, 100]."""
        if not self.flags:
            return pd.Series(0.0, index=df.index)
        pts = pd.Series({f["id"]: float(f["points"]) for f in self.flags})
        return self._mat(df).mul(pts, axis=1).sum(axis=1).clip(0, 100)

    def behavior_ok(self, df: pd.DataFrame) -> pd.Series:
        """Có ít nhất một cờ hành vi bật với điểm dương."""
        use = [f for f in self.flags if f["kind"] == "behavior" and f["points"] > 0]
        if not use:
            return pd.Series(False, index=df.index)
        return self._mat(df)[[f["id"] for f in use]].any(axis=1)

    def reasons(self, df: pd.DataFrame, limit: int = 3) -> pd.Series:
        """Lý do: các cờ bật có |điểm| lớn nhất, ví dụ "LPI pha 1 (3 ngày) (+30)"."""
        if not self.flags:
            return pd.Series("không có cờ nào được chọn", index=df.index)
        mat = self._mat(df)
        ordered = sorted(self.flags, key=lambda f: -abs(f["points"]))
        out = []
        for idx in df.index:
            parts = [f"{f['label'].format(v=float(df.at[idx, f['feature']]))} ({int(f['points']):+d})"
                     for f in ordered if mat.at[idx, f["id"]] and f["points"] != 0]
            out.append("; ".join(parts[:limit]) if parts else "không có cờ nào bật")
        return pd.Series(out, index=df.index)


def fit_scorecard(train: pd.DataFrame, y: pd.Series, cands: list[dict[str, Any]], cfg: dict, seed: int) -> ScoreCard:
    """Chọn cờ theo lift trên train, fit LR L2, đổi hệ số ra điểm nguyên (cờ dương cộng tối đa 100)."""
    train, y = train.reset_index(drop=True), y.astype(int).reset_index(drop=True)
    stats = flag_stats(train, y, cands, cfg)
    ids = select_flags(stats, int(cfg["max_flags"]))
    if not ids or y.nunique() < 2:
        return ScoreCard()
    chosen = [c for c in cands if c["id"] in ids]
    x = rs.flag_matrix(train, chosen).astype(float)
    model = LogisticRegression(C=float(cfg["logistic_C"]), max_iter=2000, random_state=seed).fit(x, y)
    coef = dict(zip(x.columns, model.coef_[0]))
    pos_sum = sum(v for v in coef.values() if v > 0)
    scale = 100.0 / pos_sum if pos_sum > 0 else 0.0
    st = stats.set_index("id")
    flags = [{**c, "coef": float(coef[c["id"]]), "points": int(round(coef[c["id"]] * scale)),
              "lift": float(st.at[c["id"], "lift"]), "n_flagged_train": int(st.at[c["id"], "n_flagged"]),
              "n_pos_flagged_train": int(st.at[c["id"], "n_pos_flagged"])} for c in chosen]
    return ScoreCard(flags=flags, intercept=float(model.intercept_[0]), scale=float(scale))


def level(score: pd.Series, behav: pd.Series, medium_cut: float, high_cut: float) -> pd.Series:
    """cao = điểm >= ngưỡng cao VÀ có cờ hành vi; trung bình = điểm >= ngưỡng trung bình (gồm ca cao bị hạ vì thiếu cờ hành vi)."""
    high = (score >= high_cut) & behav
    return pd.Series(np.where(high, "cao", np.where(score >= medium_cut, "trung bình", "thấp")), index=score.index)


def _fbeta(y: np.ndarray, pred: np.ndarray, beta: float) -> float:
    tp = int((pred & (y == 1)).sum())
    fp, fn = int((pred & (y == 0)).sum()), int((~pred & (y == 1)).sum())
    denom = (1 + beta**2) * tp + beta**2 * fn + fp
    return (1 + beta**2) * tp / denom if denom else 0.0


def choose_cuts(score: np.ndarray, behav: np.ndarray, y: np.ndarray, grid: list[float], medium_beta: float,
                high_beta: float) -> dict[str, Any]:
    """Ngưỡng cao = tối đa F1 (có ràng buộc cờ hành vi); trung bình = tối đa F2 trong các ngưỡng < cao.

    Hoà thì chọn ngưỡng cao hơn. Chỉ gọi với điểm OOF của train. Báo `edge` nếu ngưỡng rơi mép lưới.
    """
    behav = behav.astype(bool)
    best_h, f_h = grid[-1], -1.0
    for c in grid:
        f = _fbeta(y, (score >= c) & behav, high_beta)
        if f >= f_h:
            best_h, f_h = c, f
    lower = [c for c in grid if c < best_h]
    best_m, f_m = best_h, -1.0
    for c in lower:
        f = _fbeta(y, score >= c, medium_beta)
        if f >= f_m:
            best_m, f_m = c, f
    return {"high_cut": float(best_h), "medium_cut": float(best_m), "f_high_oof": f_h,
            "f_medium_oof": f_m if lower else None,
            "degenerate_high": f_h <= 0,   # không ngưỡng nào có F1 > 0 trên OOF: ngưỡng cao không xác định được
            "edge": {"high": best_h in (grid[0], grid[-1]), "medium": bool(lower) and best_m in (grid[0], grid[-1])}}


def oof_scores(train: pd.DataFrame, y: pd.Series, cands: list[dict[str, Any]], cfg: dict, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Điểm + cờ hành vi out-of-fold: mỗi khối cutoff liền nhau được chấm bởi bảng điểm fit (gồm cả bước chọn cờ) trên các khối còn lại."""
    train, y = train.reset_index(drop=True), y.astype(int).reset_index(drop=True)
    blocks = te.cutoff_blocks(train["cutoff"], int(cfg["cv_blocks"]))
    score, behav = np.full(len(train), np.nan), np.zeros(len(train), dtype=bool)
    for b in range(int(cfg["cv_blocks"])):
        held, rest = blocks == b, blocks != b
        if not held.any() or y[rest].nunique() < 2:
            continue
        card = fit_scorecard(train[rest], y[rest], cands, cfg, seed)
        score[held] = card.score(train[held]).to_numpy()
        behav[held] = card.behavior_ok(train[held]).to_numpy()
    return score, behav
