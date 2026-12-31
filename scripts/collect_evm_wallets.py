"""Thu lịch sử ví EVM (Blockscout) cho feature serial deployer của creator và ví mới (fresh address) của holder lớn.

Thử nhỏ 3 token trước (ra thư mục riêng):
    .venv/bin/python scripts/collect_evm_wallets.py --chain ethereum --limit-tokens 3 \\
        --output data/interim/evm_wallets/pilot/ethereum
Chạy đủ mẫu A/B cả 3 tập (chạy lại đọc từ cache, không gọi lại mạng):
    .venv/bin/python scripts/collect_evm_wallets.py --chain ethereum
    .venv/bin/python scripts/collect_evm_wallets.py --chain base
Dựng lại bảng từ cache, không gọi mạng:  thêm --offline.

Đầu vào: `data/interim/task2/screening/<chain>/selected.csv` (token, cutoff, tập), `data/interim/evm_onchain/<chain>/`
(`creator_history.csv`, `holder_snapshots.csv`, `manifest.csv`, `tokens/<token>/transfers.csv`).
Đầu ra (`data/interim/evm_wallets/<chain>/`):
- `creator_deployments.csv`: 1 dòng/token — loại creator, đường tạo token, số token/contract khác đã tạo ≤ cutoff.
- `fresh_holders.csv`: N holder lớn nhất (đã loại pool/burn/creator/contract) của mỗi token và thời điểm đầu tiên.
- `address_first_activity.csv`: 1 dòng/địa chỉ — thời điểm tạo contract (nếu là contract) và bản ghi sớm nhất.
- `features_preview.csv`: feature tính thử bằng `features/fresh_wallet.py` và `features/creator.py` (không phải bảng chính).
- `run_report.json`: số lần gọi mạng/cache, tham số.
Raw HTTP ở `data/raw/<ngày>/blockscout*/` (chỉ ghi thêm). Không đọc/in key.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now, write_csv, write_json  # noqa: E402
from memecoin.collect.evm import EvmReader  # noqa: E402
from memecoin.collect.evm_onchain import cutoff_end_ts, fetch_creations  # noqa: E402
from memecoin.collect.evm_swaps import load_pools  # noqa: E402
from memecoin.collect.evm_wallets import creator_tokentx, first_activity, fresh_verdict_determined, paged_rows, summarize_creator  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.features.creator import creator_deploy_features  # noqa: E402
from memecoin.features.fresh_wallet import (first_receipts, fresh_wallet_features, is_fresh,  # noqa: E402
                                            select_top_holders)

DEPLOY_FIELDS = ["chain", "token_address", "split", "selected_group", "cutoff", "creator", "factory", "creation_tx",
                 "status", "error", "creator_kind", "creator_contract_creation_ts", "route", "self_tx_found",
                 "launcher_to", "launcher_method", "self_creation_ts", "n_direct_contracts", "n_direct_tokens_verified",
                 "n_launcher_calls", "self_in_tokentx", "n_other_tokens_le_cutoff", "n_other_contracts_le_cutoff",
                 "other_token_ts", "other_contract_ts", "txlist_rows", "txlist_complete", "tokentx_rows",
                 "tokentx_complete", "after_cutoff_dropped", "end_block", "network_calls", "raw_refs", "tokentx_error"]
FRESH_FIELDS = ["chain", "token_address", "split", "selected_group", "cutoff", "rank", "address", "balance_raw",
                "share_of_supply", "first_activity_ts", "first_receipt_ts", "contract_creation_ts", "fresh_default"]
ACTIVITY_FIELDS = ["chain", "address", "contract_creation_ts", "first_txlist_ts", "first_txlistinternal_ts",
                   "first_tokentx_ts", "first_activity_ts", "notes", "calls", "raw_refs", "first_activity_incomplete"]


def read_csv(path: Path) -> list[dict[str, Any]]:
    return list(csv.DictReader(path.open(encoding="utf-8"))) if path.exists() else []


def collect_creator(reader: EvmReader, pool: dict[str, Any], hist: dict[str, Any] | None, args: argparse.Namespace,
                    creation_cache: dict[str, int | None]) -> dict[str, Any]:
    """Một dòng `creator_deployments.csv` cho token của `pool`."""
    token, cutoff = pool["token_address"].lower(), pool["cutoff"]
    row: dict[str, Any] = {"chain": reader.chain, "token_address": token, "split": pool["split"],
                           "selected_group": pool["selected_group"], "cutoff": cutoff}
    if not hist or not hist.get("creator"):
        return dict(row, status="no_creator")
    creator = hist["creator"].lower()
    row.update(creator=creator, factory=hist.get("factory") or "", creation_tx=hist.get("creation_tx") or "")
    before = reader.client.network_requests
    end_ts = cutoff_end_ts(cutoff)
    if creator not in creation_cache:
        creation_cache[creator] = fetch_creations(reader, [creator])[creator]["creation_ts"]
    created = creation_cache[creator]
    row["creator_contract_creation_ts"] = created
    if created is not None and created < end_ts:
        # Creator là contract tại cutoff (ví thông minh/launcher): contract không tự gửi giao dịch nên lịch sử
        # "đã tạo bao nhiêu token" không đọc theo cách này; đánh dấu riêng, không đếm.
        return dict(row, status="ok", creator_kind="contract", network_calls=reader.client.network_requests - before)
    end_block = reader.block_at(end_ts - 1)
    txs = paged_rows(reader, "txlist", creator, end_block, end_ts, page_size=args.page_size, max_pages=args.max_pages)
    tts, tokentx_error = creator_tokentx(reader, creator, end_block, end_ts, txs["complete"],
                                         page_size=args.page_size, max_pages=args.max_pages)
    summary = summarize_creator(txs["rows"], tts["rows"], token, row["creation_tx"], end_ts)
    row.update({k: v for k, v in summary.items() if k not in ("other_token_ts", "other_contract_ts")})
    row.update(status="ok", creator_kind="eoa" if txs["complete"] else "high_activity", end_block=end_block,
               other_token_ts=";".join(map(str, summary["other_token_ts"])),
               other_contract_ts=";".join(map(str, summary["other_contract_ts"])),
               n_other_tokens_le_cutoff=len(summary["other_token_ts"]),
               n_other_contracts_le_cutoff=len(summary["other_contract_ts"]),
               txlist_rows=len(txs["rows"]), txlist_complete=txs["complete"], tokentx_rows=len(tts["rows"]),
               tokentx_complete=tts["complete"], after_cutoff_dropped=txs["after_cutoff_dropped"] + tts["after_cutoff_dropped"],
               network_calls=reader.client.network_requests - before,
               raw_refs=";".join(txs["raw_refs"] + tts["raw_refs"]), tokentx_error=tokentx_error)
    return row


def stable_top(reader: EvmReader, snap: pd.DataFrame, n: int, end_ts: int,
               creation_cache: dict[str, int | None]) -> tuple[pd.DataFrame, set[str]]:
    """Chọn N holder lớn nhất, kiểm từng địa chỉ có là contract tại cutoff chưa; gặp contract thì loại và chọn lại.

    Lặp tới khi mọi địa chỉ trong N đều đã kiểm và không phải contract (lô 10 địa chỉ/lần gọi).
    """
    while True:
        contracts = {a for a, ts in creation_cache.items() if ts is not None and ts < end_ts}
        top = select_top_holders(snap, n, contracts=contracts)
        todo = [a for a in top["address"] if a not in creation_cache]
        if not todo:
            return top, contracts
        for address, info in fetch_creations(reader, todo).items():
            creation_cache[address] = info["creation_ts"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chain", choices=["ethereum", "base"], required=True)
    ap.add_argument("--splits", default="train,validation,test")
    ap.add_argument("--groups", default="A,B", help="Nhóm mẫu (mặc định A,B; nhóm C chưa có holder/creator)")
    ap.add_argument("--part", default="creator,fresh", help="creator, fresh hoặc cả hai")
    ap.add_argument("--limit-tokens", type=int)
    ap.add_argument("--page-size", type=int, default=1000, help="Số dòng/trang txlist, tokentx của creator")
    ap.add_argument("--max-pages", type=int, default=20, help="Quá số trang này: creator `high_activity`, không đếm")
    ap.add_argument("--max-requests", type=int, default=10000, help="Trần lần gọi MẠNG cho cả lượt chạy")
    ap.add_argument("--read-timeout", type=float, default=120.0)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)

    chain_cfg = load_config("chains.yaml")[args.chain]
    th = load_config("thresholds.yaml")
    rule = th["features"]["fresh_wallet"]
    logs = chain_cfg["logs"]
    secrets = tuple(os.environ.get(k, "") for k in ("BLOCKSCOUT_API_KEY", "DRPC_API_KEY", "HELIUS_API_KEY"))
    client = HttpClient(ROOT, logs.get("client_name", logs["provider"]), logs["max_requests_per_second"],
                        offline=args.offline, max_requests=args.max_requests, secrets=secrets,
                        read_timeout=args.read_timeout, max_attempts=6)
    reader = EvmReader(args.chain, client, chain_cfg, logs_config=logs)
    out = args.output or ROOT / "data/interim/evm_wallets" / args.chain
    out.mkdir(parents=True, exist_ok=True)
    onchain = ROOT / "data/interim/evm_onchain" / args.chain

    pools = [p for p in load_pools(args.chain) if p["split"] in set(args.splits.split(","))
             and p["selected_group"] in set(args.groups.split(","))]
    pools.sort(key=lambda p: (p["split"], p["token_address"]))
    if args.limit_tokens:
        pools = pools[: args.limit_tokens]
    history = {r["token_address"].lower(): r for r in read_csv(onchain / "creator_history.csv")}
    quality = {r["token_address"].lower(): r["quality"] for r in read_csv(onchain / "manifest.csv")}
    snaps = pd.read_csv(onchain / "holder_snapshots.csv", dtype=str)
    parts = set(args.part.split(","))

    creation_cache: dict[str, int | None] = {}
    activity: dict[str, dict[str, Any]] = {}
    deploy_rows, fresh_rows, preview = [], [], []
    started = time.time()
    for i, pool in enumerate(pools, 1):
        token, cutoff = pool["token_address"].lower(), pool["cutoff"]
        end_ts = cutoff_end_ts(cutoff)
        feat: dict[str, Any] = {"chain": args.chain, "token_address": token, "split": pool["split"],
                                "selected_group": pool["selected_group"], "cutoff": cutoff, "quality": quality.get(token)}
        before = client.network_requests
        if "creator" in parts:
            try:
                drow = collect_creator(reader, pool, history.get(token), args, creation_cache)
            except CollectionError as exc:
                drow = {"chain": args.chain, "token_address": token, "split": pool["split"], "cutoff": cutoff,
                        "selected_group": pool["selected_group"], "status": "error", "error": str(exc)[:200]}
            deploy_rows.append(drow)
            feat.update({k: v for k, v in creator_deploy_features(drow, cutoff, th).items() if k != "max_input_ts"})
            feat["creator_kind"] = drow.get("creator_kind")
        if "fresh" in parts and quality.get(token) in ("exact", "approx"):
            snap = snaps[snaps["token_address"].str.lower() == token]
            try:
                top, _ = stable_top(reader, snap, int(rule["top_n"]), end_ts, creation_cache)
                for address in top["address"]:
                    if address not in activity:
                        activity[address] = first_activity(reader, address)
                transfers = pd.read_csv(onchain / "tokens" / token / "transfers.csv", dtype=str)
                receipts = first_receipts(transfers, cutoff)
                supply = sum(int(v) for v in snap["balance_raw"])
                # Ví thiếu một nguồn (first_activity_ts chỉ là cận trên): chỉ dùng khi đã chắc "không mới"
                for address in top["address"]:
                    act = activity[address]
                    verdict = is_fresh(act["first_activity_ts"], receipts.get(address), cutoff, rule)
                    if not fresh_verdict_determined(act, verdict):
                        raise CollectionError(f"{address}: thiếu nguồn {act['notes']}, chưa chắc ví mới hay không")
                for rank, address, balance in zip(top["rank"], top["address"], top["balance"]):
                    act = activity[address]
                    fresh_rows.append({"chain": args.chain, "token_address": token, "split": pool["split"],
                                       "selected_group": pool["selected_group"], "cutoff": cutoff, "rank": rank,
                                       "address": address, "balance_raw": str(balance),
                                       "share_of_supply": balance / supply if supply else None,
                                       "first_activity_ts": act["first_activity_ts"],
                                       "first_receipt_ts": receipts.get(address),
                                       "contract_creation_ts": creation_cache.get(address),
                                       "fresh_default": is_fresh(act["first_activity_ts"], receipts.get(address), cutoff, rule)})
                act_df = pd.DataFrame([{"address": a, "first_activity_ts": (activity.get(a) or {}).get("first_activity_ts"),
                                        "contract_creation_ts": ts} for a, ts in creation_cache.items()])
                f = fresh_wallet_features(snap, act_df, receipts, cutoff, th, quality=quality.get(token))
                feat.update({k: v for k, v in f.items() if k != "max_input_ts"})
            except CollectionError as exc:
                feat["fresh_error"] = str(exc)[:200]
        feat["network_calls"] = client.network_requests - before
        preview.append(feat)
        print(f"[{i}/{len(pools)}] {token} {pool['split']} calls={feat['network_calls']} "
              f"kind={feat.get('creator_kind')} other_tokens={feat.get('cr_n_other_tokens')} "
              f"fresh_share={feat.get('hc_fresh_top' + str(rule['top_n']) + '_share')} "
              f"total_net={client.network_requests} {time.time() - started:.0f}s", flush=True)

        # ghi sau mỗi token để ngắt giữa chừng vẫn còn bảng (chạy lại đọc cache)
        if "creator" in parts:
            write_csv(out / "creator_deployments.csv", deploy_rows, DEPLOY_FIELDS)
        if "fresh" in parts:
            write_csv(out / "fresh_holders.csv", fresh_rows, FRESH_FIELDS)
            write_csv(out / "address_first_activity.csv",
                      [{"chain": args.chain, "address": a, "contract_creation_ts": ts,
                        **{k: (activity.get(a) or {}).get(k) for k in ("first_txlist_ts", "first_txlistinternal_ts",
                                                                       "first_tokentx_ts", "first_activity_ts", "calls",
                                                                       "first_activity_incomplete")},
                        "notes": ";".join((activity.get(a) or {}).get("notes", [])),
                        "raw_refs": ";".join((activity.get(a) or {}).get("raw_refs", []))}
                       for a, ts in sorted(creation_cache.items())], ACTIVITY_FIELDS)
        pd.DataFrame(preview).to_csv(out / "features_preview.csv", index=False)
    write_json(out / "run_report.json", {"generated_at": utc_now(), "args": {k: str(v) for k, v in vars(args).items()},
                                         "fresh_rule": rule, "tokens": len(pools), **client.stats(),
                                         "seconds": round(time.time() - started, 1)})
    print(f"Xong: {len(pools)} token, mạng {client.network_requests}, cache {client.cache_hits}", flush=True)


if __name__ == "__main__":
    main()
