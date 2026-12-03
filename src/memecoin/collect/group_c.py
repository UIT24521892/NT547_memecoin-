"""Đọc danh sách nhóm C (`selected_c.csv`) để thu swap theo cùng quy tắc với nhóm A/B.

Làm gì: lọc token nhóm C của một chuỗi theo thứ tự `order` (thứ tự xáo ngẫu nhiên lúc chọn C), và với EVM
đổi tên sàn của GeckoTerminal (cột `dex`) sang phiên bản pool mà bộ đọc log Swap hiểu (v2/v3/v4).
Vì sao: `selected_c.csv` do `scripts/select_group_c.py` ghi, khác cột với `selected.csv` của A/B (không có
`version`, không có quote token). Nhóm C chỉ dùng đo false positive (PLAN 4.1); sinh viên quyết định
2026-12-02 thu swap 7 ngày lịch kết thúc ở cutoff cho cả 3 tập, ghi ra thư mục riêng để không đụng A/B.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Callable

from .common import ROOT

SELECTED_C = "data/interim/task2/screening/group_c/selected_c.csv"

# Tên sàn GeckoTerminal → phiên bản pool. ShibaSwap là fork SushiSwap/Uniswap V2: cùng chữ ký sự kiện
# Swap(address,uint256,uint256,uint256,uint256,address); kiểm lại bằng việc log đúng topic V2 có mặt ở pool
# và giải mã/đối chiếu Transfer được (xem báo cáo chạy 2026-12-02).
DEX_VERSION = {
    "uniswap_v2": "v2", "uniswap-v2-base": "v2", "shibaswap": "v2",
    "uniswap_v3": "v3", "uniswap-v3-base": "v3",
    "uniswap-v4-ethereum": "v4", "uniswap-v4-base": "v4",
}


def load_group_c(chain: str, root: Path = ROOT, splits: tuple[str, ...] | None = None) -> list[dict[str, str]]:
    """Token nhóm C của `chain` (tuỳ chọn lọc theo tập), sắp theo `order`; không có dòng nào thì trả rỗng."""
    rows = [r for r in csv.DictReader((root / SELECTED_C).open(encoding="utf-8"))
            if r["chain"] == chain and r["selected_group"] == "C" and (splits is None or r["split"] in splits)]
    for r in rows:
        if not r["pool_address"] or not r["cutoff"] or not r["split"]:
            raise ValueError(f"Dòng nhóm C thiếu pool/cutoff/split: {r.get('symbol')} {r.get('token_address')}")
    rows.sort(key=lambda r: int(r["order"]))
    return rows


def evm_version(dex: str) -> str:
    """Phiên bản pool từ tên sàn; sàn chưa kiểm thì báo lỗi, không đoán."""
    if dex not in DEX_VERSION:
        raise ValueError(f"Sàn {dex!r} chưa được kiểm cho bộ đọc swap EVM.")
    return DEX_VERSION[dex]


def group_c_evm_pools(chain: str, quote_of: Callable[[dict[str, str]], str],
                      root: Path = ROOT) -> list[dict[str, Any]]:
    """Pool nhóm C dạng `load_pools` của A/B (có `version`, `quote_token`, `hooks`).

    `quote_of(row)` trả địa chỉ quote token của pool (script lấy từ cache GeckoTerminal `token_pools`,
    test truyền hàm giả). `hooks` để trống vì nguồn này không cho biết hook của pool V4.
    """
    pools = []
    for row in load_group_c(chain, root):
        pools.append(dict(row, pool_address=row["pool_address"].lower(), token_address=row["token_address"].lower(),
                          version=evm_version(row["dex"]), quote_token=quote_of(row).lower(), hooks=""))
    return pools
