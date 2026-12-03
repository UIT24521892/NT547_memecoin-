"""Kiểm tra scripts/make_warmup.py: 2 ca làm nóng nằm ngoài sample.csv, thuộc train, không ghi vào validation/dossiers."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("make_warmup", ROOT / "scripts" / "make_warmup.py")
mw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mw)

pytestmark = pytest.mark.skipif(not (ROOT / "validation" / "sample.csv").exists(), reason="chưa có validation/sample.csv")


def test_candidates_outside_sample_and_train():
    d = mw.candidates()
    used = set(pd.read_csv(ROOT / "validation" / "sample.csv", dtype=str)["token_address"])
    assert len(d) > 0
    assert not set(d["token_address"]) & used
    assert set(d["split"]) == {"train"} and set(d["group"]) <= {"A", "B"}


def test_refuses_to_write_into_real_dossiers(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(ROOT / "validation" / "dossiers")])
    with pytest.raises(SystemExit):
        mw.main()
