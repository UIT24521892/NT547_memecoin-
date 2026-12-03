"""Giải mã lại swap Solana từ cache sau khi sửa bộ đọc, KHÔNG gọi mạng (không tốn credit).

Vì sao cần: bộ đọc `memecoin.collect.solana_swaps` sửa 2026-12-02 (PDA không phải trader; kho Raydium chỉ
tính trong lệnh của pool). Giao dịch đã thu nằm sẵn trong cache Helius nên chỉ cần đọc lại và giải mã lại.

Cách giữ đúng tập giao dịch đã thu: đọc lại đúng số trang đã đọc lúc thu (`ceil(transactions / 100)`),
cùng chiều đọc ghi trong manifest (`desc` từ 20/11; trống = cách cũ 19/11, đọc xuôi). Token chạm trần vẫn
giữ `cap` swap sát cutoff nhất như bộ thu. Cột manifest được cập nhật: số swap, số giao dịch bị bỏ theo lý do,
số dòng theo `trader_status`; các cột về lượt thu (lần gọi, credit, thời điểm thu) giữ nguyên.

Chạy:   .venv/bin/python scripts/redecode_solana_swaps.py [--group-c] [--backup-dir DIR]
Trước khi ghi đè, file cũ được chép sang `--backup-dir` (mặc định `<thư mục>_before_reader_fix_2026-12-02`).
"""
from __future__ import annotations

import argparse
import csv
import math
import shutil
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.solana import HeliusReader  # noqa: E402
from memecoin.collect.solana_swaps import FIELDS, SKIP_REASONS, decode_swap  # noqa: E402

STATUSES = ("exact_signer", "exact_not_signer", "route_signer_assumed", "fee_payer_assumed", "unclear")


def redecode_token(helius: HeliusReader, m: dict[str, str], cap: int) -> tuple[list[dict], Counter, Counter]:
    """Đọc lại đúng các trang đã thu của một token (chỉ cache) và giải mã bằng bộ đọc hiện tại."""
    pages = max(1, math.ceil(int(m["transactions"]) / 100))
    order = "desc" if m.get("sort_order") == "desc" else "asc"
    records, _ = helius.history(m["pool_address"], int(m["window_start"]), int(m["window_end_exclusive"]),
                                page_size=100, max_pages=pages, max_transactions=10 ** 9, sort_order=order)
    skips: Counter = Counter()
    rows = []
    for rec in records:
        res = decode_swap(rec["transaction"], m["pool_address"], m["token_address"],
                          collected_at=rec["collected_at"], raw_ref=rec["raw_ref"])
        if res.row:
            rows.append(res.row)
        else:
            skips[res.reason] += 1
    rows.sort(key=lambda r: (r["block_time"], r["tx_hash"]))
    if m["swaps_partial"] == "True" and len(rows) > cap:
        rows = rows[-cap:]   # như bộ thu: giữ `cap` swap sát cutoff nhất
    return rows, skips, Counter(r["trader_status"] for r in rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--group-c", action="store_true", help="nhóm C: data/interim/solana_swaps_c/")
    ap.add_argument("--backup-dir", type=Path)
    args = ap.parse_args()
    out_dir = ROOT / ("data/interim/solana_swaps_c" if args.group_c else "data/interim/solana_swaps")
    backup = args.backup_dir or out_dir.with_name(out_dir.name + "_before_reader_fix_2026-12-02")
    full_config = yaml.safe_load((ROOT / "configs/chains.yaml").read_text(encoding="utf-8"))
    helius = HeliusReader(HttpClient(ROOT, "helius", 10, offline=True, max_requests=1), full_config["solana"])
    manifest_path = out_dir / "manifest.csv"
    manifest = list(csv.DictReader(manifest_path.open(encoding="utf-8")))
    fields = list(manifest[0].keys()) + [f"trader_{s}" for s in STATUSES if f"trader_{s}" not in manifest[0]]
    if "decoded_with" not in fields:
        fields.append("decoded_with")

    if not backup.exists():
        shutil.copytree(out_dir, backup)
        print(f"Đã chép bản cũ sang {backup}")

    cap = int(full_config["common"]["swap_cap_per_token"])
    totals: Counter = Counter()
    for m in manifest:
        try:
            rows, skips, status = redecode_token(helius, m, cap)
        except CollectionError as exc:
            print(f"{m['pool_address'][:8]}: LỖI (giữ file cũ) {exc}", flush=True)
            totals["errors"] += 1
            continue
        with (out_dir / f"{m['pool_address']}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        old_swaps = int(m["swaps"])
        m["swaps"] = len(rows)
        m.update({f"skip_{r}": skips.get(r, 0) for r in SKIP_REASONS})
        m["trader_fee_payer_assumed"] = status.get("fee_payer_assumed", 0)
        m.update({f"trader_{s}": status.get(s, 0) for s in STATUSES})
        m["decoded_with"] = "reader_fix_2026-12-02"
        totals["tokens"] += 1
        totals["swaps_old"] += old_swaps
        totals["swaps_new"] += len(rows)
        totals.update({f"trader_{s}": status.get(s, 0) for s in STATUSES})
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(manifest)
    print(dict(totals))
    return 1 if totals["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
