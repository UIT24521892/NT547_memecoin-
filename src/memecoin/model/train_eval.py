"""Tiền xử lý (chỉ fit trên train), mô hình LR/GB, chỉ số đánh giá, bootstrap, CV theo khối thời gian, ablation."""
from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss

ALLOWED_SPLITS = ("train", "validation")


def require_no_test(splits: Any) -> None:
    """Từ chối tập test: test chỉ chạy MỘT lần ở bước cuối, sau khi sinh viên duyệt."""
    bad = set(map(str, splits)) - set(ALLOWED_SPLITS)
    if bad:
        raise SystemExit(f"Từ chối split {sorted(bad)}: chỉ được dùng {ALLOWED_SPLITS} (test chạy một lần cuối).")


def signed_log(x: pd.Series) -> pd.Series:
    """sign(x) * log1p(|x|): kéo đuôi dài về gần nhau, giữ dấu."""
    return np.sign(x) * np.log1p(x.abs())


class Preprocessor:
    """Log cho cột lệch đuôi -> điền trung vị -> chuẩn hoá -> cắt ±clip; thêm cột chỉ báo thiếu theo nhóm.

    Mọi tham số (cột giữ, cột log, trung vị, mean, std) chỉ học trong `fit` từ train.
    """

    def __init__(self, groups: dict[str, list[str]], skew_log_abs_gt: float, clip_z: float,
                 upper_q: dict[str, float] | None = None) -> None:
        self.groups, self.skew_gt, self.clip = groups, skew_log_abs_gt, clip_z
        self.upper_q = upper_q or {}              # cột -> bách phân vị TRAIN dùng làm chặn trên (trước log/chuẩn hoá)
        self.caps: dict[str, float] = {}
        self.columns: list[str] = []
        self.log_cols: set[str] = set()
        self.params: dict[str, tuple[float, float, float]] = {}   # cột -> (trung vị, mean, std)
        self.miss_groups: list[str] = []

    def _col(self, df: pd.DataFrame, c: str) -> pd.Series:
        s = df[c].astype(float) if c in df else pd.Series(np.nan, index=df.index)
        return s.replace([np.inf, -np.inf], np.nan)

    def fit(self, train: pd.DataFrame) -> "Preprocessor":
        self.columns, self.log_cols, self.params, self.miss_groups, self.caps = [], set(), {}, [], {}
        for cols in self.groups.values():
            for c in cols:
                s = self._col(train, c)
                if s.notna().sum() < 2:
                    continue
                if c in self.upper_q:
                    self.caps[c] = float(s.quantile(self.upper_q[c]))
                    s = s.clip(upper=self.caps[c])
                if abs(s.skew()) > self.skew_gt:
                    s, _ = signed_log(s), self.log_cols.add(c)
                med = float(s.median())
                filled = s.fillna(med)
                std = float(filled.std(ddof=0))
                if std == 0:
                    self.log_cols.discard(c)
                    continue
                self.columns.append(c)
                self.params[c] = (med, float(filled.mean()), std)
        for g, cols in self.groups.items():
            kept = [c for c in cols if c in self.params]
            miss = train[kept].isna().all(axis=1) if kept else pd.Series(False, index=train.index)
            if kept and 0 < miss.sum() < len(train):
                self.miss_groups.append(g)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = {}
        for c in self.columns:
            s = self._col(df, c)
            if c in self.caps:
                s = s.clip(upper=self.caps[c])
            if c in self.log_cols:
                s = signed_log(s)
            med, mean, std = self.params[c]
            out[c] = ((s.fillna(med) - mean) / std).clip(-self.clip, self.clip)
        for g in self.miss_groups:
            kept = [c for c in self.groups[g] if c in self.params]
            out[f"{g}_missing"] = pd.DataFrame({c: self._col(df, c) for c in kept}).isna().all(axis=1).astype(float)
        return pd.DataFrame(out, index=df.index)


def feature_groups(model_features: dict[str, list[str]], use: list[str]) -> dict[str, list[str]]:
    return {g: list(model_features[g]) for g in use}


def make_model(kind: str, cfg: dict, seed: int):
    if kind == "lr":
        return LogisticRegression(C=float(cfg["logistic_regression"]["C"]),
                                  max_iter=int(cfg["logistic_regression"]["max_iter"]), random_state=seed)
    gb = cfg["gradient_boosting"]
    return GradientBoostingClassifier(n_estimators=int(gb["n_estimators"]), max_depth=int(gb["max_depth"]),
                                      learning_rate=float(gb["learning_rate"]), subsample=float(gb["subsample"]),
                                      min_samples_leaf=int(gb["min_samples_leaf"]), random_state=seed)


def fit_predict(kind: str, train: pd.DataFrame, y_train: pd.Series, others: list[pd.DataFrame],
                groups: dict[str, list[str]], cfg: dict, seed: int) -> list[np.ndarray]:
    """Fit tiền xử lý + mô hình chỉ trên train; trả xác suất cho train rồi từng bảng trong `others`."""
    prep = Preprocessor(groups, cfg["preprocess"]["skew_log_abs_gt"], cfg["preprocess"]["clip_z"], cfg["preprocess"].get("upper_clip_quantile")).fit(train)
    x = prep.transform(train)
    if x.shape[1] == 0 or y_train.nunique() < 2:
        base = float(y_train.mean()) if len(y_train) else 0.0
        return [np.full(len(d), base) for d in [train, *others]]
    model = make_model(kind, cfg, seed).fit(x, y_train.astype(int))
    return [model.predict_proba(prep.transform(d))[:, 1] for d in [train, *others]]


def lr_coefficients(train: pd.DataFrame, y: pd.Series, groups: dict[str, list[str]], cfg: dict, seed: int,
                    top: int = 8) -> list[dict[str, Any]]:
    """Hệ số LR trên feature đã chuẩn hoá (so sánh được giữa các cột): dương = tăng xác suất sụp giá."""
    prep = Preprocessor(groups, cfg["preprocess"]["skew_log_abs_gt"], cfg["preprocess"]["clip_z"], cfg["preprocess"].get("upper_clip_quantile")).fit(train)
    x = prep.transform(train)
    model = make_model("lr", cfg, seed).fit(x, y.astype(int))
    coef = pd.Series(model.coef_[0], index=x.columns)
    return [{"feature": k, "coef": float(v)} for k, v in coef.reindex(coef.abs().sort_values(ascending=False).index).head(top).items()]


# ---------- chỉ số ----------

def pr_auc(y: np.ndarray, s: np.ndarray) -> float:
    return float(average_precision_score(y, s)) if y.sum() > 0 else float("nan")


def precision_at_k(y: np.ndarray, s: np.ndarray, k: int) -> float:
    """Độ chính xác kỳ vọng trong k token điểm cao nhất.

    Điểm hoà ở biên top-k được xử lý bằng KỲ VỌNG khi phá hoà ngẫu nhiên (không phụ thuộc thứ tự dòng):
    phần còn thiếu của k lấy theo tỷ lệ dương trong nhóm hoà. Với điểm nhị phân, đây chính là precision của nhóm gắn cờ
    khi k lớn hơn số token gắn cờ, hoặc tỷ lệ dương của nhóm gắn cờ khi k nhỏ hơn.
    """
    k = min(k, len(y))
    if not k:
        return float("nan")
    cut = np.sort(s)[::-1][k - 1]                 # điểm của token thứ k
    above, tie = s > cut, s == cut
    need = k - int(above.sum())
    return float((y[above].sum() + need * y[tie].mean()) / k)


def confusion(y: np.ndarray, pred: np.ndarray) -> dict[str, int]:
    return {"tp": int(((pred == 1) & (y == 1)).sum()), "fp": int(((pred == 1) & (y == 0)).sum()),
            "fn": int(((pred == 0) & (y == 1)).sum()), "tn": int(((pred == 0) & (y == 0)).sum())}


def choose_threshold(y: np.ndarray, s: np.ndarray) -> float:
    """Ngưỡng xác suất tối đa F1 (hoà thì chọn ngưỡng cao hơn). Chỉ gọi với dự đoán trên train (OOF)."""
    best_t, best_f1 = float(np.max(s)), -1.0
    for t in sorted(set(s.tolist())):
        tp = int(((s >= t) & (y == 1)).sum())
        denom = 2 * tp + int(((s >= t) & (y == 0)).sum()) + int(((s < t) & (y == 1)).sum())
        f1 = 2 * tp / denom if denom else 0.0
        if f1 >= best_f1:
            best_t, best_f1 = float(t), f1
    return best_t


def point_metrics(y: np.ndarray, s: np.ndarray, threshold: float, ks: list[int], prob: bool) -> dict[str, Any]:
    pred = (s >= threshold).astype(int)
    cm = confusion(y, pred)
    out: dict[str, Any] = {"n": int(len(y)), "n_pos": int(y.sum()), "pr_auc": pr_auc(y, s),
                           "threshold": float(threshold), "confusion": cm,
                           "recall": cm["tp"] / (cm["tp"] + cm["fn"]) if cm["tp"] + cm["fn"] else float("nan"),
                           "precision": cm["tp"] / (cm["tp"] + cm["fp"]) if cm["tp"] + cm["fp"] else float("nan")}
    for k in ks:
        out[f"precision_at_{k}"] = precision_at_k(y, s, k)
    out["brier"] = float(brier_score_loss(y, s)) if prob else None
    return out


def bootstrap(y: np.ndarray, scores: dict[str, np.ndarray], fns: dict[str, Callable[[np.ndarray, np.ndarray], float]],
              n_boot: int, seed: int) -> dict[str, np.ndarray]:
    """Bootstrap theo token: chạy mọi hàm trên cùng các mẫu lặp (cần khi so sánh cặp). Bỏ mẫu không có ca dương.

    Trả {"<tên score>/<tên hàm>": mảng giá trị}. Mẫu lặp dùng chung chỉ số nên hiệu hai mảng là bootstrap cặp.
    """
    rng = np.random.default_rng(seed)
    res: dict[str, list[float]] = {f"{a}/{b}": [] for a in scores for b in fns}
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].sum() == 0:
            continue
        for a, s in scores.items():
            for b, fn in fns.items():
                res[f"{a}/{b}"].append(fn(y[idx], s[idx]))
    return {k: np.array(v) for k, v in res.items()}


def ci(values: np.ndarray) -> list[float] | None:
    """Khoảng bách phân vị 2,5-97,5 (bỏ NaN)."""
    v = values[~np.isnan(values)]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else None


# ---------- CV theo khối thời gian trong train ----------

def cutoff_blocks(cutoffs: pd.Series, n_blocks: int) -> np.ndarray:
    """Chỉ số khối 0..n-1 theo thứ tự cutoff (các khối liền nhau theo thời gian)."""
    order = pd.Series(pd.to_datetime(cutoffs, utc=True).to_numpy()).rank(method="first").to_numpy() - 1
    return np.minimum((order * n_blocks // len(cutoffs)).astype(int), n_blocks - 1)


def blocked_oof(kind: str, train: pd.DataFrame, y: pd.Series, groups: dict[str, list[str]], cfg: dict, seed: int,
                n_blocks: int) -> np.ndarray:
    """Dự đoán out-of-fold: mỗi khối cutoff được dự đoán bởi mô hình học từ các khối còn lại.

    Lưu ý: cửa sổ nhãn 30 ngày dài hơn cả khoảng cutoff của train (35 ngày) nên các khối không tách sạch về
    thời gian; đây là điểm tham khảo, không phải đánh giá ngoài mẫu sạch.
    """
    blocks = cutoff_blocks(train["cutoff"], n_blocks)
    oof = np.full(len(train), np.nan)
    for b in range(n_blocks):
        te, tr = blocks == b, blocks != b
        if not te.any() or y[tr].nunique() < 2:
            continue
        oof[te] = fit_predict(kind, train[tr], y[tr], [train[te]], groups, cfg, seed)[1]
    return oof
