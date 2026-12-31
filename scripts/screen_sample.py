"""Sàng lọc tuần tự để chọn nhóm A/B (quy tắc chốt 2026-11-12).

Làm gì:
1. Xáo ngẫu nhiên ứng viên của một chuỗi (seed cố định), mỗi token chỉ xét một pool.
2. EVM: bỏ token cũ (contract tạo > N ngày trước pool) TRƯỚC khi tốn lượt OHLCV.
3. Thu nến ngày GeckoTerminal từ ngày tạo pool, gán cutoff, xếp nhóm A (chỉ dùng nến <= cutoff).
4. Đủ điều kiện = có cutoff trong một tập VÀ còn hoạt động tại cutoff (volume TB 7 ngày lịch
   tới cutoff >= ngưỡng trong split.yaml; chốt 2026-11-13).
   B = token đủ điều kiện đầu tiên theo thứ tự ngẫu nhiên, tới khi đủ quota từng tập.
   A = token đạt tiêu chí A (không nằm trong B) tới khi đủ quota, hoặc hết trần sàng lọc.
5. Lọc trước (chuỗi trong `prefilter_swap_days_chains`, 2026-11-13): đếm ngày có log Swap qua
   Blockscout; pool chắc chắn < 7 ngày giao dịch thì bỏ qua GeckoTerminal. Pool bị loại vẫn
   tính vào trần sàng lọc, nên tập được chọn giống hệt khi không lọc trước, chỉ nhanh hơn.
   Base (2026-11-18): `logs` = Blockscout cho lọc trước và tuổi token; dRPC (`fallback_logs`) chỉ còn
   là dự phòng tuổi token khi Blockscout không có bản ghi tạo contract.

Vì sao B vẫn là mẫu ngẫu nhiên: thứ tự đã xáo trước, nên "đủ điều kiện đầu tiên" là bốc
ngẫu nhiên trong tập token đủ điều kiện. B có thể chứa token đạt tiêu chí A (cột meets_a).
Nến thu ở đây cũng là OHLCV ngày đợt 1.

Chạy:   .venv/bin/python scripts/screen_sample.py --chain solana
Chạy lại cùng lệnh sẽ đọc cache và tiếp tục (cache không tính vào giới hạn tốc độ).
"""
from __future__ import annotations

import argparse
import csv
import os
import random
import sys
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.activity import count_swap_days  # noqa: E402
from memecoin.collect.common import load_config, midnight, utc_now, write_csv, write_json  # noqa: E402
from memecoin.collect.evm import EvmReader  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.ohlcv import FIELDS as OHLCV_FIELDS, GeckoTerminal, demo_client  # noqa: E402
from memecoin.collect.window import token_is_new  # noqa: E402
from memecoin.model.sampling import allocate, assign_cutoff  # noqa: E402

SCREEN_FIELDS = ["order", "chain", "pool_address", "token_address", "dex", "version", "stratum", "creation_day",
                 "token_new", "token_age_evidence", "ohlcv_requested", "indexed", "error", "candles",
                 "cutoff", "split", "first_close", "cutoff_close", "price_ratio", "group_a",
                 "active_volume_usd", "active", "prefilter", "prefilter_swap_days", "prefilter_reason",
                 "selected_group"]
SETS = ("train", "validation", "test")


def secrets() -> tuple[str, ...]:
    return tuple(os.environ.get(k, "") for k in ("BLOCKSCOUT_API_KEY", "DRPC_API_KEY", "HELIUS_API_KEY"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", choices=["ethereum", "base", "solana"], required=True)
    parser.add_argument("--end", default="2026-11-12", help="Ngày UTC kết thúc nến (không gồm), cố định để replay")
    parser.add_argument("--budget", type=int, help="Ghi đè trần số pool thu OHLCV (mặc định từ split.yaml)")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--no-prefilter", action="store_true", help="Tắt lọc trước bằng log Swap (để đối chiếu)")
    parser.add_argument("--prefilter-cache-only", action="store_true",
                        help="Lọc trước chỉ đọc cache; thiếu cache → unknown → vẫn thu OHLCV (2026-11-20: "
                             "Blockscout Ethereum trả 524 liên tục cho getLogs dải lớn). Mẫu không đổi vì "
                             "lọc trước chỉ bỏ qua pool chắc chắn < 7 ngày giao dịch.")
    parser.add_argument("--prefetch-workers", type=int,
                        help="Số luồng hỏi trước log Swap (ghi đè `prefetch_workers` trong chains.yaml; 0 = tắt)")
    parser.add_argument("--clip-before", type=date.fromisoformat,
                        help="Pool tạo trước ngày này bị cửa sổ 180 ngày của GeckoTerminal cắt nến đầu đời → không "
                             "thu OHLCV, không chọn, ghi split=clipped_180d")
    parser.add_argument("--clip-from-order", type=int, default=0,
                        help="Chỉ áp --clip-before cho pool có thứ tự xáo >= số này (giữ nguyên các pool đã sàng lọc trước đó)")
    args = parser.parse_args()
    output = args.output or ROOT / f"data/interim/task2/screening/{args.chain}"
    split, chains = load_config("split.yaml"), load_config("chains.yaml")
    settings = split["sampling"]
    budget = args.budget or int(settings.get("screening_budget_pools_by_chain", {}).get(
        args.chain, settings["screening_budget_pools"]))
    quota = allocate(int(settings["per_group_per_chain"]), split)
    if not args.offline:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env", override=False)

    gecko_cfg = chains["common"]["ohlcv"]
    gecko = GeckoTerminal(HttpClient(ROOT, "geckoterminal", gecko_cfg["max_requests_per_minute"] / 60,
                                     offline=args.offline, max_requests=100000, secrets=secrets()), gecko_cfg,
                         demo=demo_client(ROOT, gecko_cfg, offline=args.offline, max_requests=100000))
    print(f"Nguồn nến khi thiếu cache: {'CoinGecko Demo (key)' if gecko.demo else 'GeckoTerminal keyless'}",
          flush=True)
    reader, age_fallback = None, None
    if args.chain != "solana":
        chain_cfg = chains[args.chain]

        def evm_reader(block: dict, *, offline: bool = False) -> EvmReader:
            client = HttpClient(ROOT, block.get("client_name", block["provider"]), block["max_requests_per_second"],
                                offline=args.offline or offline, max_requests=100000, secrets=secrets(),
                                max_attempts=int(block.get("retry_attempts", 4)))
            return EvmReader(args.chain, client, chain_cfg, logs_config=block)

        # Tuổi token + lọc trước đọc khối `logs` (Base từ 2026-11-18: Blockscout, khoá nhịp riêng `client_name`).
        reader = evm_reader(chain_cfg["logs"])
        if "fallback_logs" in chain_cfg:
            # Base: dRPC chỉ dùng khi Blockscout không có bản ghi tạo contract (eth_getCode như cách cũ).
            age_fallback = evm_reader(chain_cfg["fallback_logs"])
    # Reader riêng cho lọc trước: chỉ đọc cache khi có `--prefilter-cache-only`.
    prefilter_reader = evm_reader(chains[args.chain]["logs"], offline=True) \
        if reader is not None and args.prefilter_cache_only else reader

    source = ROOT / f"data/interim/task2/candidates/{args.chain}/pool_candidates.csv"
    candidates = list(csv.DictReader(source.open(encoding="utf-8")))
    random.Random(f"{split['seed']}:screen:{args.chain}").shuffle(candidates)
    start_ts, end_ts = None, midnight(args.end)
    now = min(end_ts, int(datetime.now(timezone.utc).timestamp()))
    use_prefilter = args.chain in settings.get("prefilter_swap_days_chains", []) and not args.no_prefilter
    # Ngày cutoff muộn nhất của mọi tập: swap sau ngày này không giúp token có cutoff trong tập nào.
    last_cutoff = max(date.fromisoformat(str(b["cutoff_end"])) for b in split["sets"].values())
    prefilter_counts = {"pass": 0, "reject": 0, "unknown": 0}

    selected = {"B": {s: [] for s in SETS}, "A": {s: [] for s in SETS}}
    screened, candles_out, seen_tokens = [], [], set()
    ohlcv_pools = 0
    stop_reason = "candidates_exhausted"

    def full(group: str) -> bool:
        return all(len(selected[group][s]) >= quota[s] for s in SETS)

    def flush() -> None:
        write_csv(output / "screened.csv", screened, SCREEN_FIELDS)
        write_csv(output / "ohlcv_day.csv", candles_out, OHLCV_FIELDS)
        write_csv(output / "selected.csv", [r for r in screened if r["selected_group"]], SCREEN_FIELDS)
        write_json(output / "progress.json", {"chain": args.chain, "updated_at": utc_now(), "quota_per_group": quota,
            "budget_pools": budget, "ohlcv_pools": ohlcv_pools, "rows_screened": len(screened),
            "selected": {g: {s: len(v) for s, v in sets.items()} for g, sets in selected.items()},
            "stop_reason": stop_reason, "gecko": gecko.client.stats(),
            "prefilter": {"enabled": use_prefilter, **prefilter_counts},
            "evm": reader.client.stats() if reader else None,
            "evm_age_fallback": age_fallback.client.stats() if age_fallback else None,
            "evm_prefetch": {"workers": workers,
                             "network_requests": sum(r.client.network_requests for r in list(warm_readers)),
                             "cache_hits": sum(r.client.cache_hits for r in list(warm_readers))},
            "candidates_total": len(candidates),
            "research_sample": "selection_pending_student_review"})

    def report_progress() -> None:
        if ohlcv_pools % 25 == 0:
            flush()
            sel = {g: sum(len(v) for v in s.values()) for g, s in selected.items()}
            extra = f", lọc trước {prefilter_counts}" if use_prefilter else ""
            print(f"{args.chain}: đã xét {ohlcv_pools}/{budget} pool (trần), dòng {len(screened)}, "
                  f"B={sel['B']}, A={sel['A']}{extra}", flush=True)

    # Reader Blockscout: hỏi tuổi token theo lô (đúng thứ tự xáo) để tiết kiệm credit; không đổi kết quả từng token.
    batch_size = int(reader.logs.get("creation_batch_size", 1)) if reader is not None and not reader.uses_rpc else 1
    token_order = list(dict.fromkeys(p["token_address"] for p in candidates)) if batch_size > 1 else []
    token_index = {t: i for i, t in enumerate(token_order)}
    prefetched: set[str] = set()

    # Hỏi trước log Swap song song (2026-11-18). Luồng phụ CHỈ làm ấm cache HTTP: vòng chính vẫn tự gọi
    # count_swap_days theo đúng thứ tự xáo và quyết định y như chạy tuần tự (phản hồi thành công được
    # cache theo request; lỗi không cache nên vòng chính tự thử lại). Mỗi luồng có HttpClient riêng
    # (requests.Session không an toàn đa luồng); nhịp gọi vẫn chung khoá file của provider.
    workers = args.prefetch_workers
    if workers is None and reader is not None:
        workers = int(reader.logs.get("prefetch_workers", 0))
    workers = workers or 0
    executor = ThreadPoolExecutor(max_workers=workers) if use_prefilter and workers > 0 and not args.offline else None
    lookahead = 8 * workers  # 2026-11-18: 4× để luồng phụ ngồi chờ vòng chính
    local = threading.local()
    warm_readers: list[EvmReader] = []
    warm_lock = threading.Lock()
    submitted_tokens: set[str] = set()
    next_submit = 0
    next_age_batch = 0  # chỉ số (trong token_order) của lô tuổi token kế tiếp cần làm ấm

    def warm_reader() -> EvmReader:
        if not hasattr(local, "reader"):
            local.reader = evm_reader(chains[args.chain]["logs"])
            with warm_lock:
                warm_readers.append(local.reader)
        return local.reader

    age_jobs: dict[int, Future] = {}

    def warm(pool: dict) -> None:
        try:
            reader_ = warm_reader()
            creation_ = date.fromisoformat(pool["creation_day"])
            if batch_size > 1:
                # Chờ lô tuổi token của pool này (đã nộp TRƯỚC job này, hàng đợi FIFO ⇒ đã có luồng
                # nhận, không thể kẹt) rồi đọc lại từ cache để có kết quả trong bộ nhớ của luồng này.
                start = token_index[pool["token_address"]] // batch_size * batch_size
                age_jobs[start].result()
                reader_.prefetch_contract_creations(token_order[start: start + batch_size])
            is_new, _ = token_is_new(reader_, pool["token_address"], creation_,
                                     int(settings["new_token_max_age_days"]))
            if is_new is False:
                # Token cũ: vòng chính bỏ qua trước bước lọc trước. Pool token cũ (USDC, WETH...) có
                # hàng nghìn swap/ngày, đếm thì tốn tới 50 lần gọi (đo 18/11: Ethereum ~8 lần gọi/pool).
                return
            count_swap_days(reader_, pool, chains[args.chain], creation_,
                            last_cutoff, int(split["min_history_days"]))
        except Exception:  # noqa: BLE001 — chỉ làm ấm cache; vòng chính tự xử lý lỗi
            pass

    def warm_age(start: int) -> None:
        # Cùng lô với vòng chính: token đi theo thứ tự xuất hiện đầu tiên nên lô luôn bắt đầu ở bội số
        # của batch_size ⇒ cùng tham số request ⇒ vòng chính đọc cache (đo 18/11: đây là nút thắt chính).
        try:
            warm_reader().prefetch_contract_creations(token_order[start: start + batch_size])
        except Exception:  # noqa: BLE001
            pass

    def submit_ahead(current: int) -> None:
        nonlocal next_submit, next_age_batch
        limit = min(len(candidates), current + 1 + lookahead)
        while next_submit < limit:
            ahead = candidates[next_submit]
            next_submit += 1
            if ahead["token_address"] in submitted_tokens or ahead["token_address"] in seen_tokens:
                continue  # vòng chính chỉ xét pool đầu tiên của mỗi token
            submitted_tokens.add(ahead["token_address"])
            if batch_size > 1:
                start = token_index[ahead["token_address"]] // batch_size * batch_size
                while next_age_batch <= start:
                    age_jobs[next_age_batch] = executor.submit(warm_age, next_age_batch)
                    next_age_batch += batch_size
            executor.submit(warm, ahead)

    for order, pool in enumerate(candidates):
        if executor is not None:
            submit_ahead(order)
        if full("A") and full("B"):
            stop_reason = "quotas_filled"
            break
        if ohlcv_pools >= budget:
            stop_reason = "budget_exhausted"
            break
        token = pool["token_address"]
        if token in seen_tokens:
            continue  # một token chỉ xét một pool (pool gặp trước theo thứ tự ngẫu nhiên)
        seen_tokens.add(token)
        creation = date.fromisoformat(pool["creation_day"])
        row = {"order": order, **{k: pool.get(k, "") for k in ("chain", "pool_address", "token_address", "dex",
               "version", "stratum", "creation_day")}, "selected_group": ""}
        if reader is not None:
            try:
                if batch_size > 1 and token not in prefetched:
                    batch = token_order[token_index[token]: token_index[token] + batch_size]
                    reader.prefetch_contract_creations(batch)
                    prefetched.update(batch)
                is_new, evidence = token_is_new(reader, token, creation, int(settings["new_token_max_age_days"]),
                                                fallback=age_fallback)
            except CollectionError as exc:
                # Lỗi nguồn (hết credit, mất mạng) thì DỪNG, không bỏ qua token: bỏ qua sẽ làm đổi mẫu
                # theo cách không tái tạo được. Lỗi không được cache, nên chạy lại là tiếp tục đúng chỗ.
                stop_reason = f"evm_error: {str(exc)[:200]}"
                break
            row.update(token_new=is_new, token_age_evidence=evidence.get("created_at") or evidence.get("checked_at")
                       or evidence.get("reason") or evidence.get("error"))
            if is_new is not True:
                row["ohlcv_requested"] = False
                screened.append(row)
                continue
        else:
            row["token_new"] = "pumpfun_mint"
        ohlcv_pools += 1  # trần tính cả pool bị lọc trước loại, để kết quả không đổi so với khi không lọc
        if args.clip_before and order >= args.clip_from_order and creation < args.clip_before:
            # Thiếu nến đầu đời thì không xác định được ngày giao dịch đầy đủ đầu tiên (tiêu chí A) và cutoff.
            row.update(ohlcv_requested=False, split="clipped_180d", error="clipped_180d")
            screened.append(row)
            report_progress()
            continue
        if use_prefilter:
            check = count_swap_days(prefilter_reader, pool, chains[args.chain], creation, last_cutoff,
                                    int(split["min_history_days"]))
            prefilter_counts[check.status] += 1
            row.update(prefilter=check.status, prefilter_swap_days=check.swap_days, prefilter_reason=check.reason)
            if check.passed is False:
                row.update(ohlcv_requested=False, split="no_cutoff")
                screened.append(row)
                report_progress()
                continue
        row["ohlcv_requested"] = True
        try:
            candles, report = gecko.collect(args.chain, pool["pool_address"], token, "day",
                                            midnight(creation), end_ts, max_pages=2, now=now)
            row.update(indexed=report["error"] is None, error=report["error"], candles=len(candles))
        except CollectionError as exc:
            candles = []
            row.update(indexed=False, error=str(exc)[:200], candles=0)
        if "Hết ngân sách" in str(row.get("error") or ""):
            # Hết trần lần gọi (vd Demo 7.000/lần chạy): DỪNG, không ghi pool này là lỗi; chạy lại sẽ tiếp từ cache.
            stop_reason = f"request_budget: {row['error'][:120]}"
            break
        candles_out.extend(candles)
        result = assign_cutoff(candles, creation, split)
        row.update(cutoff=result.cutoff, split=result.split, first_close=result.first_close,
                   cutoff_close=result.cutoff_close, price_ratio=result.price_ratio, group_a=result.group_a,
                   active_volume_usd=result.active_volume_usd, active=result.active)
        # Chỉ token còn hoạt động tại cutoff mới đủ điều kiện (2026-11-13).
        if result.split in SETS and result.active:
            if len(selected["B"][result.split]) < quota[result.split]:
                row["selected_group"] = "B"
            elif result.group_a and len(selected["A"][result.split]) < quota[result.split]:
                row["selected_group"] = "A"
            if row["selected_group"]:
                selected[row["selected_group"]][result.split].append(token)
        screened.append(row)
        report_progress()
    if executor is not None:
        executor.shutdown(wait=True, cancel_futures=True)
    flush()
    print(f"{args.chain}: xong ({stop_reason}). Xem {output / 'progress.json'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
