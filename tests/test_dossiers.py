"""Kiểm tra scripts/make_dossiers.py: tóm tắt ví (ca tính tay), trích hash tx từ link, hồ sơ trung lập và báo dữ liệu thiếu."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

_spec = importlib.util.spec_from_file_location("make_dossiers", Path(__file__).resolve().parents[1] / "scripts" / "make_dossiers.py")
md = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(md)

D1 = pd.Timestamp("2026-01-01", tz="UTC")


def _swaps():
    t = lambda h: pd.Timestamp(f"2026-01-01 {h}", tz="UTC")  # noqa: E731
    rows = [
        ("a", t("01:00"), "A", "buy", 2.0), ("a", t("01:00"), "A", "buy", 2.0),     # trùng tx: tính một lần
        ("b", t("02:00"), "A", "sell", 1.0), ("c", t("03:00"), "B", "buy", 1.0), ("d", t("04:00"), "C", "sell", 0.5),
        ("e", pd.Timestamp("2026-01-02 01:00", tz="UTC"), "D", "buy", 9.0),         # ngoài cửa sổ
    ]
    return pd.DataFrame(rows, columns=["tx_hash", "block_time", "trader", "side", "amount_quote"])


def test_wallet_summary_hand_case():
    # 5 log trong cửa sổ (giao dịch `a` có 2 log Swap: KHÔNG gộp), 4 giao dịch duy nhất, ví A, B, C
    s = md.wallet_summary(_swaps(), D1, D1 + pd.Timedelta(days=1))
    assert (s["n_swaps"], s["n_tx"], s["n_wallets"], s["n_buy"], s["n_sell"]) == (5, 4, 3, 3, 2)
    assert s["buy_quote"] == pytest.approx(5.0) and s["sell_quote"] == pytest.approx(1.5)   # mua 2+2+1, bán 1+0,5
    assert s["buy_ratio_count"] == pytest.approx(3 / 5)
    assert s["buy_ratio_volume"] == pytest.approx(5.0 / 6.5)
    assert s["top3_share"] == pytest.approx(1.0)
    w = s["wallets"].set_index("trader")
    assert list(s["wallets"]["trader"]) == ["A", "B", "C"]            # volume 5,0; 1,0; 0,5
    assert w.loc["A", "net_quote"] == pytest.approx(3.0)              # mua 4,0 - bán 1,0
    assert w.loc["A", "balance"] == pytest.approx(0.25)               # min/max = 1/4
    assert w.loc["B", "balance"] == 0 and w.loc["C", "balance"] == 0  # chỉ một chiều
    assert w.loc["A", "share"] == pytest.approx(5.0 / 6.5)
    d = s["daily"].iloc[0]
    assert d["day"] == "2026-01-01" and d["n_swaps"] == 5 and d["n_tx"] == 4 and d["n_wallets"] == 3


def test_wallet_summary_balanced_wallet_and_empty_window():
    # ví X mua 1,0 và bán 1,0 trong ngày: cân bằng 1,0 (dấu hiệu mô tả, không phải kết luận)
    sw = pd.DataFrame({"tx_hash": ["1", "2"], "block_time": [D1, D1 + pd.Timedelta(hours=1)], "trader": ["X", "X"],
                       "side": ["buy", "sell"], "amount_quote": [1.0, 1.0]})
    assert md.wallet_summary(sw, D1, D1 + pd.Timedelta(days=1))["wallets"].iloc[0]["balance"] == pytest.approx(1.0)
    s = md.wallet_summary(sw, D1 + pd.Timedelta(days=5), D1 + pd.Timedelta(days=6))
    assert s["n_swaps"] == 0 and s["wallets"].empty


def test_links_use_hash_not_double_url():
    row = pd.Series({"chain": "base", "token_address": "0xt", "pool_address": "0x" + "a" * 64, "links":
                     "token=https://basescan.org/token/0xt ; pool_id_v4=0xaa ; tx1=https://basescan.org/tx/0xh1"})
    text = md.section_links(row, ["0xw"], ["0xh2"])
    assert "https://basescan.org/tx/0xh1" in text and "tx/https://" not in text
    assert "không có trang địa chỉ" in text and "0xh2" in text


def _row(**kw):
    base = {"sample_id": "Stest01", "chain": "solana", "token_address": "TOK", "pool_address": "POOL", "group": "B",
            "cutoff": "2026-06-17", "event_day": "2026-06-13", "win_start": "2026-06-13", "win_end": "2026-06-14",
            "question": "wash_trading", "facts": "Ngày 2026-06-13: số liệu trung lập", "links": "",
            # các cột KHÔNG được xuất hiện trong hồ sơ:
            "stratum": "STRATUM_BI_MAT", "evidence": "EVIDENCE_BI_MAT", "tool_note": "TOOLNOTE_BI_MAT", "model_score": "0.987",
            "model_flag": "1", "assigned_to": "both", "event_type": "wash_event"}
    base.update(kw)
    return pd.Series(base)


def test_dossier_is_neutral_and_reports_missing(monkeypatch):
    monkeypatch.setattr(md, "load_swaps", lambda *a: None)
    monkeypatch.setattr(md, "load_candles", lambda *a: (pd.DataFrame(), pd.DataFrame()))
    monkeypatch.setattr(md, "read_filtered", lambda *a: pd.DataFrame())
    monkeypatch.setattr(md, "load_dex", lambda *a: "pumpswap")
    text, missing = md.dossier(_row())
    for secret in ("STRATUM_BI_MAT", "EVIDENCE_BI_MAT", "TOOLNOTE_BI_MAT", "0.987", "strong_positive", "wash_event"):
        assert secret not in text
    assert "Dữ liệu không có" in text and any("swap" in m for m in missing) and any("creator" in m for m in missing)
    assert "https://solscan.io/token/TOK" in text


def test_dossier_wallet_section_with_data(monkeypatch):
    sw = _swaps().assign(quote_name="SOL")
    sw["block_time"] = sw["block_time"] - pd.Timedelta(days=0)
    monkeypatch.setattr(md, "load_swaps", lambda *a: sw)
    monkeypatch.setattr(md, "load_candles", lambda *a: (pd.DataFrame(), pd.DataFrame()))
    monkeypatch.setattr(md, "read_filtered", lambda *a: pd.DataFrame())
    monkeypatch.setattr(md, "load_dex", lambda *a: "x")
    text, _ = md.dossier(_row(win_start="2026-01-01", win_end="2026-01-02", event_day="2026-01-01", cutoff="2026-01-05"))
    assert "Số log swap: 5 (4 giao dịch duy nhất" in text and "số ví duy nhất: 3" in text and "Top 3 ví theo volume" in text
    assert "https://solscan.io/account/A" in text


def test_liquidity_section_states_cutoff_and_after_cutoff_missing(monkeypatch):
    monkeypatch.setattr(md, "read_filtered", lambda *a: pd.DataFrame())
    row = _row(chain="base", question="rug_pull", cutoff="2026-06-10", win_start="2026-06-12", win_end="2026-06-13")
    missing: list[str] = []
    text = md.section_liquidity(row, missing)
    assert "snapshot_time = cutoff" in text and "tại thời điểm thu" not in text
    assert "không có sự kiện thanh khoản sau cutoff trong dữ liệu đã thu" in missing
    missing2: list[str] = []
    md.section_liquidity(_row(chain="base", question="wash_trading", cutoff="2026-06-20", win_start="2026-06-12", win_end="2026-06-13"), missing2)
    assert "không có sự kiện thanh khoản sau cutoff trong dữ liệu đã thu" not in missing2


def test_percent_format():
    assert md.pf("0.9966419399672899") == "99.66%" and md.pf("1.4e-17") == "0%" and md.pf("") == "n/a"


def test_main_refuses_overwrite_without_force(tmp_path, monkeypatch):
    out = tmp_path / "dossiers"
    out.mkdir()
    (out / "Sx.md").write_text("cũ")
    sample = tmp_path / "s.csv"
    pd.DataFrame({"sample_id": ["Sx"]}).to_csv(sample, index=False)
    monkeypatch.setattr("sys.argv", ["make_dossiers.py", "--sample", str(sample), "--out", str(out)])
    with pytest.raises(SystemExit):
        md.main()
    assert (out / "Sx.md").read_text() == "cũ"
