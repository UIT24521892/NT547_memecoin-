"""Kiểm tra compute_kappa bằng ca tính tay."""
import importlib.util
import math
from pathlib import Path

import pandas as pd
import pytest

_spec = importlib.util.spec_from_file_location("compute_kappa", Path(__file__).resolve().parents[1] / "scripts" / "compute_kappa.py")
ck = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ck)


def test_kappa_hand_2x2():
    # 20 cùng có, 5 (1 có, 2 không), 10 (1 không, 2 có), 15 cùng không: n=50
    # po = 35/50 = 0,7; pe = 0,5*0,6 + 0,5*0,4 = 0,5; kappa = 0,4
    a = ["y"] * 20 + ["y"] * 5 + ["n"] * 10 + ["n"] * 15
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    assert ck.cohen_kappa(a, b) == pytest.approx(0.4)


def test_kappa_hand_3_classes():
    # a = x x x y y z ; b = x x y y z z ; po = 4/6
    # pa = (3,2,1)/6 ; pb = (2,2,2)/6 ; pe = (6+4+2)/36 = 1/3 ; kappa = (2/3-1/3)/(2/3) = 0,5
    a = list("xxxyyz")
    b = list("xxyyzz")
    assert ck.cohen_kappa(a, b) == pytest.approx(0.5)


def test_kappa_perfect_and_degenerate():
    assert ck.cohen_kappa(list("abab"), list("abab")) == pytest.approx(1.0)
    assert math.isnan(ck.cohen_kappa(list("aaaa"), list("aaaa")))  # pe = 1: không có biến thiên
    assert math.isnan(ck.cohen_kappa([], []))
    with pytest.raises(ValueError):
        ck.cohen_kappa(["a"], [])


def test_norm_label():
    assert ck.norm_label("Manipulation rõ") == "clear"
    assert ck.norm_label(" legit ") == "legit"
    assert ck.norm_label("") is None
    with pytest.raises(ValueError):
        ck.norm_label("lừa đảo")


def _df():
    """Mẫu thiết kế B. Cột: assigned_to, nhãn 1, nhãn 2, consensus. Tính tay ở các test bên dưới."""
    rows = [
        # indicator, event_type, stratum, group, token, assigned_to, l1, l2, consensus
        ("wash_trading", "wash_event", "strong_positive", "B", "t1", "both", "clear", "possible", ""),      # bất đồng, chưa consensus
        ("wash_trading", "wash_event", "strong_positive", "B", "t2", "both", "clear", "clear", ""),         # trùng -> clear
        ("wash_trading", "wash_event", "strong_positive", "B", "t3", "both", "legit", "legit", ""),         # trùng -> legit
        ("wash_trading", "wash_event", "strong_positive", "B", "t3", "both", "unclear", "legit", "legit"),  # có consensus legit
        ("wash_trading", "wash_event", "strong_positive", "B", "t4", "annotator1", "clear", "", ""),        # riêng của người 1
        ("wash_trading", "wash_event", "strong_positive", "B", "t5", "annotator2", "legit", "possible", ""),  # người 1 không được giao: bỏ nhãn 1
        ("wash_trading", "wash_event", "strong_positive", "C", "c1", "annotator2", "", "possible", ""),
        ("none", "no_flag", "negative", "B", "n1", "annotator1", "legit", "", ""),
        ("none", "no_flag", "negative", "B", "n2", "annotator2", "", "possible", ""),
        ("wash_trading", "wash_event", "strong_positive", "B", "t6", "annotator1", "", "", ""),             # chưa gán
    ]
    return pd.DataFrame(rows, columns=["indicator", "event_type", "stratum", "group", "token_address", "assigned_to",
                                       "label_annotator1", "label_annotator2", "label_consensus"])


def _row(pr, ind, group, unit):
    return pr[(pr["indicator"] == ind) & (pr["group"] == group) & (pr["unit"] == unit)].iloc[0]


def test_final_labels_rules():
    f = ck.final_labels(_df())
    assert list(f["final_status"]) == ["disagree", "agreed", "agreed", "consensus", "own", "own", "own", "own", "own", "missing"]
    assert list(f["final"].fillna("-")) == ["-", "clear", "legit", "legit", "clear", "possible", "possible", "legit", "possible", "-"]


def test_kappa_only_on_both_cases():
    both = _df()[lambda d: d["assigned_to"] == "both"]
    kt = ck.kappa_table(both, "label_annotator1", "label_annotator2")
    # 4 ca chung: (clear,possible) (clear,clear) (legit,legit) (unclear,legit): po = 2/4
    assert kt["n"] == 4 and kt["agree"] == pytest.approx(0.5)
    # 4 nhãn: pa = clear 2, legit 1, unclear 1 ; pb = possible 1, clear 1, legit 2 ; pe = (2*1 + 1*2)/16 = 0,25 ; kappa = (0,5-0,25)/0,75
    assert kt["kappa_4"] == pytest.approx(1 / 3)
    # nhị phân: loại ca có unclear; còn (manip,manip) (manip,manip) (not,not): po = 1 -> kappa = 1
    assert kt["n_binary"] == 3 and kt["kappa_binary"] == pytest.approx(1.0)


def test_precision_table_final_labels():
    pr = ck.precision_table(_df(), min_n=4)
    r = _row(pr, "wash_trading", "A/B", "event")
    # nhãn cuối A/B wash_event: t2 clear, t3 legit, t3 legit (consensus), t4 clear, t5 possible; t1 bất đồng, t6 chưa gán: bỏ
    assert r["n"] == 5
    assert r["loose"].startswith("3/5 ")    # clear, clear, possible
    assert r["strict"].startswith("2/5 ")
    assert r["lower"].startswith("3/5 ")    # không có unclear nên giống loose
    assert bool(r["estimable"])
    c = _row(pr, "wash_trading", "C", "event")
    assert c["n"] == 1 and c["loose"].startswith("1/1 ") and not bool(c["estimable"])


def test_precision_table_by_token_and_empty_indicator():
    pr = ck.precision_table(_df(), min_n=2)
    t = _row(pr, "wash_trading", "A/B", "token")
    assert t["n"] == 4                       # t2, t3 (2 ca gộp), t4, t5
    assert t["loose"].startswith("3/4 ")     # t2, t4, t5 có dấu hiệu; t3 đã quyết định nhưng không có
    lpi = _row(pr, "lpi", "A/B", "event")
    assert lpi["n"] == 0 and not bool(lpi["estimable"])


def test_precision_unclear_in_denominators():
    d = pd.DataFrame({"indicator": ["lpi"] * 3, "event_type": ["lpi_event"] * 3, "stratum": ["strong_positive"] * 3,
                      "group": ["B"] * 3, "token_address": ["a", "b", "c"], "assigned_to": ["annotator1"] * 3,
                      "label_annotator1": ["clear", "unclear", "legit"], "label_annotator2": [""] * 3})
    r = _row(ck.precision_table(d, min_n=1), "lpi", "A/B", "event")
    assert r["loose"].startswith("1/2 ") and r["lower"].startswith("1/3 ")


def test_miss_rate_table():
    ms = ck.miss_rate_table(_df()).set_index("event_type").loc["no_flag"]
    assert ms["n"] == 2                       # n1 legit (người 1), n2 possible (người 2)
    assert ms["loose"].startswith("1/2 ") and ms["legit"].startswith("1/2 ")


def test_merge_labels_and_consensus(tmp_path):
    full = pd.DataFrame({"sample_id": ["a", "b", "c"], "assigned_to": ["both", "annotator1", "annotator2"],
                         "label_annotator1": ["", "", ""], "label_annotator2": ["", "", ""]})
    f1 = tmp_path / "f1.csv"
    pd.DataFrame({"sample_id": ["a", "b"], "label_annotator1": ["clear", "legit"]}).to_csv(f1, index=False)
    f2 = tmp_path / "f2.csv"
    pd.DataFrame({"sample_id": ["a", "c"], "label_annotator2": ["possible", "unclear"]}).to_csv(f2, index=False)
    cs = tmp_path / "c.csv"
    pd.DataFrame({"sample_id": ["a"], "label_consensus": ["clear"]}).to_csv(cs, index=False)
    out = ck.merge_labels(full, str(f1), str(f2), str(cs))
    assert list(out["label_annotator1"]) == ["clear", "legit", ""]
    assert list(out["label_annotator2"]) == ["possible", "", "unclear"]   # người 2 không có b: giữ trống
    f = ck.final_labels(out)
    assert list(f["final"]) == ["clear", "legit", "unclear"]
    assert list(f["final_status"]) == ["consensus", "own", "own"]


def test_miss_rate_splits_rise_low_risk_by_model_flag():
    d = pd.DataFrame({"indicator": ["none"] * 3, "event_type": ["rise_no_flag"] * 3, "stratum": ["rise_low_risk"] * 3,
                      "group": ["B"] * 3, "token_address": list("abc"), "assigned_to": ["annotator1"] * 3,
                      "label_annotator1": ["possible", "legit", "legit"], "label_annotator2": [""] * 3,
                      "model_flag": ["1", "1", "0"]})
    t = ck.miss_rate_table(d).set_index("lr_flag")
    assert t.loc["1", "n"] == 2 and t.loc["1", "loose"].startswith("1/2 ")
    assert t.loc["0", "n"] == 1 and t.loc["0", "loose"].startswith("0/1 ")


def test_label_warnings_and_relabel_merge(tmp_path):
    full = pd.DataFrame({"sample_id": ["a", "b"], "assigned_to": ["annotator1", "annotator2"],
                         "label_annotator1": ["clear", "legit"], "label_annotator2": ["", ""]})  # người 1 gán nhầm ca b
    w = ck.label_warnings(full)
    assert len(w) == 1 and "b" in w[0]
    f = tmp_path / "r1.csv"
    pd.DataFrame({"sample_id": ["a"], "label_relabel_annotator1": ["possible"]}).to_csv(f, index=False)
    out = ck.merge_labels(full, None, None, None, str(f), None)
    assert list(out["label_relabel_annotator1"]) == ["possible", ""]
    assert ck.unknown_ids({"a"}, str(f)) == []


def test_control_compare_and_lr_error_tables():
    d = pd.DataFrame({"sample_id": list("abcdef"), "chain": "base", "stratum": ["c_lr_high", "c_lr_high", "c_lr_low_control", "c_lr_low_control", "negative", "lr_false_alarm"],
                      "assigned_to": "annotator1", "label_annotator1": ["legit", "clear", "legit", "unclear", "possible", "legit"],
                      "label_annotator2": ""})
    t = ck.control_compare_table(d).set_index("stratum")
    assert t.loc["c_lr_high", "legit"] == "1/2 (0.50)"
    assert t.loc["c_lr_low_control", "legit"] == "1/1 (1.00)" and t.loc["c_lr_low_control", "unclear"] == 1
    e = ck.lr_error_table(d, {"lr_outcome_sample_ids": {"lr_missed_crash": ["e"], "lr_false_alarm": ["f"]}})
    assert set(zip(e["loại"], e["sample_id"])) == {("lr_missed_crash", "e"), ("lr_false_alarm", "f")}
