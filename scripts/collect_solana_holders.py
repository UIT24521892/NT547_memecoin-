"""Dựng holder snapshot Solana (Token-2022) tại cutoff cho token A/B và đối chiếu N tài khoản lớn nhất.

Script làm gì (module `memecoin.collect.solana_holders` giải thích cách dựng và kiểm):
- `--phase count`: với mỗi token, hỏi chương trình token của mint (`getAccountInfo`, 1 credit) và đếm số giao
  dịch tham chiếu mint từ lúc tạo tới hết ngày cutoff bằng chế độ chỉ chữ ký (10 credit/1.000). Ghi `plan.csv`.
  Token SPL cổ điển bỏ (bài thử 01/12: lệnh `Transfer` không ghi mint nên sót rất nhiều), không đếm.
- `--phase build`: với token Token-2022 có số giao dịch ≤ `--max-history-tx`, đọc full lịch sử, dựng số dư,
  đối chiếu tối đa `--top-accounts` tài khoản lớn nhất, xếp `quality`, ghi bảng gộp (cùng schema với
  `data/interim/evm_onchain/<chain>/`). Token không làm được vẫn có một dòng manifest `quality=reject` + `fail_reason`.

An toàn: mọi lời gọi qua HttpClient (cache + retry + rate limit dùng chung khoá "helius"); credit ước tính cộng
dồn vào `ledger.json`, chạm `--budget-credits` thì dừng; trước mỗi lô `--batch-size` token kiểm ổ đĩa, trống
< `--min-free-gb` thì dừng; sau mỗi token nén các body thô do chính lượt này ghi. Chạy lại đọc cache, không tốn
credit; `--offline` cấm gọi mạng.

Chạy:
  .venv/bin/python scripts/collect_solana_holders.py --phase count
  .venv/bin/python scripts/collect_solana_holders.py --phase build [--tokens MINT ...] [--max-history-tx 60000]
  .venv/bin/python scripts/collect_solana_holders.py --phase build --offline      # dựng lại từ cache
Đầu ra: data/interim/solana_holders/{plan.csv, holder_snapshots.csv, manifest.csv, ledger.json, tokens/<mint>/}
"""
from __future__ import annotations

import argparse
import os
import csv
import json
import shutil
import signal
import sys
import time
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import utc_now, write_csv, write_json  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.solana import HeliusReader  # noqa: E402
from memecoin.collect.solana_holders import (SPL_TOKEN, TOKEN_2022, BudgetExceeded, CreditLedger,  # noqa: E402
                                             HeliusHolders, HolderReplay, classify, compress_fresh, diagnose,
                                             holder_rows)

OUT = ROOT / "data/interim/solana_holders"
# Cùng cột với EVM (scripts/collect_evm_onchain.py SNAP_FIELDS) để bước feature đọc chung.
SNAP_FIELDS = ["chain", "token_address", "snapshot_time", "address", "balance_raw", "is_pool", "is_selected_pool",
               "is_hook", "is_burn", "is_creator", "is_factory", "is_contract", "is_known_cex", "complete", "sanity_status",
               "fail_reason", "max_balance_rel_diff", "quality"]
# Cột EVM trước, cột riêng Solana nối sau.
MANIFEST_FIELDS = ["token_address", "pool_address", "version", "split", "status", "sanity_status", "fail_reason",
                   "supply_rel_diff", "max_balance_rel_diff", "n_balance_mismatch", "balance_mismatch_share_of_supply",
                   "negative_share_of_supply", "quality", "sync_mismatches", "supply_model", "saturated_blocks",
                   "transfers", "transfers_partial", "liquidity_status", "lp_status", "holders_reconstructed",
                   "network_requests", "rpc_requests", "seconds", "error",
                   "selected_group", "cutoff", "token_program", "history_count", "history_cap", "supply_raw",
                   "total_balance_raw", "continuity_breaks", "accounts_with_breaks", "first_seen_nonzero",
                   "break_mass_share_of_supply", "supply_rel_diff_if_corrected", "token_accounts_positive", "holders_positive", "accounts_checked",
                   "accounts_unavailable", "check_methods", "ignored_after_cutoff", "credits_estimate", "collected_at"]
PLAN_FIELDS = ["token_address", "pool_address", "split", "selected_group", "cutoff", "create_time", "start", "end_exclusive",
               "token_program", "history_count", "history_count_complete", "history_over_count_cap", "count_pages",
               "count_credits", "status"]
ACCOUNT_FIELDS = ["token_account", "owner", "balance_raw", "last_signature", "last_block_time", "checked",
                  "onchain_balance_raw", "check_method", "check_signature", "check_block_time", "match"]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--phase", choices=["count", "build"], required=True)
    p.add_argument("--tokens", nargs="+", help="chỉ các mint này")
    p.add_argument("--splits", default="train,validation,test")
    p.add_argument("--count-cap", type=int, default=100_000, help="đếm tới khi vượt số giao dịch này (≤ ~1.010 credit/token)")
    p.add_argument("--max-history-tx", type=int, default=60_000, help="token có nhiều giao dịch hơn thì không dựng (reject)")
    p.add_argument("--top-accounts", type=int, default=150, help="số tài khoản lớn nhất đem đối chiếu (giống EVM)")
    p.add_argument("--budget-credits", type=int, default=150_000, help="trần credit ƯỚC TÍNH cho cả công việc (cộng dồn)")
    p.add_argument("--batch-size", type=int, default=10)
    p.add_argument("--min-free-gb", type=float, default=15.0)
    p.add_argument("--max-requests", type=int, default=20_000)
    p.add_argument("--include-classic", action="store_true", help="chẩn đoán: dựng cả token SPL cổ điển (không vào bảng chính)")
    p.add_argument("--output", default=str(OUT.relative_to(ROOT)))
    p.add_argument("--offline", action="store_true")
    p.add_argument("--provider", choices=["helius", "solanatracker"], default="helius",
                   help="nguồn RPC; solanatracker (đang thử, 07/12) bắt buộc --output khác thư mục mặc định")
    return p.parse_args()


def merge_csv(path: Path, fields: list[str], new_rows: list[dict[str, Any]], tokens: set[str]) -> None:
    """Giữ hàng của token khác, thay hàng của `tokens` bằng `new_rows` (khoá `token_address`)."""
    kept: list[dict[str, Any]] = []
    if path.exists():
        kept = [r for r in csv.DictReader(path.open(encoding="utf-8")) if r["token_address"] not in tokens]
    write_csv(path, kept + new_rows, fields)


def load_tokens(args: argparse.Namespace) -> list[dict[str, str]]:
    """Token A/B Solana (selected.csv) kèm thời điểm tạo, creator và cờ pump.fun từ creators.csv."""
    selected = pd.read_csv(ROOT / "data/interim/task2/screening/solana/selected.csv", dtype=str)
    selected = selected[selected["selected_group"].isin(["A", "B"]) & selected["split"].isin(args.splits.split(","))]
    creators = pd.read_csv(ROOT / "data/interim/solana_creator/creators.csv", dtype=str).set_index("token_address")
    rows = []
    for r in selected.to_dict("records"):
        if args.tokens and r["token_address"] not in args.tokens:
            continue
        c = creators.loc[r["token_address"]] if r["token_address"] in creators.index else None
        rows.append({**r, "create_time": None if c is None else c["create_time"],
                     "create_signature": None if c is None else c["create_signature"],
                     "creator": None if c is None else c["creator"],
                     "is_pump_create": None if c is None else c["is_pump_create"]})
    return rows


def window(token: dict[str, str]) -> tuple[int, int]:
    """[lúc tạo token, đầu ngày sau cutoff) theo Unix giây; snapshot tính tới 23:59:59 UTC ngày cutoff."""
    start = int(pd.Timestamp(token["create_time"]).timestamp())
    end = int((pd.Timestamp(token["cutoff"], tz="UTC") + pd.Timedelta(days=1)).timestamp())
    return start, end


def free_gb() -> float:
    return shutil.disk_usage(ROOT).free / 1e9


def load_ledger(out: Path, budget: int) -> CreditLedger:
    path = out / "ledger.json"
    spent = json.loads(path.read_text(encoding="utf-8"))["spent_estimate"] if path.exists() else 0
    return CreditLedger(budget=budget, spent=spent)


def save_ledger(out: Path, ledger: CreditLedger, note: str) -> None:
    path = out / "ledger.json"
    history = json.loads(path.read_text(encoding="utf-8")).get("runs", []) if path.exists() else []
    history.append({"at": utc_now(), "note": note, "spent_estimate_total": ledger.spent, "fresh_calls": ledger.calls})
    write_json(path, {"budget": ledger.budget, "spent_estimate": ledger.spent, "runs": history[-200:],
                      "basis": "ước tính theo bảng TFA_PRICING của solana_holders.py (Helius: full 10/100 tx, chữ ký 10/lần; "
                               "Solana Tracker: 5/lần gọi getTransactionsForAddress; RPC thường 1/lần)"})


def phase_count(args: argparse.Namespace, api: HeliusHolders, out: Path, tokens: list[dict[str, str]]) -> None:
    """Đếm kích thước lịch sử để lập kế hoạch credit trước khi đọc full."""
    plan_rows = []
    for i, token in enumerate(tokens, 1):
        mint = token["token_address"]
        row = {k: token.get(k) for k in PLAN_FIELDS}
        if not token.get("create_time"):
            row["status"] = "no_create_time"
            plan_rows.append(row)
            continue
        start, end = window(token)
        row.update({"start": start, "end_exclusive": end})
        before, hits = api.ledger.spent, api.cache_hits
        try:
            program = api.token_program(mint)
            row["token_program"] = program
            if program != TOKEN_2022:
                row["status"] = "spl_token_classic" if program == SPL_TOKEN else "token_program_unknown"
            else:
                counted = api.count_history(mint, start, end, args.count_cap)
                row.update({"history_count": counted["count"], "history_count_complete": counted["complete"],
                            "history_over_count_cap": counted["over_cap"], "count_pages": counted["pages"],
                            "status": "counted"})
        except CollectionError as exc:
            # Sửa 09/12: một lỗi mạng (429, mất kết nối) không còn làm dừng cả bước đếm. Token lỗi KHÔNG ghi vào
            # plan.csv, nên lần chạy lại sẽ đếm lại nó (phần đã gọi đọc từ cache).
            save_ledger(out, api.ledger, f"count {mint} lỗi")
            print(f"[{i}/{len(tokens)}] {token['split']} {mint[:10]} LỖI đếm: {str(exc)[:200]}", flush=True)
            continue
        row["count_credits"] = api.ledger.spent - before
        plan_rows.append(row)
        # Ghi sau MỖI token: bị ngắt giữa chừng vẫn giữ kế hoạch và sổ credit của các token đã đếm.
        merge_csv(out / "plan.csv", PLAN_FIELDS, [row], {mint})
        save_ledger(out, api.ledger, f"count {mint}")
        print(f"[{i}/{len(tokens)}] {token['split']} {mint[:10]} {row['status']} n={row.get('history_count')} "
              f"credit={row['count_credits']} cache_hits={api.cache_hits - hits} credit_total={api.ledger.spent}",
              flush=True)


def reject_entry(token: dict[str, str], reason: str, program: str | None, count: Any = None,
                 error: str = "") -> dict[str, Any]:
    """Dòng manifest cho token không dựng được (feature holder để trống)."""
    return {"token_address": token["token_address"], "pool_address": token["pool_address"], "version": token.get("dex"),
            "split": token["split"], "status": "not_reconstructed", "sanity_status": "not_reconstructed",
            "fail_reason": reason, "quality": "reject", "liquidity_status": "not_applicable", "lp_status": "not_applicable",
            "holders_reconstructed": False, "error": error, "selected_group": token["selected_group"],
            "cutoff": token["cutoff"], "token_program": program, "history_count": count, "collected_at": utc_now()}


def build_token(args: argparse.Namespace, api: HeliusHolders, token: dict[str, str], plan: dict[str, Any],
                tolerance: float) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Dựng + đối chiếu một token. Trả (dòng manifest, hàng snapshot, hàng tài khoản, tóm tắt JSON)."""
    mint, started = token["token_address"], time.monotonic()
    requests_before, credits_before = api.network_requests, api.ledger.spent
    start, end = window(token)
    replay = HolderReplay(mint=mint, cutoff_end=end)
    meta = api.replay_history(replay, start, end, max_transactions=args.max_history_tx + 1)
    history_complete = meta["complete"] and replay.transactions <= args.max_history_tx
    checks: list[dict[str, Any]] = []
    if history_complete:
        for account, value in replay.positive_accounts()[: args.top_accounts]:
            try:
                got = api.balance_at(account, mint, end, replay.last_sig.get(account), value)
            except BudgetExceeded:
                raise
            except CollectionError as exc:
                got = {"onchain": None, "method": "error", "signature": None, "block_time": None, "error": str(exc)[:200]}
            checks.append({"account": account, "reconstructed": value, **got})
    diagnosis = diagnose(checks, replay.supply) if checks else None
    verdict = classify(replay=replay, diagnosis=diagnosis, tolerance=tolerance, history_complete=history_complete)
    curve = replay.initial_mint_owner if (str(token.get("is_pump_create")) == "True") else None
    rows = holder_rows(replay, pool=token["pool_address"], creator=token.get("creator"), curve_owner=curve)
    stamp = (pd.Timestamp(end, unit="s", tz="UTC") - pd.Timedelta(seconds=1)).isoformat()
    complete = verdict["sanity_status"] == "pass"
    snap = [dict(r, chain="solana", token_address=mint, snapshot_time=stamp, complete=complete,
                 sanity_status=verdict["sanity_status"], fail_reason=verdict["fail_reason"],
                 max_balance_rel_diff=verdict["max_balance_rel_diff"], quality=verdict["quality"]) for r in rows]
    by_check = {c["account"]: c for c in checks}
    accounts = []
    for account, value in replay.positive_accounts():
        c = by_check.get(account)
        accounts.append({"token_account": account, "owner": replay.owner.get(account, ""), "balance_raw": value,
                         "last_signature": replay.last_sig.get(account), "last_block_time": replay.last_time.get(account),
                         "checked": c is not None, "onchain_balance_raw": None if c is None else c["onchain"],
                         "check_method": None if c is None else c["method"],
                         "check_signature": None if c is None else c["signature"],
                         "check_block_time": None if c is None else c["block_time"],
                         "match": None if c is None or c["onchain"] is None else int(c["onchain"]) == value})
    methods: dict[str, int] = {}
    for c in checks:
        methods[c["method"]] = methods.get(c["method"], 0) + 1
    entry = {"token_address": mint, "pool_address": token["pool_address"], "version": token.get("dex"),
             "split": token["split"], "status": "ok" if verdict["sanity_status"] == "pass" else
             ("ok_unchecked" if verdict["sanity_status"] == "unchecked" else "sanity_fail"),
             **{k: verdict[k] for k in ("sanity_status", "fail_reason", "supply_rel_diff", "max_balance_rel_diff",
                                         "n_balance_mismatch", "balance_mismatch_share_of_supply",
                                         "negative_share_of_supply", "quality", "break_mass_share_of_supply",
                                         "supply_rel_diff_if_corrected")},
             "supply_model": "token_balance_delta", "transfers": replay.transactions,
             "transfers_partial": not history_complete, "liquidity_status": "not_applicable",
             "lp_status": "not_applicable", "holders_reconstructed": bool(rows),
             "network_requests": api.network_requests - requests_before,
             "rpc_requests": len(checks), "seconds": round(time.monotonic() - started, 2),
             "error": "" if meta["complete"] else meta["stop_reason"], "selected_group": token["selected_group"],
             "cutoff": token["cutoff"], "token_program": plan.get("token_program"),
             "history_count": plan.get("history_count"), "history_cap": args.max_history_tx,
             "supply_raw": str(replay.supply), "total_balance_raw": str(replay.total_balance()),
             "continuity_breaks": replay.breaks, "accounts_with_breaks": len(replay.broken_accounts),
             "first_seen_nonzero": replay.first_seen_nonzero,
             "token_accounts_positive": len(replay.positive_accounts()), "holders_positive": len(rows),
             "accounts_checked": diagnosis["checked"] if diagnosis else 0,
             "accounts_unavailable": diagnosis["unavailable"] if diagnosis else 0,
             "check_methods": json.dumps(methods, sort_keys=True), "ignored_after_cutoff": replay.ignored_after_cutoff,
             "credits_estimate": api.ledger.spent - credits_before, "collected_at": utc_now()}
    summary = {"entry": entry, "history": meta, "diagnosis": diagnosis, "decimals": replay.decimals,
               "token_programs_seen": sorted(replay.programs), "duplicates": replay.duplicates,
               "bonding_curve_owner": curve, "creator": token.get("creator"), "max_block_time": replay.max_block_time,
               "window": {"start": start, "end_exclusive": end}}
    return entry, snap, accounts, summary


def phase_build(args: argparse.Namespace, api: HeliusHolders, out: Path, tokens: list[dict[str, str]],
                tolerance: float) -> None:
    plan_path = out / "plan.csv"
    plan = {r["token_address"]: r for r in csv.DictReader(plan_path.open(encoding="utf-8"))} if plan_path.exists() else {}
    for i, token in enumerate(tokens, 1):
        mint = token["token_address"]
        if (i - 1) % args.batch_size == 0:
            gb = free_gb()
            print(f"--- lô từ token {i}: ổ trống {gb:.1f} GB, credit ước tính {api.ledger.spent}", flush=True)
            if gb < args.min_free_gb:
                print(f"DỪNG: ổ trống {gb:.1f} GB < {args.min_free_gb} GB", flush=True)
                break
        p = plan.get(mint)
        if p is None:
            print(f"[{i}] {mint[:10]} chưa có trong plan.csv (chạy --phase count trước): bỏ qua", flush=True)
            continue
        program = p.get("token_program") or None
        count = int(p["history_count"]) if p.get("history_count") else None
        reason = None
        if p["status"] == "no_create_time":
            reason = "no_create_time"
        elif program != TOKEN_2022 and not (args.include_classic and program == SPL_TOKEN):
            reason = "spl_token_classic" if program == SPL_TOKEN else "token_program_unknown"
        elif count is None or count > args.max_history_tx:
            reason = "history_over_cap"
        if reason:
            entry = reject_entry(token, reason, program, count)
            merge_csv(out / "manifest.csv", MANIFEST_FIELDS, [entry], {mint})
            merge_csv(out / "holder_snapshots.csv", SNAP_FIELDS, [], {mint})
            print(f"[{i}/{len(tokens)}] {token['split']} {mint[:10]} reject ({reason}) n={count}", flush=True)
            continue
        try:
            entry, snap, accounts, summary = build_token(args, api, token, p, tolerance)
        except BudgetExceeded as exc:
            print(f"DỪNG: {exc}", flush=True)
            break
        except CollectionError as exc:
            entry = reject_entry(token, "collection_error", program, count, error=str(exc)[:300])
            merge_csv(out / "manifest.csv", MANIFEST_FIELDS, [entry], {mint})
            merge_csv(out / "holder_snapshots.csv", SNAP_FIELDS, [], {mint})
            print(f"[{i}/{len(tokens)}] {mint[:10]} LỖI {exc}", flush=True)
            continue
        finally:
            save_ledger(out, api.ledger, f"build {mint}")
        if (out / "manifest.csv").exists():
            # Chạy lại (phần lớn từ cache): CỘNG DỒN số lần gọi mạng/credit với các lượt trước, không ghi đè.
            old = {r["token_address"]: r for r in csv.DictReader((out / "manifest.csv").open(encoding="utf-8"))}.get(mint)
            if old and old.get("credits_estimate") not in (None, ""):
                entry["credits_estimate"] += int(float(old["credits_estimate"]))
                entry["network_requests"] += int(float(old.get("network_requests") or 0))
                if entry["seconds"] < float(old.get("seconds") or 0):
                    entry["seconds"] = float(old["seconds"])  # giữ thời gian của lượt gọi mạng chính
        folder = out / "tokens" / mint
        folder.mkdir(parents=True, exist_ok=True)
        write_csv(folder / "token_accounts.csv", accounts, ACCOUNT_FIELDS)
        write_json(folder / "summary.json", summary)
        merge_csv(out / "manifest.csv", MANIFEST_FIELDS, [entry], {mint})
        merge_csv(out / "holder_snapshots.csv", SNAP_FIELDS, snap, {mint})
        packed = compress_fresh(ROOT, api.ledger)
        print(f"[{i}/{len(tokens)}] {token['split']} {mint[:10]} {entry['quality']} tx={entry['transfers']} "
              f"breaks={entry['continuity_breaks']} supply_diff={entry['supply_rel_diff']} "
              f"mismatch={entry['balance_mismatch_share_of_supply']} checked={entry['accounts_checked']} "
              f"credit={entry['credits_estimate']} total={api.ledger.spent} {entry['seconds']}s "
              f"nén {packed['compressed']} file", flush=True)


def _terminate(signum: int, frame: Any) -> None:
    """SIGTERM → KeyboardInterrupt để khối `finally` kịp lưu sổ credit và nén raw."""
    raise KeyboardInterrupt


def main() -> None:
    signal.signal(signal.SIGTERM, _terminate)
    args = parse_args()
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
    chains = yaml.safe_load((ROOT / "configs/chains.yaml").read_text(encoding="utf-8"))
    config = chains["solana"]
    tolerance = float(chains["common"]["holder_snapshot"]["max_mismatch_share_of_supply"])
    out = ROOT / args.output
    std_client = None
    if args.provider == "helius":
        client = HttpClient(ROOT, "helius", config["rpc"]["max_requests_per_second"], max_requests=args.max_requests,
                            offline=args.offline, max_attempts=6)
        url = HeliusReader(client, config).url
    else:
        # Nguồn phụ đang thử: không bao giờ ghi chung thư mục với kết quả Helius (tránh trộn hai nguồn).
        if out.resolve() == OUT.resolve():
            raise SystemExit("--provider solanatracker phải đi kèm --output thư mục riêng.")
        rpc = config["rpc_solanatracker"]
        key = os.environ.get(rpc["key_env"], "")
        if not key and not args.offline:
            raise SystemExit(f"Thiếu {rpc['key_env']} trong .env.")
        client = HttpClient(ROOT, rpc["provider"], rpc["max_requests_per_second"], max_requests=args.max_requests,
                            offline=args.offline, max_attempts=6, secrets=(key,) if key else ())
        # Phương thức thường đi khoá nhịp riêng (provider "<tên>_std"): tổng 1 + 4 = 5 lần/giây = giới hạn chung.
        std_client = HttpClient(ROOT, rpc["provider"] + "_std", rpc["std_requests_per_second"],
                                max_requests=args.max_requests, offline=args.offline, max_attempts=6,
                                secrets=(key,) if key else ())
        url = f"{rpc['base_url']}?{rpc['key_param']}={key or '<redacted>'}"
    out.mkdir(parents=True, exist_ok=True)
    ledger = load_ledger(out, args.budget_credits)
    api = HeliusHolders(client, url, ledger, config["max_supported_transaction_version"], pricing=args.provider,
                        std_client=std_client)
    tokens = load_tokens(args)
    started = time.monotonic()
    try:
        if args.phase == "count":
            phase_count(args, api, out, tokens)
        else:
            phase_build(args, api, out, tokens, tolerance)
    except BudgetExceeded as exc:
        print(f"DỪNG: {exc}", flush=True)
    finally:
        compress_fresh(ROOT, api.ledger)
        save_ledger(out, api.ledger, f"{args.phase} kết thúc")
        print(json.dumps({"phase": args.phase, "tokens": len(tokens), "credit_estimate_total": ledger.spent,
                          **client.stats(), **({"std_" + k: v for k, v in std_client.stats().items()} if std_client else {}),
                          "seconds": round(time.monotonic() - started, 1)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
