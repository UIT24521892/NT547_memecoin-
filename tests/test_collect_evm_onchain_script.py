"""Phần ghi kết quả của scripts/collect_evm_onchain.py: không để lại hàng cũ, cờ contract theo đúng cutoff."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "collect_evm_onchain.py"
spec = importlib.util.spec_from_file_location("collect_evm_onchain_script", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

A, B = "0x" + "a1" * 20, "0x" + "b2" * 20


def _snap_row(token: str, quality: str) -> dict:
    return dict.fromkeys(script.SNAP_FIELDS, "") | {"token_address": token, "address": "0x" + "11" * 20, "quality": quality}


def _read(path: Path) -> list[dict]:
    return list(csv.DictReader(path.open(encoding="utf-8")))


def test_merge_csv_thay_hàng_của_token_và_giữ_token_khác(tmp_path: Path) -> None:
    path = tmp_path / "holder_snapshots.csv"
    script.merge_csv(path, script.SNAP_FIELDS, [_snap_row(A, "exact"), _snap_row(B, "exact")], {A, B})
    script.merge_csv(path, script.SNAP_FIELDS, [_snap_row(A, "approx")], {A})
    assert sorted((r["token_address"], r["quality"]) for r in _read(path)) == [(A, "approx"), (B, "exact")]


def test_token_lỗi_ở_lượt_sau_bị_gỡ_khỏi_bảng_gộp(tmp_path: Path) -> None:
    """Ca dương: token A lỗi → hàng `exact` cũ của A biến mất. Ca âm: hàng của B không bị đụng."""
    path = tmp_path / "holder_snapshots.csv"
    script.merge_csv(path, script.SNAP_FIELDS, [_snap_row(A, "exact"), _snap_row(B, "exact")], {A, B})
    script.drop_token_outputs(tmp_path, A, {"token_address": A, "status": "error: thử"})
    assert [r["token_address"] for r in _read(path)] == [B]
    assert json.loads((tmp_path / "tokens" / A / "manifest.json").read_text(encoding="utf-8"))["status"] == "error: thử"
    assert not (tmp_path / "lp_summary.csv").exists()  # bảng chưa có thì không tạo bảng rỗng


def test_contract_tạo_sau_cutoff_không_được_gắn_cờ() -> None:
    cache = {A: 1_000, B: None}
    assert script.contract_at(cache, A, 1_000) and script.contract_at(cache, A, 2_000)
    assert not script.contract_at(cache, A, 999)   # tại cutoff vẫn là ví thường
    assert not script.contract_at(cache, B, 2_000)  # không có bản ghi tạo contract
