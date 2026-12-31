"""Chọn nhóm C (token "hợp lệ" tham chiếu, 20/chuỗi) và thu nến ngày GeckoTerminal.

Làm gì: lấy danh mục meme công khai của CoinGecko (vốn hoá giảm dần), tìm pool chính bằng GeckoTerminal,
xáo ứng viên bằng seed, gán cutoff ngẫu nhiên trong train/validation/test (không rơi vào khoảng đệm),
lọc theo tiêu chí `group_c` trong configs/split.yaml (ĐỀ XUẤT, không phải từ paper), tới khi đủ 20/chuỗi.
Vì sao: C chỉ đo false positive (RQ4), không train, không vào chỉ số chính (docs/DATA_CARD.md).
Hạn chế: danh sách theo trạng thái hiện tại (survivorship); pool chính xấp xỉ bằng thanh khoản HIỆN TẠI
trong số pool tạo trước data_start, vì không dựng lại được thanh khoản tại cutoff bằng nguồn miễn phí.

Chạy:   .venv/bin/python scripts/select_group_c.py --chain base [--limit 3]
Chạy lại sẽ đọc cache; `--offline` không gọi mạng. Dùng CHUNG cache/khoá nhịp "geckoterminal" với screen_sample.py.
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, midnight, utc_now, write_csv, write_json  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.ohlcv import FIELDS as OHLCV_FIELDS, GeckoTerminal, normalized_address  # noqa: E402
from memecoin.model.group_c import SETS, draw_cutoff, evaluate  # noqa: E402
from memecoin.model.sampling import allocate  # noqa: E402

CG = "https://api.coingecko.com/api/v3"
FIELDS = ["order", "chain", "symbol", "coingecko_id", "pool_address", "token_address", "dex", "stratum",
          "creation_day", "cutoff", "split", "window_first_close", "cutoff_close", "price_ratio_window",
          "active_volume_usd", "candle_coverage", "market_cap_usd", "pool_liquidity_usd", "candles",
          "selected_group", "criteria", "reject_reasons", "error"]


def ab_tokens(chain: str) -> set[str]:
    """Token đã nằm trong A/B của chuỗi (đọc tại thời điểm chạy)."""
    path = ROOT / f"data/interim/task2/screening/{chain}/selected.csv"
    if not path.exists():
        return set()
    return {normalized_address(chain, r["token_address"]) for r in csv.DictReader(path.open(encoding="utf-8"))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", choices=["ethereum", "base", "solana", "all"], default="all")
    parser.add_argument("--end", default="2026-11-19", help="Ngày UTC kết thúc nến (không gồm), cố định để replay")
    parser.add_argument("--limit", type=int, help="Chỉ xét N ứng viên đầu mỗi chuỗi (chạy thử)")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "data/interim/task2/screening/group_c")
    args = parser.parse_args()
    split, chains = load_config("split.yaml"), load_config("chains.yaml")
    cfg = split["group_c"]
    quota_total = int(cfg["per_chain"])
    quota_base = allocate(quota_total, split)
    gcfg = chains["common"]["ohlcv"]
    gecko = GeckoTerminal(HttpClient(ROOT, "geckoterminal", gcfg["max_requests_per_minute"] / 60,
                                     offline=args.offline, max_requests=100000), gcfg)
    cg = HttpClient(ROOT, "coingecko", int(cfg["coingecko_requests_per_minute"]) / 60,
                    offline=args.offline, max_requests=500)
    end_ts = midnight(args.end)
    now = min(end_ts, int(datetime.now(timezone.utc).timestamp()))
    data_start = date.fromisoformat(str(split["data_start"]))
    pool_limit = data_start - timedelta(days=int(cfg["pool_created_before_data_start_days"]))
    platforms = cg.request("GET", f"{CG}/coins/list", params={"include_platform": "true"}).data
    platform_of = {c["id"]: c.get("platforms") or {} for c in platforms}
    selected_rows, screened, candles_out, progress = [], [], [], {}
    order = 0
    for chain in (["ethereum", "base", "solana"] if args.chain == "all" else [args.chain]):
        excluded = ab_tokens(chain)
        markets: dict[str, dict] = {}
        for page in range(1, int(cfg["markets_pages"]) + 1):
            data = cg.request("GET", f"{CG}/coins/markets", params={
                "vs_currency": "usd", "category": cfg["coingecko_categories"][chain],
                "order": "market_cap_desc", "per_page": 250, "page": page}).data
            for coin in data:
                markets[coin["id"]] = coin
            if len(data) < 250 or (data[-1].get("market_cap") or 0) < float(cfg["min_market_cap_usd"]):
                break
        pool_of_chain = cfg["coingecko_platform"][chain]
        cands, counts = [], {"in_category": len(markets), "below_market_cap": 0, "no_address": 0, "in_AB": 0}
        for coin in markets.values():
            address = (platform_of.get(coin["id"], {}).get(pool_of_chain) or "").strip()
            if not address:
                counts["no_address"] += 1
            elif (coin.get("market_cap") or 0) < float(cfg["min_market_cap_usd"]):
                counts["below_market_cap"] += 1
            elif normalized_address(chain, address) in excluded:
                counts["in_AB"] += 1
            else:
                cands.append({"coin": coin, "token": normalized_address(chain, address)})
        counts["candidates_after_static_filter"] = len(cands)
        rng = random.Random(f"{split['seed']}:groupc:{chain}")
        rng.shuffle(cands)
        cands = cands[: args.limit or int(cfg["max_candidates_examined_per_chain"])]
        remaining = dict(quota_base)
        chosen = 0
        for cand in cands:
            if chosen >= quota_total:
                break
            order += 1
            coin, token = cand["coin"], cand["token"]
            row = {"order": order, "chain": chain, "symbol": coin["symbol"], "coingecko_id": coin["id"],
                   "token_address": token, "stratum": "C", "market_cap_usd": coin.get("market_cap"),
                   "selected_group": "", "reject_reasons": "", "error": ""}
            screened.append(row)
            try:
                pools = gecko.token_pools(chain, token).data.get("data", [])
            except CollectionError as exc:
                row["error"] = f"token_pools: {exc}"[:200]
                continue
            infos = []
            for p in pools:
                a = p["attributes"]
                created = a.get("pool_created_at")
                infos.append({"pool": p["attributes"]["address"], "dex": p["relationships"]["dex"]["data"]["id"],
                              "created": date.fromisoformat(created[:10]) if created else None,
                              "liquidity_usd": float(a["reserve_in_usd"]) if a.get("reserve_in_usd") else None})
            old = [i for i in infos if i["created"] and i["created"] <= pool_limit and i["liquidity_usd"] is not None]
            if not old and not infos:
                row["reject_reasons"] = "no_pool"
                continue
            main = max(old, key=lambda i: i["liquidity_usd"]) if old else max(
                infos, key=lambda i: i["liquidity_usd"] or 0)
            row.update(pool_address=normalized_address(chain, main["pool"]), dex=main["dex"],
                       creation_day=main["created"], pool_liquidity_usd=main["liquidity_usd"])
            set_name, cutoff = draw_cutoff(rng, remaining, split)
            row.update(cutoff=cutoff, split=set_name)
            candles, report = gecko.collect(chain, main["pool"], token, "day", midnight(data_start), end_ts,
                                            max_pages=2, now=now)
            row["candles"] = len(candles)
            if report["error"]:
                row["error"] = report["error"][:200]
            ok, reasons, stats = evaluate(candles, cutoff, main, split)
            row.update(candle_coverage=round(stats["coverage"], 4), active_volume_usd=round(stats["active_volume_usd"], 2))
            upto = [c for c in candles if date.fromisoformat(c["ts"][:10]) <= cutoff and c["close"] is not None]
            if upto:
                row["window_first_close"], row["cutoff_close"] = upto[0]["close"], upto[-1]["close"]
                if upto[0]["close"]:
                    row["price_ratio_window"] = upto[-1]["close"] / upto[0]["close"]
            row["reject_reasons"] = ";".join(reasons)
            candles_out.extend(candles)
            if ok:
                row["selected_group"] = "C"
                row["criteria"] = "meme_category+cap>=min+pool_before_data_start+coverage+active_at_cutoff+liquidity"
                remaining[set_name] -= 1
                chosen += 1
                selected_rows.append(row)
            print(f"{chain} {coin['symbol']}: {set_name} {cutoff} ok={ok} {reasons}", flush=True)
            write_all(args.output, screened, selected_rows, candles_out)
        progress[chain] = {**counts, "examined": sum(1 for r in screened if r["chain"] == chain),
                           "selected": chosen, "selected_by_set": {s: quota_base[s] - remaining[s] for s in SETS},
                           "quota_by_set": quota_base}
        write_all(args.output, screened, selected_rows, candles_out)
        write_json(args.output / "progress.json", {
            "updated_at": utc_now(), "end": args.end, "per_chain_target": quota_total, "chains": progress,
            "geckoterminal": gecko.client.stats(), "coingecko": cg.stats(), "offline": args.offline,
            "note": "Ngưỡng group_c là đề xuất; C chỉ đo false positive; danh sách theo trạng thái hiện tại."})
    return 0


def write_all(output: Path, screened, selected, candles) -> None:
    write_csv(output / "screened_c.csv", screened, FIELDS)
    write_csv(output / "selected_c.csv", selected, FIELDS)
    write_csv(output / "ohlcv_day.csv", candles, OHLCV_FIELDS)


if __name__ == "__main__":
    raise SystemExit(main())
