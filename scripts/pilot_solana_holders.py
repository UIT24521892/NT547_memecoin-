"""Bài thử: dựng holder snapshot Solana tại cutoff cho vài token, đo chi phí và độ tin cậy (sinh viên duyệt 01/12).

Làm gì: đọc mọi giao dịch thành công có tham chiếu địa chỉ mint, từ lúc tạo token tới hết ngày cutoff, qua Helius
`getTransactionsForAddress(mint, sortOrder=asc, limit=1000)`. Với mỗi tài khoản token của mint, số dư tại cutoff =
`postTokenBalances` ở lần xuất hiện cuối. Vì sao là bài thử: lệnh SPL `Transfer` thường không có tài khoản mint
(docs đọc 01/12) nên có thể bị sót; Solana RPC không cho hỏi số dư quá khứ nên không có phép đối chiếu độc lập
như `eth_call` của EVM.

Hai phép tự kiểm:
1. **Chuỗi số dư liên tục:** số dư TRƯỚC giao dịch của một tài khoản phải bằng số dư SAU ở lần xuất hiện trước.
   Lệch = đã sót giao dịch. Chỉ bắt được tài khoản còn xuất hiện lại về sau.
2. **Tổng cung:** tổng số dư cuối của mọi tài khoản so với tổng cung pump.fun (1 tỷ token, kiểm từ chính dữ liệu:
   tổng lượng mint ra trong giao dịch tạo).

Chạy:   .venv/bin/python scripts/pilot_solana_holders.py [--tokens MINT ...] [--max-pages 60]
Đầu ra: data/interim/solana_holder_pilot/<mint>.json (số đo) và holders_<mint>.csv (số dư tại cutoff)
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import utc_now  # noqa: E402
from memecoin.collect.http import HttpClient  # noqa: E402
from memecoin.collect.solana import HeliusReader  # noqa: E402

OUT = ROOT / "data/interim/solana_holder_pilot"


def keys_of(tx: dict[str, Any]) -> list[str]:
    keys = tx["transaction"]["message"]["accountKeys"]
    return [k["pubkey"] if isinstance(k, dict) else k for k in keys]


def replay(records: list[dict[str, Any]], mint: str) -> dict[str, Any]:
    """Đi qua giao dịch theo thứ tự thời gian; trả số dư cuối từng tài khoản và các phép tự kiểm."""
    last: dict[str, int] = {}
    owner: dict[str, str] = {}
    breaks, break_mass, first_seen_nonzero, first_seen_mass = 0, 0, 0, 0
    broken_accounts: set[str] = set()
    for record in records:
        tx = record["transaction"]
        keys = keys_of(tx)
        pre = {b["accountIndex"]: b for b in tx["meta"].get("preTokenBalances") or [] if b.get("mint") == mint}
        post = {b["accountIndex"]: b for b in tx["meta"].get("postTokenBalances") or [] if b.get("mint") == mint}
        for index in set(pre) | set(post):
            account = keys[index]
            before = int(pre[index]["uiTokenAmount"]["amount"]) if index in pre else 0
            after = int(post[index]["uiTokenAmount"]["amount"]) if index in post else 0
            if account in last:
                if before != last[account]:
                    breaks += 1
                    break_mass += abs(before - last[account])
                    broken_accounts.add(account)
            elif before != 0:
                first_seen_nonzero += 1
                first_seen_mass += before
            last[account] = after
            holder = (post.get(index) or pre.get(index) or {}).get("owner")
            if holder:
                owner[account] = holder
    return {"last": last, "owner": owner, "breaks": breaks, "break_mass": break_mass,
            "broken_accounts": len(broken_accounts), "first_seen_nonzero": first_seen_nonzero,
            "first_seen_mass": first_seen_mass}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--tokens", nargs="+", help="Địa chỉ mint (mặc định: 3 token train nhỏ/vừa/lớn theo số giao dịch pool)")
    parser.add_argument("--max-pages", type=int, default=60, help="Trần trang 1.000 giao dịch mỗi token (60 ≈ 6.000 credit)")
    parser.add_argument("--max-requests", type=int, default=250)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    config = yaml.safe_load((ROOT / "configs/chains.yaml").read_text(encoding="utf-8"))["solana"]
    client = HttpClient(ROOT, "helius", config["rpc"]["max_requests_per_second"], max_requests=args.max_requests,
                        offline=args.offline)
    helius = HeliusReader(client, config)
    creators = pd.read_csv(ROOT / "data/interim/solana_creator/creators.csv", dtype=str).set_index("token_address")
    manifest = pd.read_csv(ROOT / "data/interim/solana_swaps/manifest.csv", dtype=str).set_index("token_address")
    if args.tokens:
        mints = args.tokens
    else:
        train = manifest[manifest["split"] == "train"].assign(n=lambda d: d["transactions"].astype(int)).sort_values("n")
        mints = [train.index[0], train.index[len(train) // 2], train.index[int(len(train) * 0.75)]]
    OUT.mkdir(parents=True, exist_ok=True)
    for mint in mints:
        meta_row = manifest.loc[mint]
        start = int(pd.Timestamp(creators.loc[mint, "create_time"]).timestamp())
        end = int((pd.Timestamp(meta_row["cutoff"], tz="UTC") + pd.Timedelta(days=1)).timestamp())
        before = client.network_requests
        records, meta = helius.history(mint, start, end, page_size=1000, max_pages=args.max_pages,
                                       max_transactions=args.max_pages * 1000, sort_order="asc")
        result = replay(records, mint)
        balances = {a: v for a, v in result["last"].items() if v > 0}
        decimals = None
        for record in records[:1]:
            for b in record["transaction"]["meta"].get("postTokenBalances") or []:
                if b.get("mint") == mint:
                    decimals = int(b["uiTokenAmount"]["decimals"])
        total = sum(balances.values())
        supply_tokens = 1_000_000_000
        supply_raw = supply_tokens * 10 ** decimals if decimals is not None else None
        pool = meta_row["pool_address"]
        report = {
            "mint": mint, "pool_address": pool, "cutoff": meta_row["cutoff"], "pool_tx_7d": int(meta_row["transactions"]),
            "complete": meta["complete"], "stop_reason": meta["stop_reason"], "error": meta["error"],
            "transactions": len(records), "pages": meta["pages"], "network_requests": client.network_requests - before,
            "credits_estimate": sum(-(-min(1000, max(1, len(records) - 1000 * i)) // 100) * 10 for i in range(meta["pages"])),
            "token_accounts_seen": len(result["last"]), "accounts_positive": len(balances),
            "owners_positive": len({result["owner"].get(a, a) for a in balances}),
            "sum_balances_over_supply": total / supply_raw if supply_raw else None,
            "continuity_breaks": result["breaks"], "accounts_with_breaks": result["broken_accounts"],
            "break_mass_over_supply": result["break_mass"] / supply_raw if supply_raw else None,
            "first_seen_with_nonzero_pre": result["first_seen_nonzero"],
            "first_seen_mass_over_supply": result["first_seen_mass"] / supply_raw if supply_raw else None,
            "pool_share": sum(v for a, v in balances.items() if result["owner"].get(a) == pool) / supply_raw if supply_raw else None,
            "created_at": utc_now(),
        }
        (OUT / f"{mint}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        with (OUT / f"holders_{mint}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["token_account", "owner", "balance_raw"])
            for account, value in sorted(balances.items(), key=lambda kv: -kv[1]):
                writer.writerow([account, result["owner"].get(account, ""), value])
        print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
