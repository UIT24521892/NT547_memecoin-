"""Tiền xử lý chỉ fit trên train, từ chối test, chỉ số, CV khối, tính tái lập."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from memecoin.model import train_eval as te

ROOT = Path(__file__).resolve().parents[1]
CFG = {"preprocess": {"skew_log_abs_gt": 2.0, "clip_z": 5.0}, "logistic_regression": {"C": 0.3, "max_iter": 500},
       "gradient_boosting": {"n_estimators": 20, "max_depth": 2, "learning_rate": 0.1, "subsample": 0.8, "min_samples_leaf": 2}}
GROUPS = {"vp": ["a", "b"], "tg": ["c"]}


def data(n=60, seed=0):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({"a": rng.normal(size=n), "b": rng.normal(size=n), "c": rng.normal(size=n)})
    d["y"] = (d["a"] + 0.3 * rng.normal(size=n) > 0.5).astype(int)
    d["cutoff"] = pd.date_range("2026-06-09", periods=n, freq="12h", tz="UTC")
    d.loc[::7, "c"] = np.nan
    return d


def test_require_no_test_rejects_test_split():
    te.require_no_test(["train", "validation"])
    with pytest.raises(SystemExit):
        te.require_no_test(["train", "test"])


def test_script_refuses_test_split():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/run_model.py"), "--splits", "test"],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "test" in (r.stderr + r.stdout)


def test_preprocessor_fits_on_train_only():
    tr, va = data(40, 1), data(20, 2)
    p = te.Preprocessor(GROUPS, 2.0, 5.0).fit(tr)
    before = {c: tuple(v) for c, v in p.params.items()}
    va_changed = va.assign(a=va["a"] * 1000 + 50, b=-9e9)  # đổi mạnh validation
    x = p.transform(va_changed)
    assert {c: tuple(v) for c, v in p.params.items()} == before   # transform không học thêm gì từ validation
    med = tr["a"].median()                                        # tham số khớp tính tay chỉ từ train
    assert before["a"][0] == pytest.approx(med)
    assert before["a"][1] == pytest.approx(tr["a"].fillna(med).mean())
    assert x["a"].abs().max() <= 5.0
    assert abs(p.transform(tr)["a"].mean()) < 1e-9


def test_upper_clip_uses_train_quantile_only():
    tr = data(40, 1)
    tr["a"] = np.linspace(0, 1, 40)
    tr.loc[0, "a"] = 1e30                                          # pool cạn: giá trị khổng lồ
    p = te.Preprocessor(GROUPS, 2.0, 5.0, {"a": 0.9}).fit(tr)
    cap = float(tr["a"].quantile(0.9))
    assert p.caps["a"] == pytest.approx(cap)
    va = pd.DataFrame({"a": [1e33], "b": [0.0], "c": [0.0]})
    assert p.transform(va)["a"].iloc[0] == p.transform(pd.DataFrame({"a": [cap], "b": [0.0], "c": [0.0]}))["a"].iloc[0]


def test_precision_at_k_ties_use_expectation_not_row_order():
    y1, y2 = np.array([1, 1, 0, 0, 0, 0, 0, 0, 0]), np.array([0, 0, 0, 0, 0, 0, 0, 1, 1])
    s = np.array([1.0] * 4 + [0.0] * 5)
    # 4 token gắn cờ chia 2 dương hay 0 dương tuỳ vị trí dòng; kỳ vọng k=2 chỉ phụ thuộc nhóm hoà
    assert te.precision_at_k(y1, s, 2) == pytest.approx(0.5)
    assert te.precision_at_k(np.array([0, 0, 1, 1, 0, 0, 0, 0, 0]), s, 2) == pytest.approx(0.5)
    assert te.precision_at_k(y2, s, 2) == pytest.approx(0.0)


def test_missing_filled_with_train_median_and_indicator():
    tr = data(40, 3)
    p = te.Preprocessor(GROUPS, 2.0, 5.0).fit(tr)
    row = pd.DataFrame({"a": [0.0], "b": [0.0], "c": [np.nan]})
    x = p.transform(row)
    assert x["c"].iloc[0] == pytest.approx(0.0, abs=1.0)   # điền trung vị -> gần 0 sau chuẩn hoá
    assert not x.isna().any().any()


def test_constant_and_all_missing_columns_dropped():
    tr = data(30, 4).assign(b=1.0, c=np.nan)
    p = te.Preprocessor(GROUPS, 2.0, 5.0).fit(tr)
    assert p.columns == ["a"]


def test_skewed_column_gets_log():
    tr = data(60, 5)
    tr["a"] = np.exp(np.random.default_rng(0).normal(0, 3, 60))
    p = te.Preprocessor(GROUPS, 2.0, 5.0).fit(tr)
    assert "a" in p.log_cols


def test_fit_predict_is_reproducible_and_independent_of_other_set():
    tr, va = data(60, 6), data(20, 7)
    p1 = te.fit_predict("gb", tr, tr["y"], [va], GROUPS, CFG, 123)
    p2 = te.fit_predict("gb", tr, tr["y"], [va.assign(a=va["a"] + 99)], GROUPS, CFG, 123)
    assert np.allclose(p1[0], p2[0])                       # xác suất train không phụ thuộc validation
    assert np.allclose(te.fit_predict("lr", tr, tr["y"], [va], GROUPS, CFG, 1)[1],
                       te.fit_predict("lr", tr, tr["y"], [va], GROUPS, CFG, 1)[1])


def test_metrics_positive_and_negative_cases():
    y = np.array([1, 1, 0, 0, 0])
    perfect, worst = np.array([.9, .8, .3, .2, .1]), np.array([.1, .2, .3, .8, .9])
    assert te.pr_auc(y, perfect) == pytest.approx(1.0)
    assert te.pr_auc(y, worst) < 0.5
    assert te.precision_at_k(y, perfect, 2) == 1.0 and te.precision_at_k(y, worst, 2) == 0.0
    assert te.confusion(y, np.array([1, 0, 1, 0, 0])) == {"tp": 1, "fp": 1, "fn": 1, "tn": 2}
    assert np.isnan(te.pr_auc(np.zeros(3), np.ones(3)))


def test_choose_threshold_maximises_f1():
    y = np.array([1, 1, 0, 0])
    assert te.choose_threshold(y, np.array([.9, .6, .4, .1])) == pytest.approx(0.6)


def test_bootstrap_ci_contains_point_estimate_and_is_seeded():
    y = np.array([1, 0, 1, 0, 0, 1, 0, 0, 1, 0])
    s = np.array([.9, .2, .8, .3, .4, .7, .1, .5, .6, .2])
    b1 = te.bootstrap(y, {"m": s}, {"pr_auc": te.pr_auc}, 200, 7)
    b2 = te.bootstrap(y, {"m": s}, {"pr_auc": te.pr_auc}, 200, 7)
    assert np.array_equal(b1["m/pr_auc"], b2["m/pr_auc"])
    lo, hi = te.ci(b1["m/pr_auc"])
    assert lo <= te.pr_auc(y, s) <= hi


def test_cutoff_blocks_are_contiguous_in_time():
    d = data(30, 8)
    shuffled = d.sample(frac=1, random_state=0)
    b = te.cutoff_blocks(shuffled["cutoff"], 3)
    ordered = pd.Series(b, index=shuffled.index).loc[d.index]
    assert ordered.is_monotonic_increasing and set(b) == {0, 1, 2}


def test_blocked_oof_covers_every_row():
    d = data(60, 9)
    oof = te.blocked_oof("lr", d, d["y"], GROUPS, CFG, 1, 3)
    assert not np.isnan(oof).any()
