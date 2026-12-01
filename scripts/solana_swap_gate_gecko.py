"""Cổng 22/11 (tiêu chí sửa 30/11): đối chiếu TỰ ĐỘNG bộ đọc swap Solana với trades của GeckoTerminal.

Module làm gì: lấy các giao dịch GẦN ĐÂY mà GeckoTerminal liệt kê cho từng pool, tải chính giao dịch đó
qua Helius, cho bộ đọc so số dư giải mã, rồi so chiều mua/bán, lượng meme, lượng quote và ví giao dịch.
Vì sao cần: GeckoTerminal giải mã bằng code của họ, nên đây là nguồn độc lập với bộ đọc của đồ án
(khác `transfer_check`, vốn dùng chung dữ liệu thô với bộ đọc).

Quy tắc chọn giao dịch được cố định TRƯỚC khi xem kết quả (không chọn ca đẹp):
  - mỗi pool PumpSwap trong mẫu: `--per-pool` giao dịch mới nhất theo thứ tự Gecko trả về;
  - pool Raydium HEGE của bài thử: `--raydium` giao dịch mới nhất;
  - giao dịch có nhiều dòng trade trong cùng tx_hash (đi nhiều chặng) bị loại và ĐẾM riêng,
    vì bộ đọc ghi một dòng ròng cho mỗi tx còn Gecko ghi từng chặng.
Mọi ca lệch đều được ghi vào CSV và in ra; script không tự kết luận cổng.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.solana_swaps import decode_swap, verify_row  # noqa: E402

HEGE_MINT = "ULwSJmmpxmnRfpu6BjnK6rprKXqD5jXUmPpS1FxHXFy"
HEGE_POOL = "CJcu7ciRHBHu4BDnpLgAUm1A6iSp9RuhJMG36rjjrxnd"   # Raydium AMM, bài thử 2026-11-06
FIELDS = ["exchange", "pool", "token_mint", "signature", "solscan", "block_time_utc",
          "reader_side", "reader_amount_token", "reader_amount_quote", "reader_trader", "reader_trader_status",
          "gecko_kind", "gecko_meme_amount", "gecko_quote_amount", "gecko_tx_from",
          "transfer_check", "gecko_check", "trader_vs_gecko_from", "result"]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--per-pool", type=int, default=4, help="số giao dịch mới nhất lấy ở mỗi pool PumpSwap")
    p.add_argument("--raydium", type=int, default=15, help="số giao dịch mới nhất lấy ở pool Raydium HEGE")
    p.add_argument("--offline", action="store_true", help="chỉ đọc cache, không gọi mạng")
    p.add_argument("--output", default=f"validation/solana_swap_gate_gecko_{datetime.now(timezone.utc):%Y-%m-%d}.csv")
    return p.parse_args()


def sample_pools() -> list[tuple[str, str, str]]:
    """Danh sách (sàn, pool, mint): pool Raydium HEGE + các pool PumpSwap đã thu swap."""
    pools = [("Raydium AMM", HEGE_POOL, HEGE_MINT)]
    seen = {HEGE_POOL}
    with (ROOT / "data/interim/solana_swaps/manifest.csv").open(encoding="utf-8") as f:
        for m in csv.DictReader(f):
            if m["pool_address"] not in seen:
                seen.add(m["pool_address"])
                pools.append(("PumpSwap", m["pool_address"], m["token_address"]))
    return pools


def recent_trades(client: HttpClient, base_url: str, pool: str) -> tuple[list[dict], int]:
    """Trades gần đây của một pool (mới nhất trước) và số tx bị loại vì có nhiều chặng."""
    try:
        data = client.request("GET", f"{base_url}/networks/solana/pools/{pool}/trades").data["data"]
    except CollectionError:
        return [], 0
    trades = [d["attributes"] for d in data]
    per_tx = Counter(t["tx_hash"] for t in trades)
    single = [t for t in trades if per_tx[t["tx_hash"]] == 1]
    return single, sum(1 for n in per_tx.values() if n > 1)


def gecko_legs(trade: dict) -> tuple[str, str]:
    """Trả (lượng meme, lượng quote) theo chiều: buy thì nhận meme, sell thì đưa meme."""
    if trade["kind"] == "buy":
        return trade["to_token_amount"], trade["from_token_amount"]
    return trade["from_token_amount"], trade["to_token_amount"]


def compare(row: dict, trade: dict) -> str:
    """So chiều, lượng meme (chính xác) và lượng quote (lỏng 2% vì Gecko có thể tính cả phí)."""
    meme, quote = gecko_legs(trade)
    problems = []
    if trade["kind"] != row["side"]:
        problems.append(f"chiều {trade['kind']}")
    if Decimal(meme) != Decimal(row["amount_token"]):
        problems.append(f"meme {meme}")
    q, r = Decimal(quote), Decimal(row["amount_quote"])
    if r == 0 or abs(q - r) / r > Decimal("0.02"):
        problems.append(f"quote {quote}")
    return "khớp" if not problems else "LỆCH: " + ", ".join(problems)


def check_one(exchange: str, pool: str, mint: str, tx: dict, trade: dict) -> dict:
    """Giải mã một tx bằng bộ đọc của đồ án rồi đối chiếu với dòng trade của Gecko."""
    sig = trade["tx_hash"]
    meme, quote = gecko_legs(trade)
    out = {"exchange": exchange, "pool": pool, "token_mint": mint, "signature": sig,
           "solscan": f"https://solscan.io/tx/{sig}", "gecko_kind": trade["kind"],
           "gecko_meme_amount": meme, "gecko_quote_amount": quote, "gecko_tx_from": trade["tx_from_address"]}
    res = decode_swap(tx, pool, mint)
    if not res.row:
        return {**out, "result": f"bộ đọc bỏ tx: {res.reason}"}
    r = res.row
    v = verify_row(tx, r, mint)
    transfer_ok = v["meme_match"] and v["quote_match"]
    gk = compare(r, trade)
    return {**out,
            "block_time_utc": datetime.fromtimestamp(r["block_time"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "reader_side": r["side"], "reader_amount_token": r["amount_token"],
            "reader_amount_quote": r["amount_quote"], "reader_trader": r["trader"],
            "reader_trader_status": r["trader_status"],
            "transfer_check": "khớp" if transfer_ok else f"LỆCH {v}", "gecko_check": gk,
            # Chỉ để mô tả: Gecko ghi ví GỬI tx, bộ đọc tìm ví thật sự đổi token; khác nhau chưa chắc là sai.
            "trader_vs_gecko_from": "giống" if r["trader"] == trade["tx_from_address"] else "khác",
            "result": "khớp" if gk == "khớp" and transfer_ok else "LỆCH"}


def main() -> int:
    args = parse_args()
    load_dotenv(ROOT / ".env", override=False)
    chains = yaml.safe_load((ROOT / "configs/chains.yaml").read_text(encoding="utf-8"))
    sol, ohlcv = chains["solana"], chains["common"]["ohlcv"]
    key = os.environ.get("HELIUS_API_KEY", "")
    helius = HttpClient(ROOT, "helius", sol["rpc"]["max_requests_per_second"], max_requests=400,
                        secrets=(key,), offline=args.offline)
    # refresh=True: trades thay đổi liên tục, không dùng lại phản hồi cũ (raw mới ghi theo ngày thu).
    gecko = HttpClient(ROOT, "geckoterminal", ohlcv["max_requests_per_minute"] / 60, max_requests=120,
                       offline=args.offline, refresh=not args.offline)
    rpc_url = sol["rpc"]["base_url"] + "?api-key=" + key
    rows: list[dict] = []
    multi_leg = pools_with_trades = 0
    pools = sample_pools()
    for exchange, pool, mint in pools:
        trades, skipped = recent_trades(gecko, ohlcv["base_url"], pool)
        multi_leg += skipped
        pools_with_trades += bool(trades)
        for trade in trades[: args.raydium if exchange == "Raydium AMM" else args.per_pool]:
            reply = helius.rpc(rpc_url, "getTransaction", [trade["tx_hash"], {
                "encoding": "jsonParsed", "commitment": "confirmed",
                "maxSupportedTransactionVersion": sol["max_supported_transaction_version"]}])
            if reply.data.get("result") is None:
                rows.append({"exchange": exchange, "pool": pool, "token_mint": mint,
                             "signature": trade["tx_hash"], "result": "Helius không trả giao dịch"})
                continue
            rows.append(check_one(exchange, pool, mint, reply.data["result"], trade))

    out = ROOT / args.output
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    summary = {"output": args.output, "pools_checked": len(pools), "pools_with_recent_trades": pools_with_trades,
               "multi_leg_tx_skipped": multi_leg, "tx_total": len(rows),
               "by_exchange": {ex: dict(Counter(r["result"].split(":")[0] for r in rows if r["exchange"] == ex))
                               for ex in ("Raydium AMM", "PumpSwap")},
               "trader_vs_gecko_from": dict(Counter(r.get("trader_vs_gecko_from", "n/a") for r in rows)),
               "trader_status": dict(Counter(r.get("reader_trader_status", "n/a") for r in rows)),
               "helius": helius.stats(), "gecko": gecko.stats()}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    for r in rows:
        if r["result"] != "khớp":
            print("  KHÔNG KHỚP", r["exchange"], r["signature"][:16], r["result"],
                  r.get("gecko_check", ""), r.get("transfer_check", ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
