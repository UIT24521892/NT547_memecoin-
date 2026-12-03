"""Kiểm tra cách chạy indicator cho nhóm C (--group-c): chọn đúng token C và từ chối split test."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.skipif(not (ROOT / "data/interim/task2/screening/group_c/selected_c.csv").exists(), reason="chưa có dữ liệu nhóm C")
def test_wash_group_c_selects_only_c_train_validation() -> None:
    mod = _load("run_wash_trading")
    mod.GROUP_C = True
    sel = mod.load_selection(["train", "validation"])
    assert len(sel) > 0
    assert set(sel["selected_group"]) == {"C"}
    assert set(sel["split"]) <= {"train", "validation"}


@pytest.mark.skipif(not (ROOT / "data/interim/task2/screening/group_c/selected_c.csv").exists(), reason="chưa có dữ liệu nhóm C")
def test_lpi_group_c_tokens_only_c() -> None:
    tok = _load("run_lpi").load_tokens(only_c=True)
    assert set(tok["group"]) == {"C"}


@pytest.mark.parametrize("script", ["run_wash_trading.py", "run_lpi.py"])
def test_group_c_refuses_test_split(script: str) -> None:
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--group-c", "--splits", "test"],
                       capture_output=True, text=True)
    assert r.returncode != 0
