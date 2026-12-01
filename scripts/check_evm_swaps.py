"""Đối chiếu swap EVM đã giải mã với log Transfer ERC-20 trong cùng giao dịch -> validation/evm_swap_check.csv.

Nguồn đối chiếu: `transaction/gettxinfo` của Blockscout (log Transfer của chính giao dịch). Đây là loại sự kiện khác
với Swap nên bắt được sai dấu/sai chân, nhưng vẫn cùng nhà cung cấp; vì vậy file có cột để người kiểm tay trên explorer.

Chạy (sau scripts/collect_evm_swaps.py):
    .venv/bin/python scripts/check_evm_swaps.py --per-protocol 6
Aerodrome không có pool nào trong mẫu: thêm --aerodrome-probe (thu 1 ngày ngắn của vài pool ứng viên chỉ để kiểm tra).
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, write_csv  # noqa: E402
from memecoin.collect.evm import EvmReader  # noqa: E402
from memecoin.collect.evm_swaps import collect_pool, protocol_of, transfer_check  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.swaps import V4_SWAP  # noqa: E402

EXPLORER = {"ethereum": "https://etherscan.io/tx/", "base": "https://basescan.org/tx/"}
NATIVE = "0x" + "0" * 40
FIELDS = ["protocol", "chain", "pool_address", "token_address", "tx_hash", "side", "amount_token", "trader",
          "explorer_link", "auto_result", "auto_note", "token_expected_raw", "token_observed_raw",
          "quote_expected_raw", "quote_observed_raw", "manual_result", "manual_note"]


def reader_for(chain: str, offline: bool) -> tuple[EvmReader, dict]:
    config = load_config("chains.yaml")[chain]
    logs = config["logs"]
    secrets = tuple(os.environ.get(k, "") for k in ("BLOCKSCOUT_API_KEY", "DRPC_API_KEY", "HELIUS_API_KEY"))
    client = HttpClient(ROOT, logs.get("client_name", logs["provider"]), logs["max_requests_per_second"],
                        offline=offline, max_requests=2000, secrets=secrets)
    return EvmReader(chain, client, config, logs_config=logs), config


def pick(rows_by_pool: dict[str, list[dict]], n: int) -> list[dict]:
    """Chọn n swap: luân phiên giữa các pool, ưu tiên giao dịch chỉ có 1 swap của pool (dễ đối chiếu), cả mua lẫn bán."""
    chosen: list[dict] = []
    queues = []
    for rows in rows_by_pool.values():
        per_tx = defaultdict(int)
        for r in rows:
            per_tx[r["tx_hash"]] += 1
        single = [r for r in rows if per_tx[r["tx_hash"]] == 1]
        queues.append(sorted(single, key=lambda r: (r["side"], r["tx_hash"])))
    while len(chosen) < n and any(queues):
        for q in queues:
            if q and len(chosen) < n:
                # xen kẽ mua/bán: lấy cái đầu có chiều còn thiếu
                want = "buy" if sum(c["side"] == "buy" for c in chosen) <= sum(c["side"] == "sell" for c in chosen) else "sell"
                idx = next((i for i, r in enumerate(q) if r["side"] == want), 0)
                chosen.append(q.pop(idx))
    return chosen


def check_one(reader: EvmReader, config: dict, protocol: str, row: dict, rows_all: list[dict]) -> dict:
    tx = reader.call("eth_getTransactionByHash", [row["tx_hash"]]).data["result"]
    swaps_in_tx = [r for r in rows_all if r["tx_hash"] == row["tx_hash"] and r["pool_address"] == row["pool_address"]]
    if protocol == "v4":
        manager = next(f["address"] for f in config["factories"] if f["name"] == "uniswap_v4").lower()
        holder = manager
        others = {(log["topics"][1] or "").lower() for log in tx["logs"]
                  if log["address"].lower() == manager and log["topics"] and log["topics"][0]
                  and log["topics"][0].lower() == V4_SWAP}
        multi = len(others - {row["pool_address"].lower()}) > 0
    else:
        holder, multi = row["pool_address"].lower(), False
    quote = None if row["quote_token"].lower() == NATIVE else row["quote_token"].lower()
    truncated = bool(tx.get("next_page_params"))
    if multi:
        result = {"auto_result": "not_comparable", "auto_note": "giao dịch có swap ở pool V4 khác, không tách được chân"}
    else:
        result = transfer_check(tx["logs"], swaps_in_tx, holder=holder, token=row["token_address"].lower(),
                                quote=quote, tx_truncated=truncated,
                                inbound_fee_max=0.01 if protocol == "aerodrome" else 0.0)
    hook = (row.get("hooks") or "").lower()
    if (result["auto_result"] == "mismatch" and hook and hook != NATIVE and result.get("quote_observed_raw")
            and result["auto_note"] == "lượng quote lệch"):
        # Pool V4 có hook: hook có thể thu phí/đổi delta ở chân quote; chân meme vẫn khớp tuyệt đối.
        exp, obs = int(result["quote_expected_raw"]), int(result["quote_observed_raw"])
        gap = abs(exp - obs) / max(abs(exp), 1)
        if gap <= 0.02:
            result = dict(result, auto_result="match_token_leg_hook_quote_gap",
                          auto_note=f"chân meme khớp; chân quote chênh {gap:.2%} (hook {hook[:10]}… có thể thu phí)")
    return {"protocol": protocol, "chain": row["chain"], "pool_address": row["pool_address"],
            "token_address": row["token_address"], "tx_hash": row["tx_hash"], "side": row["side"],
            "amount_token": row["amount_token"], "trader": row["trader"],
            "explorer_link": EXPLORER[row["chain"]] + row["tx_hash"], "manual_result": "", "manual_note": "", **result}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chains", default="base,ethereum")
    parser.add_argument("--per-protocol", type=int, default=6)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--aerodrome-probe", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "validation/evm_swap_check.csv")
    args = parser.parse_args()
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)

    out_rows: list[dict] = []
    for chain in args.chains.split(","):
        reader, config = reader_for(chain, args.offline)
        by_protocol: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
        all_rows: list[dict] = []
        pools = ROOT / f"data/interim/evm_swaps/{chain}/pools"
        for path in sorted(pools.glob("*.csv")) if pools.exists() else []:
            rows = list(csv.DictReader(path.open(encoding="utf-8")))
            all_rows += rows
            for r in rows:
                by_protocol[protocol_of(r)][r["pool_address"]].append(r)
        if args.aerodrome_probe and chain == "base":
            cands = [r for r in csv.DictReader((ROOT / "data/interim/task2/candidates/base/pool_candidates.csv").open(encoding="utf-8"))
                     if r["dex"] == "aerodrome" and r["quote_token"].lower() != NATIVE]
            for cand in cands[:5]:
                day = date.fromisoformat(cand["creation_day"]) + timedelta(days=1)
                pool = dict(cand, split="", selected_group="", cutoff=str(day), hooks="")
                swaps, report, _ = collect_pool(reader, pool, config, [(day, day)], 40)
                print("aerodrome probe", cand["pool_address"][:12], len(swaps), report["unresolved"])
                if swaps:
                    all_rows += swaps
                    by_protocol["aerodrome"][pool["pool_address"].lower()] += swaps
                    break
        for protocol, pools_map in sorted(by_protocol.items()):
            for row in pick(pools_map, args.per_protocol):
                try:
                    out_rows.append(check_one(reader, config, protocol, row, all_rows))
                except CollectionError as exc:
                    print("lỗi", row["tx_hash"], exc)
        print(chain, reader.client.stats())
    write_csv(args.output, out_rows, FIELDS)
    tally = defaultdict(lambda: defaultdict(int))
    for r in out_rows:
        tally[r["protocol"]][r["auto_result"]] += 1
    print({k: dict(v) for k, v in tally.items()}, "->", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
