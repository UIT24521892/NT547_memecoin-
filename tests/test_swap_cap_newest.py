"""Trần swap theo phương án 3 (sinh viên chốt 2026-11-20).

Trần đếm swap thật và đọc từ cutoff lùi về, nên khi chạm trần thì phần bị thiếu là đầu cửa sổ,
không phải các ngày sát cutoff. Dữ liệu giả lập nằm trong file này.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from memecoin.collect.common import midnight
from memecoin.collect.evm_swaps import fetch_swap_logs
from memecoin.collect.solana import HeliusReader
from memecoin.collect.swaps import V2_SWAP
from test_collectors import Pages, tx
from test_evm_swaps import CHAIN_CFG, LogReader, make_log, pool

CONFIG = {"rpc": {"key_env": "FAKE_KEY", "base_url": "https://example.test"},
          "max_supported_transaction_version": 1, "max_transactions_per_token": 2}


def test_helius_desc_cap_dem_swap_that() -> None:
    # Ca dương: 4 giao dịch, chỉ "s*" là swap thật; trần 2 swap → đọc đủ 2 trang rồi dừng `swap_cap`.
    stamp = midnight("2026-11-01")
    client = Pages([{"result": {"data": [tx("s1", stamp + 50), tx("bot1", stamp + 40)], "paginationToken": "p1"}},
                    {"result": {"data": [tx("bot2", stamp + 30), tx("s2", stamp + 20)], "paginationToken": "p2"}},
                    {"result": {"data": [tx("s3", stamp + 10)], "paginationToken": None}}])
    reader = HeliusReader(client, dict(CONFIG))
    records, report = reader.history("pool", stamp, stamp + 86400, sort_order="desc",
                                     count_if=lambda t: t["transaction"]["signatures"][0].startswith("s"))
    assert [r["signature"] for r in records] == ["s1", "bot1", "bot2", "s2"]
    assert report["counted"] == 2 and report["stop_reason"] == "swap_cap" and report["swaps_partial"]
    assert client.requests[0][1]["sortOrder"] == "desc"
    assert client.requests[0][1]["limit"] == 100   # đếm theo điều kiện thì xin trọn trang


def test_helius_mac_dinh_giu_hanh_vi_cu() -> None:
    # Ca âm: không truyền tuỳ chọn mới → asc, trần đếm mọi giao dịch như trước (discovery dùng cách này).
    stamp = midnight("2026-11-01")
    client = Pages([{"result": {"data": [tx("a", stamp), tx("b", stamp + 1)], "paginationToken": "p"}}])
    reader = HeliusReader(client, dict(CONFIG))
    _, report = reader.history("pool", stamp, stamp + 86400)
    assert client.requests[0][1]["sortOrder"] == "asc" and client.requests[0][1]["limit"] == 2
    assert report["stop_reason"] == "transaction_cap" and report["cap_basis"] == "transactions"


def test_helius_du_cua_so_thi_khong_partial() -> None:
    # Ca âm: số swap dưới trần và hết dữ liệu → đủ cửa sổ.
    stamp = midnight("2026-11-01")
    client = Pages([{"result": {"data": [tx("s1", stamp + 5)], "paginationToken": None}}])
    reader = HeliusReader(client, dict(CONFIG))
    _, report = reader.history("pool", stamp, stamp + 86400, sort_order="desc", count_if=lambda t: True)
    assert not report["swaps_partial"] and report["stop_reason"] == "provider_exhausted"


def _evm_logs(day: date, count: int) -> list[dict[str, Any]]:
    base_block = midnight(day) // 1000
    logs = []
    for i in range(count):
        # Mã giao dịch gắn với block để log của các ngày khác nhau không trùng khoá (tx, logIndex).
        log = make_log(V2_SWAP, [5, 0, 0, 100], block=base_block + i * 5, index=i,
                       tx=f"0x{base_block + i * 5:064x}")
        log["timeStamp"] = hex(midnight(day) + 100)
        logs.append(log)
    return logs


def test_evm_cham_tran_giu_swap_moi_nhat() -> None:
    # Ca dương: 6 swap, trần 2 → giữ 2 swap có block lớn nhất (sát cutoff), vẫn xếp tăng dần.
    day = date(2026, 6, 15)
    reader = LogReader(_evm_logs(day, 6))
    got, info = fetch_swap_logs(reader, pool("v2"), CHAIN_CFG, [(day, day)], cap=2)  # type: ignore[arg-type]
    blocks = [int(x["blockNumber"], 16) for x in got]
    newest = sorted(int(x["blockNumber"], 16) for x in _evm_logs(day, 6))[-2:]
    assert blocks == newest and info["swaps_partial"] and info["cap_order"] == "newest_first"


def test_evm_doc_tu_dai_muon_nhat_truoc() -> None:
    # Hai dải ngày: dải muộn được đọc trước; chạm trần thì dải sớm bị thiếu, không phải dải muộn.
    early, late = date(2026, 6, 10), date(2026, 6, 15)
    reader = LogReader(_evm_logs(early, 3) + _evm_logs(late, 3))
    got, info = fetch_swap_logs(reader, pool("v2"), CHAIN_CFG, [(early, early), (late, late)], cap=3)  # type: ignore[arg-type]
    late_blocks = {int(x["blockNumber"], 16) for x in _evm_logs(late, 3)}
    assert {int(x["blockNumber"], 16) for x in got} == late_blocks and info["swaps_partial"]
    assert reader.requests[0][0] >= midnight(late) // 1000


def test_evm_cach_cu_van_dung_duoc() -> None:
    # Ca âm: newest_first=False giữ phần đầu như trước (để tái lập dữ liệu cũ).
    day = date(2026, 6, 15)
    reader = LogReader(_evm_logs(day, 6))
    got, info = fetch_swap_logs(reader, pool("v2"), CHAIN_CFG, [(day, day)], cap=2,  # type: ignore[arg-type]
                                newest_first=False)
    oldest = sorted(int(x["blockNumber"], 16) for x in _evm_logs(day, 6))[:2]
    assert [int(x["blockNumber"], 16) for x in got] == oldest and info["cap_order"] == "oldest_first"
