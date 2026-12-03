"""Thu swap EVM (Ethereum/Base) cho mẫu đã chọn; chạy lại được từ cache, lưu tiến độ theo pool.

Chạy thử Base (tuần tự, 2 pool):
    .venv/bin/python scripts/collect_evm_swaps.py --chain base --limit-tokens 2
Chạy lại không gọi mạng (từ cache):  thêm --offline
Thêm dải ngày (vd. ngày bị gắn cờ):  --extra-ranges file.csv  (cột pool_address,start,end; ngày UTC gồm hai đầu)
Nhóm C (token tham chiếu, chỉ đo false positive; sinh viên quyết định 2026-12-02):  --group-c
    đọc data/interim/task2/screening/group_c/selected_c.csv, ghi data/interim/evm_swaps_c/<chain>/ (không đụng A/B).
    Quote token lấy từ cache GeckoTerminal `token_pools` (gọi mạng nếu chưa có); số chữ số thập phân của quote
    đọc qua Blockscout (pool C có thể ghép USDC 6 chữ số, A/B chỉ có WETH/ETH 18 chữ số).

Đầu ra: data/interim/evm_swaps/<chain>/{swaps.csv,pools.csv,report.json,pools/<pool>.csv|.json}.
Raw HTTP ở data/raw/<ngày>/blockscout*/ (chỉ ghi thêm). Không đọc/in key.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now, write_csv, write_json  # noqa: E402
from memecoin.collect.evm import EvmReader  # noqa: E402
from memecoin.collect.evm_swaps import (FIELDS, POOL_FIELDS, collect_pool, default_ranges, load_pools,  # noqa: E402
                                        merge_ranges, protocol_of, token_decimals)
from memecoin.collect.group_c import group_c_evm_pools  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402

CREDITS_PER_CALL = 20  # Blockscout, đo 2026-11-13 (dashboard); chỉ là ước tính


def read_extra(path: Path | None) -> dict[str, list[tuple[date, date]]]:
    extra: dict[str, list[tuple[date, date]]] = {}
    if path:
        for row in csv.DictReader(path.open(encoding="utf-8")):
            extra.setdefault(row["pool_address"].lower(), []).append(
                (date.fromisoformat(row["start"]), date.fromisoformat(row["end"])))
    return extra



def pool_meta(chain: str, pool: dict[str, str], stamp: list[str]) -> dict[str, str]:
    """Cột mô tả pool trong pools.csv; dùng chung cho pool mới thu, pool bỏ qua (đã xong) và pool lỗi."""
    return {"chain": chain, "pool_address": pool["pool_address"].lower(), "token_address": pool["token_address"],
            "dex": pool["dex"], "version": pool["version"], "split": pool["split"],
            "selected_group": pool["selected_group"], "cutoff": pool["cutoff"], "ranges": ";".join(stamp)}

def gecko_quote_lookup(chain: str, offline: bool):
    """Hàm `quote_of(row)` cho nhóm C: quote token của đúng pool trong `token_pools` GeckoTerminal (dùng cache)."""
    from memecoin.collect.ohlcv import GeckoTerminal
    gcfg = load_config("chains.yaml")["common"]["ohlcv"]
    gecko = GeckoTerminal(HttpClient(ROOT, "geckoterminal", gcfg["max_requests_per_minute"] / 60,
                                     offline=offline, max_requests=100), gcfg)

    def quote_of(row: dict[str, str]) -> str:
        for p in gecko.token_pools(chain, row["token_address"]).data.get("data", []):
            if p["attributes"]["address"].lower() == row["pool_address"].lower():
                rel = p["relationships"]
                base = rel["base_token"]["data"]["id"].split("_", 1)[1].lower()
                if base != row["token_address"].lower():
                    raise CollectionError(f"Pool {row['pool_address']}: base token GeckoTerminal khác token C.")
                return rel["quote_token"]["data"]["id"].split("_", 1)[1]
        raise CollectionError(f"Không thấy pool {row['pool_address']} trong token_pools của {row['token_address']}.")
    return quote_of


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chain", choices=["ethereum", "base"], required=True)
    parser.add_argument("--offline", action="store_true", help="Chỉ đọc cache, không gọi mạng")
    parser.add_argument("--limit-tokens", type=int, help="Chỉ lấy N pool đầu (theo selected.csv sau khi lọc)")
    parser.add_argument("--protocols", help="Lọc, vd. v2,v3,v4,aerodrome")
    parser.add_argument("--pool", action="append", help="Chỉ pool này (lặp lại được)")
    parser.add_argument("--days", type=int, default=7, help="Số ngày UTC kết thúc ở cutoff (mặc định 7)")
    parser.add_argument("--cap", type=int, help="Trần swap/token (mặc định chains.yaml common.swap_cap_per_token)")
    parser.add_argument("--extra-ranges", type=Path)
    parser.add_argument("--count-only", action="store_true",
                        help="Chỉ đếm log Swap theo pool (không gọi gettxinfo) để ước tính thời gian; ghi counts.csv")
    parser.add_argument("--force", action="store_true", help="Làm lại pool đã xong (vẫn dùng cache HTTP)")
    parser.add_argument("--read-timeout", type=float, default=60.0, help="Giây chờ phản hồi (Ethereum getLogs chậm: thử 240)")
    parser.add_argument("--chunk-blocks", type=int, help="Cắt dải block thành đoạn N block (mặc định: Ethereum 3600, Base không cắt)")
    parser.add_argument("--max-attempts", type=int, default=4)
    parser.add_argument("--max-requests", type=int, default=20000)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--group-c", action="store_true",
                        help="Thu nhóm C (selected_c.csv), mặc định ghi data/interim/evm_swaps_c/<chain>/")
    args = parser.parse_args()
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)

    config = load_config("chains.yaml")
    chain_cfg = config[args.chain]
    cap = args.cap or int(config["common"]["swap_cap_per_token"])   # 50.000 từ 2026-11-20 (PLAN 4.3)
    logs = chain_cfg["logs"]
    secrets = tuple(os.environ.get(k, "") for k in ("BLOCKSCOUT_API_KEY", "DRPC_API_KEY", "HELIUS_API_KEY"))
    client = HttpClient(ROOT, logs.get("client_name", logs["provider"]), logs["max_requests_per_second"],
                        offline=args.offline, max_requests=args.max_requests, secrets=secrets,
                        read_timeout=args.read_timeout, max_attempts=args.max_attempts)
    reader = EvmReader(args.chain, client, chain_cfg, logs_config=logs)

    chunk = args.chunk_blocks if args.chunk_blocks is not None else (3600 if args.chain == "ethereum" else None)
    pools = group_c_evm_pools(args.chain, gecko_quote_lookup(args.chain, args.offline)) if args.group_c \
        else load_pools(args.chain)
    if args.protocols:
        wanted = set(args.protocols.split(","))
        pools = [p for p in pools if protocol_of(p) in wanted]
    if args.pool:
        wanted_pools = {p.lower() for p in args.pool}
        pools = [p for p in pools if p["pool_address"].lower() in wanted_pools]
    if args.limit_tokens:
        pools = pools[: args.limit_tokens]
    extra = read_extra(args.extra_ranges)
    out = args.output or ROOT / f"data/interim/{'evm_swaps_c' if args.group_c else 'evm_swaps'}/{args.chain}"
    (out / "pools").mkdir(parents=True, exist_ok=True)

    if args.count_only:
        from memecoin.collect.evm_swaps import fetch_swap_logs
        counts = []
        for pool in pools:
            ranges = merge_ranges(default_ranges(date.fromisoformat(pool["cutoff"]), args.days)
                                  + extra.get(pool["pool_address"].lower(), []))
            logs_found, info = fetch_swap_logs(reader, pool, chain_cfg, ranges, cap, chunk_blocks=chunk)
            counts.append({"chain": args.chain, "pool_address": pool["pool_address"], "version": pool["version"],
                           "cutoff": pool["cutoff"], "swaps": len(logs_found), "swaps_partial": info["swaps_partial"],
                           "log_calls": info["log_calls"]})
            print(counts[-1], flush=True)
        write_csv(out / "counts.csv", counts, list(counts[0]) if counts else [])
        total = sum(c["swaps"] for c in counts)
        print(f"Tổng {total} swap/{len(counts)} pool; gettxinfo tối đa ≈ {total} lần (ít hơn khi nhiều swap chung giao dịch)")
        return 0
    started, pool_rows, all_swaps = time.monotonic(), [], []
    for index, pool in enumerate(pools, 1):
        pool_id = pool["pool_address"].lower()
        ranges = merge_ranges(default_ranges(date.fromisoformat(pool["cutoff"]), args.days) + extra.get(pool_id, []))
        done = out / "pools" / f"{pool_id}.json"
        csv_path = out / "pools" / f"{pool_id}.csv"
        stamp = [f"{a}..{b}" for a, b in ranges]
        if done.exists() and csv_path.exists() and not args.force:
            import json
            report = json.loads(done.read_text(encoding="utf-8"))
            # Pool chạm trần theo cách cũ (giữ phần đầu cửa sổ) phải thu lại; pool đủ cửa sổ thì chiều đọc không đổi kết quả.
            # Pool đủ cửa sổ thì trần/chiều đọc không đổi kết quả → giữ. Pool partial chỉ giữ khi cùng trần và cùng chiều.
            partial = str(report.get("swaps_partial")) == "True"
            same_rule = report.get("cap") == cap and report.get("cap_order") == "newest_first"
            if report.get("ranges") == stamp and (not partial or same_rule):
                swaps = list(csv.DictReader(csv_path.open(encoding="utf-8")))
                print(f"[{index}/{len(pools)}] bỏ qua (đã xong) {pool['version']} {pool_id[:12]} {len(swaps)} swap", flush=True)
                all_swaps += swaps
                pool_rows.append({k: report.get(k) for k in POOL_FIELDS} | pool_meta(args.chain, pool, stamp))
                continue
        before = client.network_requests
        t0 = time.monotonic()
        try:
            if args.group_c:   # A/B giữ mặc định 18 chữ số (WETH/ETH); C đọc thật vì có pool ghép USDC
                pool = dict(pool, quote_decimals=token_decimals(reader, pool["quote_token"]))
            swaps, report, _ = collect_pool(reader, pool, chain_cfg, ranges, cap, chunk_blocks=chunk)
        except CollectionError as exc:
            print(f"[{index}/{len(pools)}] LỖI {pool_id[:12]}: {exc} (chạy lại sẽ đọc tiếp từ cache)", flush=True)
            pool_rows.append(pool_meta(args.chain, pool, stamp)
                             | {"complete": False, "stop_reason": f"error: {str(exc)[:100]}"})
            continue
        report.update(cap=cap, quote_token=pool["quote_token"], quote_decimals=pool.get("quote_decimals", 18),
                      network_requests=client.network_requests - before,
                      seconds=round(time.monotonic() - t0, 2), collected_at=utc_now())
        write_csv(csv_path, swaps, FIELDS)
        write_json(done, report)
        print(f"[{index}/{len(pools)}] {pool['version']:9s} {pool_id[:12]} swaps={report['swaps']} "
              f"partial={report['swaps_partial']} unresolved={report['unresolved']} "
              f"requests={report['network_requests']} {report['seconds']}s", flush=True)
        all_swaps += swaps
        pool_rows.append({k: report.get(k) for k in POOL_FIELDS} | pool_meta(args.chain, pool, stamp))
    write_csv(out / "swaps.csv", all_swaps, FIELDS)
    write_csv(out / "pools.csv", pool_rows, POOL_FIELDS)
    stats = client.stats()
    write_json(out / "report.json", {
        "chain": args.chain, "generated_at": utc_now(), "pools": len(pool_rows), "swaps": len(all_swaps),
        "partial_pools": sum(1 for r in pool_rows if str(r.get("swaps_partial")) == "True"),
        "network_requests": stats["network_requests"], "cache_hits": stats["cache_hits"],
        "estimated_credits": stats["network_requests"] * CREDITS_PER_CALL, "cap": cap, "days": args.days,
        "seconds": round(time.monotonic() - started, 1), "offline": args.offline})
    print(f"Xong: {len(pool_rows)} pool, {len(all_swaps)} swap, {stats['network_requests']} lần gọi mạng, "
          f"~{stats['network_requests'] * CREDITS_PER_CALL} credit, {time.monotonic() - started:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
