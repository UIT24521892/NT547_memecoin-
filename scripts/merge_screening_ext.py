"""Gộp kết quả sàng lọc nối tiếp (Solana, order >= 5000) vào screened.csv / ohlcv_day.csv chuẩn.

Vì sao: các script phân tích đều đọc `screening/<chain>/screened.csv` và `ohlcv_day.csv`; token A mới
(order >= 5000) nằm ở thư mục nối tiếp nên phải được ghi thêm vào đó. 5.000 dòng cũ giữ NGUYÊN BYTE
(bản sao bất biến `screened_r1.csv`, `ohlcv_day_r1.csv`); chỉ GHI THÊM dòng order >= 5000.
Chạy lại luôn dựng từ bản r1 + phần nối tiếp nên cho cùng kết quả.

Chạy: .venv/bin/python scripts/merge_screening_ext.py --chain solana --ext-dir data/interim/task2/screening/solana_ext_2026-12-04
"""
from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_header_rows(path: Path) -> tuple[str, list[str]]:
    """Trả (dòng tiêu đề, các dòng dữ liệu) dạng văn bản thô, giữ nguyên byte."""
    with path.open(encoding="utf-8", newline="") as handle:
        lines = handle.read().splitlines(keepends=True)
    return lines[0], lines[1:]


def merge(base_dir: Path, ext_dir: Path, from_order: int) -> dict[str, int]:
    """Dựng screened.csv và ohlcv_day.csv = bản r1 + phần order >= from_order của ext_dir."""
    for name in ("screened", "ohlcv_day"):
        r1 = base_dir / f"{name}_r1.csv"
        if not r1.exists():
            shutil.copy2(base_dir / f"{name}.csv", r1)
    s_head, s_rows = read_header_rows(base_dir / "screened_r1.csv")
    e_head, e_rows = read_header_rows(ext_dir / "screened.csv")
    if s_head != e_head:
        raise ValueError("Cột screened.csv khác nhau")
    new_rows, new_pools = [], set()
    for line in e_rows:
        rec = next(csv.DictReader([s_head, line]))
        if int(rec["order"]) >= from_order:
            new_rows.append(line)
            new_pools.add(rec["pool_address"])
    old_pools = {next(csv.DictReader([s_head, l]))["pool_address"] for l in s_rows}
    if new_pools & old_pools:
        raise ValueError("Pool trùng giữa phần cũ và phần nối tiếp")
    (base_dir / "screened.csv").write_text(s_head + "".join(s_rows) + "".join(new_rows), encoding="utf-8", newline="")
    o_head, o_rows = read_header_rows(base_dir / "ohlcv_day_r1.csv")
    x_head, x_rows = read_header_rows(ext_dir / "ohlcv_day.csv")
    if o_head != x_head:
        raise ValueError("Cột ohlcv_day.csv khác nhau")
    pool_col = o_head.strip().split(",").index("pool_address")
    add = [l for l in x_rows if next(csv.reader([l]))[pool_col] in new_pools]
    old_o_pools = {next(csv.reader([l]))[pool_col] for l in o_rows}
    if new_pools & old_o_pools:
        raise ValueError("Nến của pool mới trùng pool cũ")
    (base_dir / "ohlcv_day.csv").write_text(o_head + "".join(o_rows) + "".join(add), encoding="utf-8", newline="")
    return {"screened_old": len(s_rows), "screened_added": len(new_rows), "ohlcv_old": len(o_rows), "ohlcv_added": len(add)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", default="solana")
    parser.add_argument("--ext-dir", required=True, type=Path)
    parser.add_argument("--from-order", type=int, default=5000)
    args = parser.parse_args()
    print(merge(ROOT / "data/interim/task2/screening" / args.chain, ROOT / args.ext_dir, args.from_order))


if __name__ == "__main__":
    main()
