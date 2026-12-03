"""Rule score 0-100: ca bật cờ, ca không bật, thiếu dữ liệu, chia lại theo nhóm."""
import numpy as np
import pandas as pd

from memecoin.model import rule_score as rs

FLAGS = [
    {"id": "top10", "feature": "hc_top10_share", "op": ">", "value": 0.30, "weight": 60, "group": "hc", "label": "top-10 nắm {v:.0%}"},
    {"id": "wash", "feature": "tg_n_wash_event_days", "op": ">=", "value": 1, "weight": 30, "group": "tg", "label": "{v:.0f} ngày wash"},
    {"id": "dd", "feature": "vp_max_drawdown", "op": ">=", "value": 0.8, "weight": 10, "group": "vp", "label": "giảm {v:.0%}"},
]


def frame():
    return pd.DataFrame({"hc_top10_share": [0.85, 0.10, np.nan], "tg_n_wash_event_days": [2, 0, 1],
                         "vp_max_drawdown": [0.9, 0.2, 0.1]})


def test_score_positive_and_negative_cases():
    s = rs.rule_score(frame(), FLAGS)
    assert s.tolist() == [100.0, 0.0, 30.0]          # dòng 3: thiếu hc nên cờ top10 không bật


def test_missing_feature_never_counts_as_risk():
    f = pd.DataFrame({"hc_top10_share": [np.nan]})   # thiếu cả cột khác
    assert rs.rule_score(f, FLAGS).iloc[0] == 0.0


def test_group_restriction_rescales_to_100():
    s = rs.rule_score(frame(), FLAGS, ["tg", "vp"])  # trọng số tổng 40
    assert s.tolist() == [100.0, 0.0, 75.0]


def test_reasons_sorted_by_weight_and_empty_case():
    r = rs.top_reasons(frame(), FLAGS)
    assert r.iloc[0].startswith("top-10 nắm 85%") and "2 ngày wash" in r.iloc[0]
    assert r.iloc[1] == "không có cờ nào bật"


def test_risk_level_boundaries():
    lv = rs.risk_level(pd.Series([0, 19.9, 20, 49.9, 50, 100]), 20, 50)
    assert lv.tolist() == ["thấp", "thấp", "trung bình", "trung bình", "cao", "cao"]


def test_choose_high_cut_uses_given_labels_only():
    score = pd.Series([90, 80, 70, 10, 10, 10])
    y = pd.Series([1, 1, 0, 0, 0, np.nan])
    assert rs.choose_high_cut(score, y, [10, 50, 75, 85]) == 75.0   # cắt ở 75: bắt đủ 2 ca dương, 0 báo nhầm (F1 = 1)
