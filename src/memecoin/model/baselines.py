"""Baseline ngây thơ: "giá tăng > 100% => nguy hiểm" (AGENTS Mục 9). Chỉ để chứng minh nó báo nhầm nhiều."""
from __future__ import annotations

import pandas as pd


def naive_flag(features: pd.DataFrame, ret_gt: float) -> pd.Series:
    """True nếu lợi suất tổng trước cutoff > ret_gt (1,0 = +100%). Thiếu giá trị thì False."""
    return (features["vp_ret_total"] > ret_gt).fillna(False)


def naive_false_alarms(flag: pd.Series, label: pd.Series) -> dict:
    """Trong các token bị gắn cờ, bao nhiêu token không sụp (nhãn 0) so với tổng; chỉ tính token có nhãn."""
    ok = label.notna()
    flagged = flag & ok
    return {"flagged": int(flagged.sum()), "flagged_positive": int((flagged & (label == 1)).sum()),
            "flagged_not_collapsed": int((flagged & (label == 0)).sum()),
            "precision": float((flagged & (label == 1)).sum() / flagged.sum()) if flagged.sum() else None}
