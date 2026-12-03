"""Tìm giao dịch tạo token (pump.fun) và ví creator cho token Solana đã chọn. Xem docs/FEATURES.md Mục 3.5.

Làm gì: với mỗi token, hỏi Helius `getTransactionsForAddress(mint, sortOrder=asc, limit=1)` trong khoảng
[0, thời điểm migration] → giao dịch thành công sớm nhất có tham chiếu mint, tức giao dịch tạo mint. Ví creator =
người ký đầu tiên (fee payer). Kiểm: log có "Instruction: Create" và có chương trình pump.fun trong giao dịch.
Mỗi token 1 lần gọi (Helius tính 10 credit/lần cho ≤ 100 giao dịch, docs đọc 2026-12-01). Có cache: chạy lại
không tốn thêm.

Chạy:   .venv/bin/python scripts/collect_solana_creator.py [--limit 1] [--offline]
Đầu ra: data/interim/solana_creator/creators.csv, run.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import utc_now  # noqa: E402
from memecoin.collect.http import HttpClient  # noqa: E402
from memecoin.collect.solana import HeliusReader  # noqa: E402
from memecoin.collect.solana_swaps import signers  # noqa: E402

OUT = ROOT / "data/interim/solana_creator"
PUMP_FUN = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
FIELDS = ["token_address", "pool_address", "split", "selected_group", "migration_time", "create_signature", "create_time",
          "creator", "n_signers", "is_pump_create", "status", "source", "collected_at", "raw_ref"]


def load_tokens() -> list[dict[str, str]]:
    """Token A/B Solana kèm thời điểm migration (`created_at` của pool trong danh sách ứng viên)."""
    selected = list(csv.DictReader((ROOT / "data/interim/task2/screening/solana/selected.csv").open(encoding="utf-8")))
    created = {r["pool_address"]: r["created_at"] for r in
               csv.DictReader((ROOT / "data/interim/task2/candidates/solana/pool_candidates.csv").open(encoding="utf-8"))}
    return [dict(r, migration_time=created[r["pool_address"]]) for r in selected if r["selected_group"] in ("A", "B")]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, help="Chỉ N token đầu (chạy thử)")
    parser.add_argument("--offline", action="store_true", help="Chỉ đọc cache")
    parser.add_argument("--max-requests", type=int, default=200)
    args = parser.parse_args()
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    config = yaml.safe_load((ROOT / "configs/chains.yaml").read_text(encoding="utf-8"))["solana"]
    client = HttpClient(ROOT, "helius", config["rpc"]["max_requests_per_second"], max_requests=args.max_requests,
                        offline=args.offline)
    helius = HeliusReader(client, config)
    tokens = load_tokens()[: args.limit] if args.limit else load_tokens()
    rows = []
    for i, token in enumerate(tokens, 1):
        import pandas as pd
        end = int(pd.Timestamp(token["migration_time"]).timestamp()) + 1
        records, meta = helius.history(token["token_address"], 0, end, page_size=1, max_pages=1, max_transactions=1,
                                       sort_order="asc")
        row = {key: token.get(key, "") for key in FIELDS}
        if not records:
            row["status"] = f"no_transaction:{meta['stop_reason']}:{meta['error'] or ''}"
        else:
            record = records[0]
            tx = record["transaction"]
            keys = tx["transaction"]["message"]["accountKeys"]
            keys = [k["pubkey"] if isinstance(k, dict) else k for k in keys]
            logs = tx["meta"].get("logMessages") or []
            who = signers(tx)
            row.update({"create_signature": record["signature"],
                        "create_time": pd.Timestamp(tx["blockTime"], unit="s", tz="UTC").isoformat(),
                        "creator": who[0] if who else "", "n_signers": len(who),
                        "is_pump_create": PUMP_FUN in keys and any("Instruction: Create" in line for line in logs),
                        "status": "ok", "source": "helius", "collected_at": record["collected_at"],
                        "raw_ref": record["raw_ref"]})
        rows.append(row)
        print(f"[{i}/{len(tokens)}] {token['token_address'][:10]} {row['status']} creator={row['creator'][:10]} "
              f"pump_create={row['is_pump_create']} create={row['create_time']}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "creators.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    report = {"created_at": utc_now(), "tokens": len(rows), "ok": sum(r["status"] == "ok" for r in rows),
              "pump_create": sum(r["is_pump_create"] is True for r in rows), "network_requests": client.network_requests}
    (OUT / "run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
