"""Đọc danh sách nhóm C để thu swap (dữ liệu giả lập, chỉ dùng trong test)."""
from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import pytest

from memecoin.collect.evm_swaps import decode_pool_logs
from memecoin.collect.group_c import SELECTED_C, evm_version, group_c_evm_pools, load_group_c
from memecoin.collect.swaps import V2_SWAP

from test_evm_swaps import FakeReader, MEME, make_log

COLUMNS = ["order", "chain", "symbol", "pool_address", "token_address", "dex", "cutoff", "split", "selected_group"]
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"


def write_selected(root: Path, rows: list[dict[str, str]]) -> None:
    path = root / SELECTED_C
    path.parent.mkdir(parents=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)


def row(order: int, chain: str, dex: str, split: str = "train", group: str = "C", pool: str = "") -> dict[str, str]:
    return {"order": str(order), "chain": chain, "symbol": f"t{order}", "pool_address": pool or f"0xPOOL{order}",
            "token_address": f"0xTOKEN{order}", "dex": dex, "cutoff": "2026-06-20", "split": split,
            "selected_group": group}


def test_load_group_c_filters_chain_group_split_and_sorts_by_order(tmp_path: Path) -> None:
    write_selected(tmp_path, [row(9, "solana", "raydium"), row(2, "solana", "pumpswap", "test"),
                              row(5, "ethereum", "uniswap_v2"), row(7, "solana", "raydium", group=""),
                              row(4, "solana", "raydium", "validation")])
    assert [r["order"] for r in load_group_c("solana", tmp_path)] == ["2", "4", "9"]   # bỏ dòng không phải C
    assert [r["order"] for r in load_group_c("solana", tmp_path, ("train", "validation"))] == ["4", "9"]
    assert load_group_c("base", tmp_path) == []


def test_load_group_c_rejects_row_without_cutoff(tmp_path: Path) -> None:
    bad = row(1, "solana", "raydium") | {"cutoff": ""}
    write_selected(tmp_path, [bad])
    with pytest.raises(ValueError):
        load_group_c("solana", tmp_path)


def test_evm_version_maps_known_dex_and_refuses_unknown() -> None:
    assert evm_version("shibaswap") == "v2" and evm_version("uniswap-v2-base") == "v2"
    assert evm_version("uniswap_v3") == "v3" and evm_version("uniswap-v4-ethereum") == "v4"
    with pytest.raises(ValueError):
        evm_version("sushiswap")   # chưa kiểm thì không đoán


def test_group_c_evm_pools_adds_version_quote_and_lowercases(tmp_path: Path) -> None:
    write_selected(tmp_path, [row(3, "ethereum", "uniswap_v3", pool="0xABC"), row(1, "ethereum", "shibaswap")])
    pools = group_c_evm_pools("ethereum", lambda r: "0xC02AAA" + r["order"], tmp_path)
    assert [p["version"] for p in pools] == ["v2", "v3"]
    assert pools[1]["pool_address"] == "0xabc" and pools[1]["quote_token"] == "0xc02aaa3"
    assert pools[0]["hooks"] == "" and pools[0]["selected_group"] == "C"


def test_quote_decimals_from_pool_scale_usdc_amounts() -> None:
    # Pool C ghép USDC (6 chữ số): MEME (0xbb..) > USDC (0xa0..) nên USDC là token0. Mua 5 USDC lấy 100 MEME.
    pool = {"pool_address": "0x" + "11" * 20, "token_address": MEME, "quote_token": USDC, "dex": "uniswap_v2",
            "version": "v2", "hooks": "", "quote_decimals": 6}
    swaps, unresolved, _ = decode_pool_logs(FakeReader(), pool, [make_log(V2_SWAP, [5_000_000, 0, 0, 100])],
                                            token_dec=0, partial=False)
    assert not unresolved and swaps[0]["side"] == "buy"
    assert Decimal(swaps[0]["amount_quote"]) == 5 and swaps[0]["amount_quote_raw"] == "5000000"
    # Không có quote_decimals (mẫu A/B): giữ 18 chữ số như cũ.
    swaps18, _, _ = decode_pool_logs(FakeReader(), pool | {"quote_decimals": None},
                                     [make_log(V2_SWAP, [5_000_000, 0, 0, 100])], token_dec=0, partial=False)
    assert Decimal(swaps18[0]["amount_quote"]) == Decimal("5E-12")
