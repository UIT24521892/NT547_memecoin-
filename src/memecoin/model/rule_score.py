"""Risk score 0-100 dựa trên luật, giải thích được (AGENTS Mục 9).

Mỗi cờ có trọng số; điểm = 100 * (tổng trọng số cờ bật) / (tổng trọng số các cờ thuộc nhóm được xét).
Feature thiếu thì cờ không bật (không bị tính là rủi ro). Trọng số/ngưỡng nằm trong configs/thresholds.yaml.
"""
from __future__ import annotations

import operator
from typing import Any

import numpy as np
import pandas as pd

OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}


def flag_matrix(features: pd.DataFrame, flags: list[dict[str, Any]]) -> pd.DataFrame:
    """Bảng bool: mỗi cột là một cờ (id). Feature thiếu hoặc cột không tồn tại thì False."""
    out = {}
    for f in flags:
        col = features[f["feature"]] if f["feature"] in features else pd.Series(np.nan, index=features.index)
        out[f["id"]] = OPS[f["op"]](col.astype(float), f["value"]).fillna(False).astype(bool)
    return pd.DataFrame(out, index=features.index)


def rule_score(features: pd.DataFrame, flags: list[dict[str, Any]], groups: list[str] | None = None) -> pd.Series:
    """Điểm 0-100. `groups` giới hạn các nhóm feature được dùng (vd. ["vp", "tg"] cho nhóm C), điểm chia lại cho 100."""
    used = [f for f in flags if groups is None or f["group"] in groups]
    if not used:
        raise ValueError("Không có cờ nào thuộc các nhóm đã chọn")
    mat = flag_matrix(features, used)
    weights = pd.Series({f["id"]: float(f["weight"]) for f in used})
    return 100.0 * mat.mul(weights, axis=1).sum(axis=1) / weights.sum()


def top_reasons(features: pd.DataFrame, flags: list[dict[str, Any]], groups: list[str] | None = None,
                limit: int = 3) -> pd.Series:
    """Chuỗi lý do cho mỗi token: các cờ bật có trọng số lớn nhất, kèm giá trị đo được."""
    used = [f for f in flags if groups is None or f["group"] in groups]
    mat = flag_matrix(features, used)
    ordered = sorted(used, key=lambda f: -f["weight"])
    reasons = []
    for idx in features.index:
        parts = [f["label"].format(v=float(features.at[idx, f["feature"]])) for f in ordered if mat.at[idx, f["id"]]]
        reasons.append("; ".join(parts[:limit]) if parts else "không có cờ nào bật")
    return pd.Series(reasons, index=features.index)


def risk_level(score: pd.Series, medium_cut: float, high_cut: float) -> pd.Series:
    """Thấp / trung bình / cao theo hai ngưỡng điểm (>=)."""
    return pd.Series(np.where(score >= high_cut, "cao", np.where(score >= medium_cut, "trung bình", "thấp")),
                     index=score.index)


def choose_high_cut(score: pd.Series, label: pd.Series, grid: list[float]) -> float:
    """Chọn ngưỡng "cao" từ lưới, tối đa F1 trên TRAIN (hoà thì chọn ngưỡng cao hơn). Chỉ gọi với dữ liệu train."""
    ok = label.notna()
    y = label[ok].astype(int).to_numpy()
    s = score[ok].to_numpy()
    best, best_f1 = grid[-1], -1.0
    for cut in grid:
        pred = s >= cut
        tp = int((pred & (y == 1)).sum())
        denom = 2 * tp + int((pred & (y == 0)).sum()) + int((~pred & (y == 1)).sum())
        f1 = 2 * tp / denom if denom else 0.0
        if f1 >= best_f1:
            best, best_f1 = cut, f1
    return float(best)
