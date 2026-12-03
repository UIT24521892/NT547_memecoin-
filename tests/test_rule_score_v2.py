"""Rule score bản 2: chọn cờ theo lift trên train, điểm âm/dương, ràng buộc cờ hành vi, không dùng validation."""
import numpy as np
import pandas as pd

from memecoin.model import rule_score_v2 as r2

CFG = {"min_flagged_train": 5, "min_abs_log_lift": 0.2231, "lift_prior_strength": 2, "max_flags": 6,
       "consistency_halves": 2, "logistic_C": 0.5, "cut_grid": [10, 20, 30, 40, 50, 60, 70, 80, 90],
       "cv_blocks": 3}
CANDS = [
    {"id": "beh", "feature": "f_beh", "op": ">=", "value": 1, "group": "tg", "kind": "behavior", "label": "hành vi {v:.0f}"},
    {"id": "noise", "feature": "f_noise", "op": ">=", "value": 1, "group": "tg", "kind": "behavior", "label": "nhiễu {v:.0f}"},
    {"id": "rare", "feature": "f_rare", "op": ">=", "value": 1, "group": "tg", "kind": "behavior", "label": "hiếm {v:.0f}"},
    {"id": "price", "feature": "f_price", "op": ">", "value": 1.0, "group": "vp", "kind": "price", "label": "giá {v:+.0%}"},
    {"id": "prot", "feature": "f_prot", "op": ">=", "value": 0.8, "group": "vp", "kind": "protective", "label": "giảm {v:.0%}"},
]


def make_train(n: int = 40) -> tuple[pd.DataFrame, pd.Series]:
    """Dữ liệu giả có sẵn: 'beh' bật ở 8 token (6 dương); 'prot' bật ở 8 token (0 dương); 'rare' 2 token; 'noise' bật đều."""
    rng = np.random.default_rng(0)
    y = np.zeros(n, dtype=int)
    y[:10] = 1                                         # 10 dương (25%)
    perm = rng.permutation(n)
    df = pd.DataFrame({"cutoff": pd.date_range("2026-06-09", periods=n, tz="UTC"),
                       "f_beh": 0.0, "f_noise": 0.0, "f_rare": 0.0, "f_price": 0.0, "f_prot": 0.0})
    y = y[perm]
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    df.loc[pos[:6], "f_beh"] = 1
    df.loc[neg[:2], "f_beh"] = 1
    df.loc[neg[2:10], "f_prot"] = 0.9
    df.loc[pos[:2], "f_rare"] = 1
    df.loc[np.r_[pos[:5], neg[:15]], "f_noise"] = 1    # tỷ lệ = nền: lift ~ 1
    return df, pd.Series(y)


def test_flag_selection_by_lift_and_min_count():
    df, y = make_train()
    st = r2.flag_stats(df, y, CANDS, CFG).set_index("id")
    assert st.loc["beh", "n_flagged"] == 8 and st.loc["beh", "lift"] > 1
    assert st.loc["prot", "lift"] < 1 and st.loc["prot", "n_pos_flagged"] == 0
    assert not st.loc["rare", "passes"]                 # chỉ 2 token < 5
    assert not st.loc["noise", "passes"]                # lift ~ 1
    assert not st.loc["price", "passes"]                # không token nào mang cờ
    assert set(r2.select_flags(st.reset_index(), 6)) == {"beh", "prot"}
    assert r2.select_flags(st.reset_index(), 1) == ["prot"] or r2.select_flags(st.reset_index(), 1) == ["beh"]


def test_points_signs_and_scale():
    df, y = make_train()
    card = r2.fit_scorecard(df, y, CANDS, CFG, 1)
    pts = {f["id"]: f["points"] for f in card.flags}
    assert pts["beh"] > 0 and pts["prot"] < 0
    assert sum(p for p in pts.values() if p > 0) in (99, 100, 101)       # cờ dương cộng ~100
    row = df.iloc[[0]].copy()
    row[["f_beh", "f_prot", "f_noise", "f_rare"]] = [0, 0.9, 0, 0]       # chỉ cờ âm bật
    assert card.score(row).iloc[0] == 0.0                                 # kẹp về 0
    row[["f_beh", "f_prot"]] = [1, 0.0]
    assert card.score(row).iloc[0] == pts["beh"]


def test_high_requires_behavior_flag():
    cards = r2.ScoreCard(flags=[
        {"id": "price", "feature": "f_price", "op": ">", "value": 1.0, "kind": "price", "group": "vp",
         "label": "giá {v:+.0%}", "points": 100, "coef": 1.0},
        {"id": "beh", "feature": "f_beh", "op": ">=", "value": 1, "kind": "behavior", "group": "tg",
         "label": "hành vi {v:.0f}", "points": 10, "coef": 0.1}])
    df = pd.DataFrame({"f_price": [3.0, 3.0], "f_beh": [0.0, 1.0]})
    sc, bh = cards.score(df), cards.behavior_ok(df)
    lv = r2.level(sc, bh, 20, 50)
    assert list(lv) == ["trung bình", "cao"]            # giá một mình (điểm 100) không đủ "cao"
    assert "(+100)" in cards.reasons(df).iloc[0] and "(+10)" in cards.reasons(df).iloc[1]


def test_validation_data_cannot_change_selection_coefs_or_cuts():
    """Hàm fit/chọn ngưỡng chỉ nhận train; truyền validation vào chấm điểm rồi xáo nhãn/feature validation không đổi gì."""
    df, y = make_train()
    rng = np.random.default_rng(5)
    val = df.sample(15, random_state=1).reset_index(drop=True)
    yv = pd.Series(rng.integers(0, 2, len(val)))
    card = r2.fit_scorecard(df, y, CANDS, CFG, 1)
    s_oof, b_oof = r2.oof_scores(df, y, CANDS, CFG, 1)
    cuts = r2.choose_cuts(s_oof, b_oof, y.to_numpy(), CFG["cut_grid"], 2.0, 1.0)
    sig = lambda c: [(f["id"], f["points"], f["coef"]) for f in c.flags]
    before = (sig(card), cuts)
    for trial in range(3):
        v2 = val.copy()
        v2["f_beh"] = rng.permutation(v2["f_beh"].to_numpy())          # xáo feature validation
        yv = pd.Series(rng.permutation(yv.to_numpy()))                 # xáo nhãn validation
        _ = card.score(v2), card.behavior_ok(v2)                       # chấm điểm validation (không fit)
        card_b = r2.fit_scorecard(df, y, CANDS, CFG, 1)
        so, bo = r2.oof_scores(df, y, CANDS, CFG, 1)
        cuts_b = r2.choose_cuts(so, bo, y.to_numpy(), CFG["cut_grid"], 2.0, 1.0)
        assert (sig(card_b), cuts_b) == before
    # đối chứng: xáo nhãn TRAIN thì cờ đổi
    card_c = r2.fit_scorecard(df, 1 - y, CANDS, CFG, 1)
    assert sig(card_c) != sig(card)


def test_price_pattern_flag_alone_cannot_make_high_and_zero_prior_rejected():
    card = r2.ScoreCard(flags=[{"id": "lpi", "feature": "f", "op": ">=", "value": 1, "kind": "price_pattern", "group": "vp",
                                "label": "LPI {v:.0f}", "points": 100, "coef": 1.0}])
    df = pd.DataFrame({"f": [2.0]})
    assert not card.behavior_ok(df).iloc[0]
    assert r2.level(card.score(df), card.behavior_ok(df), 20, 50).iloc[0] == "trung bình"
    import pytest
    d, y = make_train()
    with pytest.raises(ValueError):
        r2.flag_stats(d, y, CANDS, {**CFG, "lift_prior_strength": 0})


def test_choose_cuts_and_edge():
    y = np.array([1, 1, 0, 0, 0, 0])
    score = np.array([90, 70, 40, 30, 20, 10.0])
    cuts = r2.choose_cuts(score, np.ones(6, bool), y, CFG["cut_grid"], 2.0, 1.0)
    assert cuts["high_cut"] == 70 and not cuts["edge"]["high"] and cuts["medium_cut"] < 70
    # không có cờ hành vi: F1 = 0 ở mọi ngưỡng -> báo degenerate
    cuts0 = r2.choose_cuts(score, np.zeros(6, bool), y, CFG["cut_grid"], 2.0, 1.0)
    assert cuts0["degenerate_high"] and cuts0["edge"]["high"]


def test_oof_does_not_use_held_out_block():
    df, y = make_train()
    s1, _ = r2.oof_scores(df, y, CANDS, CFG, 1)
    y2 = y.copy()
    blocks = (np.arange(len(df)) * 3 // len(df))
    y2[blocks == 0] = 1 - y2[blocks == 0]                # đảo nhãn khối 0
    s2, _ = r2.oof_scores(df, y2, CANDS, CFG, 1)
    assert np.array_equal(s1[blocks == 0], s2[blocks == 0])   # điểm khối 0 không phụ thuộc nhãn khối 0
