"""Thu Transfer / Mint-Burn-Sync / LP token / creator EVM đến hết ngày cutoff, dựng holder snapshot, kiểm tra chéo.

Thử nhỏ (3 token train V2, nhỏ/vừa/lớn theo số swap):
    .venv/bin/python scripts/collect_evm_onchain.py --chain base --pilot --transfer-cap 50000 --sync-cap 20000 \\
        --lp-cap 20000 --top-holders 20
Chạy cả mẫu:  bỏ --pilot và thêm --splits train,validation,test; chạy lại đọc tiếp từ cache.

Đầu ra (data/interim/evm_onchain/<chain>/): tokens/<token>/{transfers,liquidity_events,lp_transfers}.csv + manifest.json;
các bảng gộp holder_snapshots / lp_holder_snapshots / lp_summary / creator_history / manifest .csv. Chạy tập con
(--pool, --limit-tokens) chỉ thay hàng của token đó trong bảng gộp; bảng gộp ghi lại sau MỖI token.
Raw HTTP ở data/raw/<ngày>/…/ (chỉ ghi thêm). Không đọc/in key; cap không có mặc định trong src/.

Kiểm tra độc lập: (1) Sync vs số dư pool (V2); (2) eth_call totalSupply()/balanceOf() tại block cutoff qua dRPC
(Blockscout `proxy` trả 400 "Unknown module", đo 2026-11-30). Tổng số dư = mint − burn chỉ là assertion nội bộ.
"""
from __future__ import annotations

import argparse
import copy
import csv
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import iso_time, load_config, utc_now, write_csv, write_json  # noqa: E402
from memecoin.collect.evm import EvmReader  # noqa: E402
from memecoin.collect.evm_onchain import (LIQ_FIELDS, TRANSFER_FIELDS, balance_diagnosis, candidate_holders,  # noqa: E402
                                          check_sync_all, collect_liquidity, collect_lp_transfers, collect_transfers,
                                          combine_checks, cutoff_end_ts, eth_call_uint, fail_codes, fetch_creations,
                                          liquidity_protocol, onchain_check, pool_holder_address, zero_holder_check)
from memecoin.collect.evm_swaps import load_pools, token0_of  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.features.holder_snapshot import (SnapshotNotReconstructable, build_holder_snapshot,  # noqa: E402
                                               lp_shares, set_contract_flags, snapshot_quality, top_addresses)

CREDITS_PER_CALL = 20  # ước tính từ dashboard 2026-11-13; không phải số đo từng lần gọi
SNAP_FIELDS = ["chain", "token_address", "snapshot_time", "address", "balance_raw", "is_pool", "is_selected_pool",
               "is_hook", "is_burn", "is_creator", "is_factory", "is_contract", "is_known_cex", "complete", "sanity_status",
               "fail_reason", "max_balance_rel_diff", "quality"]
LP_SNAP_FIELDS = ["lp_token_address"] + SNAP_FIELDS
CREATOR_FIELDS = ["chain", "creator", "factory", "token_address", "deployed_at", "creation_tx", "outcome", "outcome_time"]
LP_SUMMARY_FIELDS = ["chain", "token_address", "pool_address", "lp_status", "lp_supply_raw", "lp_holders", "creator_share",
                     "factory_share", "burn_share", "contract_share_checked", "contract_unchecked_share", "top_holder_address",
                     "top_holder_share", "top_holder_is_contract", "lp_minted_raw", "lp_burned_raw", "lp_burned_over_minted",
                     "n_lp_mints", "first_lp_mint_time", "last_lp_mint_time", "n_lp_burns", "first_lp_burn_time",
                     "last_lp_burn_time", "lp_transfers_partial", "sanity_status", "reason"]
MANIFEST_FIELDS = ["token_address", "pool_address", "version", "split", "status", "sanity_status", "fail_reason",
                   "supply_rel_diff", "max_balance_rel_diff", "n_balance_mismatch", "balance_mismatch_share_of_supply",
                   "negative_share_of_supply", "quality", "sync_mismatches", "supply_model", "saturated_blocks",
                   "transfers", "transfers_partial",
                   "liquidity_status", "lp_status", "holders_reconstructed", "network_requests", "rpc_requests",
                   "seconds", "error"]


def pick_pilot(chain: str, pools: list[dict]) -> list[dict]:
    """3 pool train V2/Aerodrome (đọc được reserve): nhỏ, vừa, lớn theo số swap trong counts.csv."""
    counts = {r["pool_address"].lower(): int(r["swaps"]) for r in
              csv.DictReader((ROOT / f"data/interim/evm_swaps/{chain}/counts.csv").open(encoding="utf-8"))}
    cand = sorted((p for p in pools if p["split"] == "train" and p["version"] == "v2" and p["pool_address"].lower() in counts),
                  key=lambda p: counts[p["pool_address"].lower()])
    return [cand[0], cand[len(cand) // 2], cand[-1]] if len(cand) >= 3 else cand


def merge_csv(path: Path, fields: list[str], new_rows: list[dict[str, Any]], tokens: set[str]) -> None:
    """Giữ hàng của token khác, thay hàng của `tokens` bằng `new_rows` (khoá `token_address`)."""
    kept: list[dict[str, Any]] = []
    if path.exists():
        kept = [r for r in csv.DictReader(path.open(encoding="utf-8")) if r["token_address"] not in tokens]
    write_csv(path, kept + new_rows, fields)


def drop_token_outputs(out: Path, token: str, entry: dict[str, Any]) -> None:
    """Token chạy lỗi ở lượt này: gỡ hàng cũ của nó khỏi các bảng gộp và ghi lỗi vào manifest.json.

    Không làm vậy thì `holder_snapshots.csv` vẫn giữ hàng `quality=exact` của lượt trước trong khi `manifest.csv`
    đã ghi lỗi (review 01/12). Dữ liệu thô còn trong cache nên chạy lại là dựng lại được.
    """
    for name, fields in (("holder_snapshots.csv", SNAP_FIELDS), ("lp_holder_snapshots.csv", LP_SNAP_FIELDS),
                         ("lp_summary.csv", LP_SUMMARY_FIELDS), ("creator_history.csv", CREATOR_FIELDS)):
        if (out / name).exists():
            merge_csv(out / name, fields, [], {token})
    write_json(out / "tokens" / token / "manifest.json", entry)


def rpc_reader(chain: str, config: dict[str, Any], args: argparse.Namespace, secrets: tuple[str, ...]) -> EvmReader | None:
    """Reader dRPC cho eth_call (cấu hình `fallback_logs` của Base; Ethereum đổi đường dẫn sang /ethereum, không sửa configs)."""
    if args.no_rpc_check:
        return None
    logs = copy.deepcopy(config["base"]["fallback_logs"])
    if chain == "ethereum":
        logs["base_url"] = logs["base_url"].rsplit("/", 1)[0] + "/ethereum"
    client = HttpClient(ROOT, "drpc", logs["max_requests_per_second"], offline=args.offline, secrets=secrets,
                        max_requests=args.rpc_max_requests, max_attempts=int(logs.get("retry_attempts", 4)), max_backoff=60.0)
    try:
        return EvmReader(chain, client, config[chain], logs_config=logs)
    except CollectionError as exc:
        print(f"Không có dRPC để eth_call: {exc}", flush=True)
        return None


def flag_rows(rows: list[dict[str, Any]], chain: str, token: str, stamp: str, sanity: str, *, fail_reason: str = "",
              max_rel: float | None = None, quality: str | None = None, **extra: Any) -> list[dict[str, Any]]:
    return [dict(r, chain=chain, token_address=token, snapshot_time=stamp, is_known_cex=False, sanity_status=sanity,
                 fail_reason=fail_reason, max_balance_rel_diff=max_rel, quality=quality,
                 complete=r["complete"] and sanity != "fail", **extra) for r in rows]


def negative_evidence(rpc: EvmReader | None, token: str, negatives: dict[str, int], block: int,
                      creation_block: int | None) -> list[dict[str, Any]]:
    """Bằng chứng cho token bị từ chối vì số dư âm: balanceOf (eth_call) tại block tạo contract và tại cutoff.

    Nếu balanceOf lúc tạo contract bằng đúng phần thiếu thì đó là số dư ban đầu không phát Transfer; nếu không,
    số dư đổi mà không có Transfer (thuế/reflection/rebase) và token không dựng lại được từ log.
    """
    out = []
    for address, value in sorted(negatives.items(), key=lambda kv: kv[1])[:3]:
        item: dict[str, Any] = {"address": address, "reconstructed_raw": str(value), "is_token_itself": address == token}
        if rpc is not None:
            try:
                item["balance_at_cutoff_rpc"] = str(eth_call_uint(rpc, token, "0x70a08231" + "0" * 24 + address[2:], block))
                if creation_block:
                    item["balance_at_creation_block_rpc"] = str(eth_call_uint(rpc, token, "0x70a08231" + "0" * 24 + address[2:], creation_block))
            except CollectionError as exc:
                item["error"] = str(exc)[:120]
        out.append(item)
    return out


def mark_contracts(reader: EvmReader, addresses: list[str], cache: dict[str, int | None]) -> None:
    """Điền `cache[address] = thời điểm tạo contract (Unix) hoặc None` qua getcontractcreation theo lô 10 địa chỉ.

    Lưu THỜI ĐIỂM chứ không lưu có/không: cache dùng chung cho nhiều token có cutoff khác nhau, và một địa chỉ
    chỉ thành contract SAU cutoff thì tại cutoff vẫn là ví thường (xem `contract_at`).
    """
    todo = [a for a in dict.fromkeys(addresses) if a not in cache]
    for address, info in fetch_creations(reader, todo).items():
        cache[address] = info["creation_ts"]


def contract_at(cache: dict[str, int | None], address: str, as_of_ts: int) -> bool:
    """Địa chỉ đã là contract tại `as_of_ts` chưa (contract tạo sau mốc đó không tính: tránh rò rỉ tương lai)."""
    created = cache[address]
    return created is not None and created <= as_of_ts


def process_token(reader: EvmReader, rpc: EvmReader | None, chain_cfg: dict[str, Any], pool: dict[str, Any],
                  info: dict[str, Any], candidates: list[dict[str, Any]], args: argparse.Namespace,
                  chunk: int | None, contract_cache: dict[str, int | None]) -> dict[str, Any]:
    chain, token, cutoff = reader.chain, pool["token_address"].lower(), pool["cutoff"]
    snap_ts = cutoff_end_ts(cutoff) - 1
    stamp = iso_time(snap_ts)
    out: dict[str, Any] = {"snap": [], "lp_snap": [], "lp_summary": None}
    entry: dict[str, Any] = {"chain": chain, "token_address": token, "pool_address": pool["pool_address"].lower(),
                             "version": pool["version"], "dex": pool["dex"], "split": pool["split"], "cutoff": cutoff,
                             "creator": info["creator"], "factory": info["factory"], "creation_tx": info["creation_tx"],
                             "creation_time": iso_time(info["creation_ts"]), "collected_at": utc_now()}
    transfers, tinfo = collect_transfers(reader, token, info["creation_ts"], cutoff, args.transfer_cap,
                                         chunk_blocks=chunk, max_calls=args.max_calls, block_reader_rpc=rpc)
    token0 = token0_of(token, pool["quote_token"])
    liq, linfo = collect_liquidity(reader, pool, token0, info["creation_ts"], cutoff, args.sync_cap,
                                   chunk_blocks=chunk, max_calls=args.max_calls)
    lp_rows, lpinfo = collect_lp_transfers(reader, pool, info["creation_ts"], cutoff, args.lp_cap,
                                           chunk_blocks=chunk, max_calls=args.max_calls, block_reader_rpc=rpc)
    holders, hooks = candidate_holders(candidates or [pool], chain_cfg)
    selected = pool_holder_address(pool, chain_cfg)
    holders.add(selected)
    block = tinfo["block_range"][1]  # block cuối ngày cutoff (Blockscout getblocknobytime)

    # --- holder snapshot của token ---
    rows, summary, reason, sanity_parts, snapshot_code, evidence = [], {}, None, {}, None, []

    def snapshot(zero_is_holder: bool = False):
        return build_holder_snapshot(
            transfers, cutoff_ts=snap_ts, transfers_partial=tinfo["transfers_partial"], pool_addresses=holders,
            creator=info["creator"], skipped_logs=tinfo["skipped_non_erc20"], selected_pool=selected,
            hook_addresses=hooks, factory=info["factory"], zero_is_holder=zero_is_holder,
            negative_tolerance_share=args.mismatch_tolerance)
    try:
        rows, summary = snapshot()
    except SnapshotNotReconstructable as exc:
        reason, snapshot_code = str(exc), exc.code
        if exc.code == "negative_balance":
            evidence = negative_evidence(rpc, token, exc.negatives, block, info.get("creation_block"))
    lp_rows_snap, lp_summary, lp_reason = [], {}, None
    lp_ok = lpinfo["lp_status"] == "collected"
    if lp_ok:
        try:
            lp_rows_snap, lp_summary = build_holder_snapshot(
                lp_rows, cutoff_ts=snap_ts, transfers_partial=lpinfo["transfers_partial"], pool_addresses={pool["pool_address"].lower()},
                creator=info["creator"], skipped_logs=lpinfo["skipped_non_erc20"], factory=info["factory"])
        except SnapshotNotReconstructable as exc:
            lp_reason = str(exc)

    # --- kiểm tra độc lập, chạy TRƯỚC khi gắn cờ contract và ghi bất cứ hàng snapshot nào ---
    diagnosis, zero_check = None, None

    def run_checks() -> None:
        sync_rows = [r for r in liq if r["type"] == "sync"]
        sanity_parts["sync_all"] = check_sync_all(transfers, sync_rows, selected, token,
                                                  transfers_complete=tinfo["transfers_complete"]) if liquidity_protocol(pool) else {
            "result": "not_applicable", "reason": "pool V3/V4 không có Sync"}
        if rpc is not None:
            top = [(r["address"], int(r["balance_raw"])) for r in rows if not r["is_burn"]][:3]
            sanity_parts["eth_call"] = onchain_check(rpc, token, block, int(summary["supply_raw"]), top)
        else:
            sanity_parts["eth_call"] = {"status": "unavailable", "error": "không có dRPC/--no-rpc-check"}
    if rows:
        run_checks()
        call = sanity_parts["eth_call"]
        # Transfer về ví zero mà totalSupply không giảm (ví zero là holder thường)? chỉ nhận khi eth_call xác nhận.
        if call.get("status") == "fail" and rpc is not None and int(summary["transfers_to_zero_raw"]) > 0:
            zero_check = zero_holder_check(rpc, token, block, int(summary["minted_raw"]), int(summary["transfers_to_zero_raw"]))
            if zero_check["applies"]:
                rows, summary = snapshot(zero_is_holder=True)
                run_checks()
                sanity_parts["eth_call"]["supply_model"] = "zero_address_is_holder"
        call = sanity_parts["eth_call"]
        # Có số dư âm đã bỏ (trong dung sai) thì luôn đối chiếu rộng, kể cả khi top-3 khớp.
        clamped = int(summary.get("negative_clamped_raw", "0")) > 0
        # Luôn đối chiếu rộng khi eth_call chạy được (review 01/12: top-3 khớp chưa đủ để gọi là exact;
        # token Ethereum 0xde521cc0 lệch ở hạng 2, 5, 16, 36 và chỉ bị bắt vì hạng 2 nằm trong top-3).
        if (call.get("status") in ("pass", "fail") or clamped) and rpc is not None and args.diag_holders > 0:
            diagnosis = balance_diagnosis(rpc, token, block, rows, int(summary["supply_raw"]), args.diag_holders)
            sanity_parts["balance_diagnosis"] = diagnosis
    sanity = combine_checks(*(v for k, v in sanity_parts.items() if k != "balance_diagnosis")) if rows else "not_reconstructed"
    clamped = bool(rows) and int(summary.get("negative_clamped_raw", "0")) > 0
    if clamped or (rows and diagnosis and diagnosis.get("n_mismatch")):
        sanity = "fail"  # bảng không khớp tuyệt đối với chuỗi: không bao giờ là `complete`, chỉ có thể là `approx`
    codes = fail_codes(tinfo=tinfo, snapshot_code=snapshot_code, sanity_parts=sanity_parts, diagnosis=diagnosis,
                       negative_clamped=clamped)
    fail_reason = ";".join(codes)
    call = sanity_parts.get("eth_call") or {}
    rels = [b["rel_diff"] for b in call.get("balances", [])] + ([diagnosis["max_balance_rel_diff"]] if diagnosis and diagnosis.get("status") == "done" else [])
    max_rel = max(rels) if rels else None
    metrics = {"supply_rel_diff": call.get("supply_rel_diff"), "max_balance_rel_diff": max_rel,
               "n_balance_mismatch": diagnosis.get("n_mismatch") if diagnosis and diagnosis.get("status") == "done"
               else (sum(not b["match"] for b in call.get("balances", [])) if call.get("balances") else None),
               "balance_mismatch_share_of_supply": diagnosis.get("mismatch_share_of_supply") if diagnosis else None,
               "negative_share_of_supply": summary.get("negative_share_of_supply") if rows else None,
               "sync_mismatches": (sanity_parts.get("sync_all") or {}).get("mismatches"),
               "supply_model": call.get("supply_model", "zero_burns_supply" if rows else None)}

    done_diag = bool(diagnosis) and diagnosis.get("status") == "done"
    metrics["quality"] = snapshot_quality(
        sanity=sanity, tolerance=args.mismatch_tolerance, supply_rel_diff=metrics["supply_rel_diff"],
        mismatch_share=metrics["balance_mismatch_share_of_supply"] if done_diag else None,
        negative_share=metrics["negative_share_of_supply"]) if rows else "reject"

    # --- cờ is_contract cho top-N (một lượt getcontractcreation theo lô 10) ---
    wanted = top_addresses(rows, args.top_holders) + top_addresses(lp_rows_snap, args.top_holders)
    mark_contracts(reader, wanted, contract_cache)
    for snap in (rows, lp_rows_snap):
        set_contract_flags(snap, {a: contract_at(contract_cache, a, snap_ts) for a in top_addresses(snap, args.top_holders)})
    lp_sanity = "not_reconstructed"
    if lp_rows_snap:
        lp_check = (onchain_check(rpc, pool["pool_address"].lower(), block, int(lp_summary["supply_raw"]),
                                  [(r["address"], int(r["balance_raw"])) for r in lp_rows_snap if not r["is_burn"]][:1])
                    if rpc is not None else {"status": "unavailable", "error": "không có dRPC/--no-rpc-check"})
        sanity_parts["lp_eth_call"] = lp_check
        lp_sanity = combine_checks(lp_check)

    # --- hàng đầu ra ---
    for row in transfers:
        row["transfers_partial"] = tinfo["transfers_partial"]
    for row in lp_rows:
        row["transfers_partial"] = lpinfo["transfers_partial"]
    out["transfers"], out["liq"], out["lp_transfers"] = transfers, liq, lp_rows
    out["snap"] = flag_rows(rows, chain, token, stamp, sanity, fail_reason=fail_reason, max_rel=max_rel,
                            quality=metrics["quality"])
    out["lp_snap"] = flag_rows(lp_rows_snap, chain, token, stamp, lp_sanity, lp_token_address=pool["pool_address"].lower())
    for r in out["lp_snap"]:
        r["lp_token_address"] = pool["pool_address"].lower()
    summary_row = {"chain": chain, "token_address": token, "pool_address": pool["pool_address"].lower(),
                   "lp_status": lpinfo["lp_status"], "reason": lpinfo.get("reason") or lp_reason, "sanity_status": lp_sanity,
                   "lp_transfers_partial": lpinfo.get("transfers_partial")}
    if lp_rows_snap:
        summary_row.update(lp_shares(lp_rows_snap, lp_summary, lp_rows, cutoff_ts=snap_ts))
        summary_row["lp_status"] = "reconstructed"
    elif lp_ok:
        summary_row["lp_status"] = "not_reconstructable"
    out["lp_summary"] = summary_row
    entry.update(transfers=tinfo, liquidity=linfo, lp=dict(lpinfo, reason=lpinfo.get("reason") or lp_reason),
                 snapshot={"reconstructed": bool(rows), "reason": reason, **summary, "pool_holders": sorted(holders),
                           "hook_addresses": sorted(hooks)},
                 lp_snapshot={"reconstructed": bool(lp_rows_snap), **lp_summary}, sanity=dict(sanity_parts, status=sanity),
                 sanity_status=sanity, onchain_check_block=block, fail_reason=fail_reason, fail_codes=codes,
                 negative_balance_evidence=evidence, zero_holder_check=zero_check, **metrics)
    entry["status"] = "ok" if sanity == "pass" else ("ok_unchecked" if sanity == "unchecked" else
                                                     ("not_reconstructed" if not rows else "sanity_fail"))
    return {**out, "entry": entry}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chain", choices=["ethereum", "base"], required=True)
    ap.add_argument("--transfer-cap", type=int, required=True, help="Trần Transfer/token (không có mặc định)")
    ap.add_argument("--sync-cap", type=int, required=True, help="Trần Sync/Mint/Burn mỗi loại/pool")
    ap.add_argument("--lp-cap", type=int, required=True, help="Trần Transfer của LP token/pool")
    ap.add_argument("--top-holders", type=int, required=True, help="N holder lớn nhất được kiểm is_contract (token và LP)")
    ap.add_argument("--pilot", action="store_true", help="3 token train V2: nhỏ/vừa/lớn")
    ap.add_argument("--pool", action="append", help="Chỉ pool này (lặp lại được)")
    ap.add_argument("--splits", default="train", help="Danh sách split, mặc định train")
    ap.add_argument("--limit-tokens", type=int)
    ap.add_argument("--chunk-blocks", type=int, help="Mặc định: Ethereum 3600, Base không cắt")
    ap.add_argument("--max-calls", type=int, default=3000, help="Trần số lần getLogs MẠNG mỗi (token, loại log)")
    ap.add_argument("--max-requests", type=int, default=30000)
    ap.add_argument("--rpc-max-requests", type=int, default=2000)
    ap.add_argument("--diag-holders", type=int, default=150,
                    help="Khi eth_call lệch: kiểm balanceOf cho tối đa N holder lớn nhất để đo mức lệch (0 = tắt)")
    ap.add_argument("--no-rpc-check", action="store_true", help="Bỏ eth_call (không có kiểm tra độc lập cho V3/V4)")
    ap.add_argument("--read-timeout", type=float, default=120.0)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    if args.top_holders < 1:
        ap.error("--top-holders phải dương")
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)

    config = load_config("chains.yaml")
    chain_cfg = config[args.chain]
    args.mismatch_tolerance = float(config["common"]["holder_snapshot"]["max_mismatch_share_of_supply"])
    logs = chain_cfg["logs"]
    secrets = tuple(os.environ.get(k, "") for k in ("BLOCKSCOUT_API_KEY", "DRPC_API_KEY", "HELIUS_API_KEY"))
    client = HttpClient(ROOT, logs.get("client_name", logs["provider"]), logs["max_requests_per_second"],
                        offline=args.offline, max_requests=args.max_requests, secrets=secrets,
                        read_timeout=args.read_timeout)
    reader = EvmReader(args.chain, client, chain_cfg, logs_config=logs)
    rpc = rpc_reader(args.chain, config, args, secrets)
    chunk = args.chunk_blocks if args.chunk_blocks is not None else (3600 if args.chain == "ethereum" else None)

    pools = [p for p in load_pools(args.chain) if p["split"] in set(args.splits.split(","))]
    if args.pool:
        wanted = {p.lower() for p in args.pool}
        pools = [p for p in pools if p["pool_address"].lower() in wanted]
    if args.pilot:
        pools = pick_pilot(args.chain, pools)
    if args.limit_tokens:
        pools = pools[: args.limit_tokens]
    candidates: dict[str, list[dict[str, Any]]] = {}
    for row in csv.DictReader((ROOT / f"data/interim/task2/candidates/{args.chain}/pool_candidates.csv").open(encoding="utf-8")):
        candidates.setdefault(row["token_address"].lower(), []).append(row)
    out = args.output or ROOT / f"data/interim/evm_onchain/{args.chain}"
    start = client.network_requests
    creators = fetch_creations(reader, [p["token_address"] for p in pools], batch=int(logs.get("creation_batch_size", 10)))
    print(f"creator: {len(creators)} token, {client.network_requests - start} lần gọi mạng", flush=True)

    contract_cache: dict[str, int | None] = {}
    done, generic_errors, run_started = 0, 0, time.monotonic()
    for index, pool in enumerate(pools, 1):
        token = pool["token_address"].lower()
        info = creators[token]
        t0, before, rpc_before = time.monotonic(), client.network_requests, (rpc.client.network_requests if rpc else 0)
        entry: dict[str, Any] = {"chain": args.chain, "token_address": token, "pool_address": pool["pool_address"].lower(),
                                 "version": pool["version"], "dex": pool["dex"], "split": pool["split"], "cutoff": pool["cutoff"],
                                 "collected_at": utc_now()}
        result: dict[str, Any] | None = None
        if info["creation_ts"] is None:
            entry["status"] = "no_creation_record"
        else:
            try:
                result = process_token(reader, rpc, chain_cfg, pool, info, candidates.get(token, []), args, chunk, contract_cache)
                entry = result["entry"]
                generic_errors = 0
            except CollectionError as exc:
                entry["status"] = f"error: {str(exc)[:160]} (chạy lại sẽ đọc tiếp từ cache)"
            except Exception as exc:  # lỗi lập trình/dữ liệu lạ: ghi lại, không làm mất các token đã xong
                generic_errors += 1
                entry["status"] = f"crash: {type(exc).__name__}: {str(exc)[:160]}"
                traceback.print_exc()
        entry.update(network_requests=client.network_requests - before, rpc_requests=(rpc.client.network_requests if rpc else 0) - rpc_before,
                     seconds=round(time.monotonic() - t0, 2))
        entry["est_credits"] = entry["network_requests"] * CREDITS_PER_CALL
        entry.setdefault("creator", info["creator"])
        # ---- ghi ngay sau mỗi token ----
        tokens = {token}
        if result is not None:
            folder = out / "tokens" / token
            write_csv(folder / "transfers.csv", result["transfers"], TRANSFER_FIELDS)
            write_csv(folder / "liquidity_events.csv", result["liq"], LIQ_FIELDS)
            write_csv(folder / "lp_transfers.csv", result["lp_transfers"], TRANSFER_FIELDS)
            write_json(folder / "manifest.json", entry)
            merge_csv(out / "holder_snapshots.csv", SNAP_FIELDS, result["snap"], tokens)
            merge_csv(out / "lp_holder_snapshots.csv", LP_SNAP_FIELDS, result["lp_snap"], tokens)
            merge_csv(out / "lp_summary.csv", LP_SUMMARY_FIELDS, [result["lp_summary"]], tokens)
            merge_csv(out / "creator_history.csv", CREATOR_FIELDS, [{
                "chain": args.chain, "creator": info["creator"], "factory": info["factory"], "token_address": token,
                "deployed_at": entry["creation_time"], "creation_tx": info["creation_tx"]}], tokens)
        else:
            drop_token_outputs(out, token, entry)
        flat = {"token_address": token, "pool_address": entry["pool_address"], "version": entry["version"], "split": entry["split"],
                "status": entry["status"], "sanity_status": entry.get("sanity_status"),
                **{k: entry.get(k) for k in ("fail_reason", "supply_rel_diff", "max_balance_rel_diff", "n_balance_mismatch",
                                             "balance_mismatch_share_of_supply", "negative_share_of_supply", "quality",
                                             "sync_mismatches", "supply_model")},
                "saturated_blocks": ";".join(map(str, entry.get("transfers", {}).get("saturated_blocks", []))) or None,
                "rpc_requests": entry.get("rpc_requests"),
                "transfers": entry.get("transfers", {}).get("transfers"), "transfers_partial": entry.get("transfers", {}).get("transfers_partial"),
                "liquidity_status": entry.get("liquidity", {}).get("liquidity_status"), "lp_status": entry.get("lp", {}).get("lp_status"),
                "holders_reconstructed": entry.get("snapshot", {}).get("reconstructed"), "network_requests": entry["network_requests"],
                "seconds": entry["seconds"], "error": entry["status"] if not entry["status"].startswith("ok") else None}
        merge_csv(out / "manifest.csv", MANIFEST_FIELDS, [flat], tokens)
        done += 1
        elapsed = time.monotonic() - run_started
        print(f"[{index}/{len(pools)}] {pool['version']} {token[:10]} {entry['status'][:40]} sanity={entry.get('sanity_status')} "
              f"transfers={flat['transfers']} partial={flat['transfers_partial']} lp={flat['lp_status']} "
              f"calls={entry['network_requests']}+{entry['rpc_requests']}rpc {entry['seconds']}s "
              f"(trung bình {elapsed / done:.0f}s/token, còn ~{(len(pools) - index) * elapsed / done / 60:.0f} phút)", flush=True)
        if generic_errors >= 3:
            print("3 token liên tiếp crash: dừng để kiểm tra mã.", flush=True)
            break
    write_json(out / "run_report.json", {"generated_at": utc_now(), "args": {k: str(v) for k, v in vars(args).items()},
                                         "network_requests": client.network_requests, "cache_hits": client.cache_hits,
                                         "rpc_requests": rpc.client.network_requests if rpc else 0, "tokens": done})
    print(f"Xong {done} token; {client.network_requests} lần gọi Blockscout, {rpc.client.network_requests if rpc else 0} dRPC "
          f"(ước {client.network_requests * CREDITS_PER_CALL} credit Blockscout)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
