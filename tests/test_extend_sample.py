"""Test mở rộng mẫu (scripts/extend_sample.py) trên dữ liệu giả nhỏ."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("extend_sample", ROOT / "scripts" / "extend_sample.py")
es = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(es)


def row(order, token, split="train", active="True", group=""):
    return {"order": str(order), "token_address": token, "split": split, "active": active, "selected_group": group}


SCREENED = [
    row(0, "old_b", group="B"),
    row(1, "t_dead", active="False"),          # không còn hoạt động → không lấy
    row(5, "t_late", split="test"),
    row(2, "t_gap", split="gap"),              # ngoài tập → không lấy
    row(3, "t_train"),
    row(4, "t_val", split="validation"),
]


def test_eligible_unused_theo_thu_tu_va_bo_token_cu():
    got = [r["token_address"] for r in es.eligible_unused(SCREENED, {"old_b"})]
    assert got == ["t_train", "t_val", "t_late"]


def test_pick_all_va_theo_tap():
    cands = es.eligible_unused(SCREENED, {"old_b"})
    assert len(es.pick_extra_b(cands, "all")) == 3
    got = es.pick_extra_b(cands, {"train": 1, "validation": 0, "test": 1})
    assert [r["token_address"] for r in got] == ["t_train", "t_late"]


def test_pick_thieu_thi_bao_loi():
    cands = es.eligible_unused(SCREENED, {"old_b"})
    with pytest.raises(ValueError):
        es.pick_extra_b(cands, {"train": 2})


def test_build_giu_nguyen_mau_cu_va_gan_dot():
    old = [row(0, "old_b", group="B")]
    extra = [row(3, "t_train")]
    out = es.build(old, extra, {"t_train": "B"})
    assert out[0]["sample_round"] == "r1" and out[0]["selected_group"] == "B"
    assert out[1]["sample_round"] == "ext_2026-12-04" and out[1]["selected_group"] == "B"


def test_pick_extra_a_chi_lay_pool_moi():
    ext = [row(10, "a_old", group="A"), row(6000, "a_new", group="A"), row(6001, "b_new", group="B")]
    got = es.pick_extra_a(ext, 5000, set())
    assert [r["token_address"] for r in got] == ["a_new"]
