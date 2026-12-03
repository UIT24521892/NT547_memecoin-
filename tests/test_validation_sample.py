"""Kiểm tra các hàm thuần của make_validation_sample.py (phân công, định dạng) và make_relabel_files.py."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


mv = _load("make_validation_sample")
rl = _load("make_relabel_files")


def _frame():
    rows = []
    for i in range(6):
        rows.append(("c_lr_high", "general_review_c", "none", "c_lr_high_review", f"c{i}"))
    for i in range(4):
        rows.append(("strong_positive", "wash_trading", "wash_trading", "wash_event", f"w{i}"))
    rows.append(("strong_positive", "rug_pull", "rug_pull", "rug_confirmed", "r0"))
    for i in range(20):
        rows.append(("negative", "general_review", "none", "no_flag", f"n{i}"))
    for i in range(10):
        rows.append(("near_threshold", "lpi", "lpi", "lpi_phase1_flag_unverifiable", f"l{i}"))
    d = pd.DataFrame(rows, columns=["stratum", "question", "indicator", "event_type", "pool_address"])
    d["chain"] = ["ethereum", "base"] * (len(d) // 2) + ["solana"] * (len(d) % 2)
    d["sample_id"] = "S" + d["pool_address"]
    return d


def test_assign_annotators_forces_key_cases_into_both():
    a = mv.assign_annotators(_frame(), n_both=12, rng=np.random.default_rng(1), min_c_both=5)
    assert (a[a["event_type"].isin(["wash_event", "rug_confirmed"])]["assigned_to"] == "both").all()
    assert (a[a["stratum"] == "c_lr_high"]["assigned_to"] == "both").sum() >= 5
    assert (a["assigned_to"] == "both").sum() == 12
    # mọi tầng có mặt trong ca chung; hai người nhận số ca riêng chênh nhau không quá 1 mỗi tầng-chuỗi
    assert set(a[a["assigned_to"] == "both"]["stratum"]) == set(a["stratum"])
    assert abs((a["assigned_to"] == "annotator1").sum() - (a["assigned_to"] == "annotator2").sum()) <= 1
    for who in (1, 2):  # 20% ca của mỗi người: round(0,2 * số ca)
        mine = a["assigned_to"].isin([f"annotator{who}", "both"]).sum()
        assert a[f"relabel_annotator{who}"].sum() == round(0.2 * mine)
        assert a[(a[f"relabel_annotator{who}"] == 1)]["assigned_to"].isin([f"annotator{who}", "both"]).all()


def test_fmt_change_never_rounds_to_minus_100():
    assert mv.fmt_change(-0.99999) == "≤ -99,99% (gần như mất hết giá)"
    assert mv.fmt_change(1.2263) == "+122.6%" and mv.fmt_change(float("nan")) == "không có dữ liệu"


def test_blind_columns_have_no_labels_of_relabel_or_tier():
    cols = mv.blind_columns(1)
    assert not any("relabel" in c for c in cols)
    assert not {"stratum", "event_type", "group", "evidence", "tool_note", "model_score", "assigned_to"} & set(cols)


def test_relabel_file_has_only_assigned_cases_and_no_old_labels():
    d = pd.DataFrame({"sample_id": ["a", "b", "c"], "chain": "base", "token_address": "t", "pool_address": "p", "question": "q",
                      "event_day": "d", "facts": "f", "links": "l", "dossier": "x", "relabel_annotator1": ["1", "0", "1"],
                      "relabel_annotator2": ["0", "1", "0"], "label_annotator1": ["clear", "legit", "legit"],
                      "note_annotator1": ["n1", "n2", "n3"]})
    r = rl.relabel_frame(d, 1)
    assert list(r["sample_id"]) == ["a", "c"]
    assert "label_annotator1" not in r and "note_annotator1" not in r and "label_relabel_annotator1" in r


def test_assign_supplement_balanced_and_half_both():
    strata = ["c_lr_low_control"] * 4 + ["lr_missed_crash"] * 2 + ["lr_false_alarm"] * 2
    a = mv.assign_supplement(strata, np.random.default_rng(3))
    assert a.count("both") == 4
    assert [a[i] for i in range(4)].count("both") == 2
    assert a.count("annotator1") == 2 and a.count("annotator2") == 2
    assert [x for x in a[:4] if x != "both"] and set(a[:4]) - {"both"} == {"annotator1", "annotator2"}  # C riêng chia 1 + 1


def test_top_up_relabel_only_adds_to_new_cases():
    d = pd.DataFrame({"assigned_to": ["annotator1"] * 4 + ["annotator2"] * 4 + ["both"] * 3 + ["annotator1", "both"],
                      "relabel_annotator1": [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                      "relabel_annotator2": [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0]})
    out = mv.top_up_relabel(d, [11, 12], np.random.default_rng(0))
    assert (out.loc[:10, ["relabel_annotator1", "relabel_annotator2"]] == d.loc[:10, ["relabel_annotator1", "relabel_annotator2"]]).all().all()
    for who in (1, 2):  # annotator1: 4 + 3 + 2 = 9 -> round(1,8) = 2 cờ; annotator2: 4 + 3 + 1 = 8 -> round(1,6) = 2 cờ
        assert out[f"relabel_annotator{who}"].sum() == 2
    assert out.loc[11:, "relabel_annotator1"].sum() == 1


def test_pick_c_low_spreads_chains_and_is_deterministic():
    c = pd.DataFrame({"chain": ["base"] * 4 + ["ethereum"] * 7 + ["solana"] * 9, "pool_address": [f"p{i}" for i in range(20)]})
    a = mv.pick_c_low(c, 4, np.random.default_rng(1))
    assert len(a) == 4 and set(a["chain"]) == {"base", "ethereum", "solana"}
    assert list(a["pool_address"]) == list(mv.pick_c_low(c, 4, np.random.default_rng(1))["pool_address"])


def test_relabel_file_fills_dossier_path_when_sample_has_none():
    """sample.csv không có cột dossier: file gán lại vẫn phải trỏ đúng hồ sơ (ca dương); không ghi đè khi đã có (ca âm)."""
    d = pd.DataFrame({"sample_id": ["a", "b"], "relabel_annotator1": ["1", "1"]})
    r = rl.relabel_frame(d, 1)
    assert list(r["dossier"]) == ["validation/dossiers/a.md", "validation/dossiers/b.md"]
    d2 = d.assign(dossier=["validation/dossiers/a.md", "validation/dossiers/b.md"])
    assert list(rl.relabel_frame(d2, 1)["dossier"]) == ["validation/dossiers/a.md", "validation/dossiers/b.md"]
