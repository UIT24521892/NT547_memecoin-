"""Chuẩn bị cổng 22/11: đối chiếu TỰ ĐỘNG bộ đọc so số dư trên >= 2 sàn, xuất file để sinh viên kiểm tay.

Nguồn đối chiếu độc lập (không dùng lại chính số dư):
  1. `transfer_check`: tổng lệnh SPL transfer vào/ra kho pool trong chính giao dịch.
  2. `gecko_check`: endpoint trades của GeckoTerminal (chỉ có giao dịch gần đây) nếu tx nằm trong đó.
  3. `raydium_check`: bộ đọc riêng Raydium (opcode 16/17) cho 8 tx HEGE của bài thử 2026-11-05.
Cột `manual_check`, `annotator`, `note` để TRỐNG cho sinh viên; script không tự điền và không kết luận cổng.
Raw mới do HttpClient ghi dưới data/raw/<ngày thu>/; chạy lại dùng cache.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.solana_swaps import decode_swap, verify_row  # noqa: E402

PILOT = "solana_day_pilot/2026-11-05/run_20261106T155457_437217Z"
HEGE = "ULwSJmmpxmnRfpu6BjnK6rprKXqD5jXUmPpS1FxHXFy"
GECKO = "https://api.geckoterminal.com/api/v2/networks/solana/pools/{}/trades"
PER_POOL = 2          # số tx PumpSwap lấy mỗi pool (1 buy + 1 sell nếu có)
MAX_PUMP_POOLS = 6
MAX_GECKO_EXTRA = 8    # tx gần đây có trong Gecko trades
OUT = ROOT / "validation/solana_swap_gate_2211.csv"
FIELDS = ["exchange", "pool", "token_mint", "signature", "solscan", "block_time_utc", "reader_side",
          "reader_amount_token", "reader_amount_quote", "reader_quote", "reader_trader", "reader_trader_status",
          "transfer_check", "gecko_check", "raydium_check", "auto_result", "manual_check", "annotator", "note"]


def load_raw_tx(path: Path) -> dict | None:
    data = json.loads(path.read_text(encoding="utf-8"))
    data = data.get("result", data)
    return data if isinstance(data, dict) and "transaction" in data else None


def gecko_trades(client: HttpClient, pool: str) -> dict[str, dict]:
    try:
        data = client.request("GET", GECKO.format(pool)).data["data"]
    except CollectionError:
        return {}
    return {d["attributes"]["tx_hash"]: d["attributes"] for d in data}


def gecko_compare(row: dict, trade: dict | None) -> str:
    if trade is None:
        return "không có (ngoài phạm vi trades gần đây)"
    # Gecko: kind=buy/sell theo meme; from/to là hai chân. Lấy chân meme theo mint.
    meme_leg = trade["to_token_amount"] if trade["kind"] == "buy" else trade["from_token_amount"]
    quote_leg = trade["from_token_amount"] if trade["kind"] == "buy" else trade["to_token_amount"]
    problems = []
    if trade["kind"] != row["side"]:
        problems.append(f"chiều {trade['kind']}")
    if Decimal(meme_leg) != Decimal(row["amount_token"]):
        problems.append(f"meme {meme_leg}")
    # Gecko có thể cộng/trừ phí vào chân quote, nên quote chỉ so lỏng 2%.
    q, r = Decimal(quote_leg), Decimal(row["amount_quote"])
    if r == 0 or abs(q - r) / r > Decimal("0.02"):
        problems.append(f"quote {quote_leg}")
    return "khớp" if not problems else "LỆCH: " + ", ".join(problems)


def main() -> int:
    load_dotenv(ROOT / ".env", override=False)
    config = yaml.safe_load((ROOT / "configs/chains.yaml").read_text(encoding="utf-8"))["solana"]
    helius = HttpClient(ROOT, "helius", config["rpc"]["max_requests_per_second"], max_requests=200,
                        secrets=(os.environ.get("HELIUS_API_KEY", ""),))
    gecko = HttpClient(ROOT, "geckoterminal", 0.5, max_requests=100)
    rpc_url = config["rpc"]["base_url"] + "?api-key=" + os.environ["HELIUS_API_KEY"]
    rows: list[dict] = []

    def add(exchange: str, pool: str, mint: str, tx: dict, trade: dict | None, raydium: dict | None) -> None:
        res = decode_swap(tx, pool, mint)
        sig = tx["transaction"]["signatures"][0]
        base = {"exchange": exchange, "pool": pool, "token_mint": mint, "signature": sig,
                "solscan": f"https://solscan.io/tx/{sig}", "manual_check": "", "annotator": "", "note": ""}
        if not res.row:
            rows.append({**base, "transfer_check": "", "gecko_check": "", "raydium_check": "",
                         "auto_result": f"bộ đọc bỏ tx: {res.reason}"})
            return
        r = res.row
        check = verify_row(tx, r, mint)
        transfer_ok = check["meme_match"] and check["quote_match"]
        gk = gecko_compare(r, trade)
        rk = ""
        if raydium is not None:
            ok = (raydium["side"] == r["side"] and Decimal(raydium["amount_token"]) == Decimal(r["amount_token"])
                  and Decimal(raydium["amount_quote"]) == Decimal(r["amount_quote"]) and raydium["trader"] == r["trader"])
            rk = "khớp" if ok else "LỆCH"
        flags = [transfer_ok, not gk.startswith("LỆCH"), rk != "LỆCH"]
        rows.append({**base, "block_time_utc": __import__("datetime").datetime.fromtimestamp(
            r["block_time"], __import__("datetime").timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "reader_side": r["side"], "reader_amount_token": r["amount_token"], "reader_amount_quote": r["amount_quote"],
            "reader_quote": "WSOL" if r["quote_mint"].startswith("So1111") else "USDC", "reader_trader": r["trader"],
            "reader_trader_status": r["trader_status"],
            "transfer_check": "khớp" if transfer_ok else f"LỆCH {check}", "gecko_check": gk, "raydium_check": rk,
            "auto_result": "khớp tự động" if all(flags) else "LỆCH"})

    # --- Raydium: 8 tx HEGE của bài thử 2026-11-05
    ref = {r["signature"]: r for r in csv.DictReader(
        (ROOT / "data/interim" / PILOT / "swaps.csv").open(encoding="utf-8"))}
    pool_hege = next(iter(ref.values()))["pool_address"]
    hege_trades = {d["attributes"]["tx_hash"]: d["attributes"] for d in json.loads(
        (ROOT / "data/raw/2026-11-06/solana_pilot_hege/recent_trades.json").read_text())["data"]}
    for p in sorted((ROOT / "data/raw" / PILOT / "rpc").glob("*.json")):
        if p.name.endswith((".request.json", ".meta.json")):
            continue
        tx = load_raw_tx(p)
        if tx and tx["transaction"]["signatures"][0] in ref:
            sig = tx["transaction"]["signatures"][0]
            add("Raydium AMM", pool_hege, HEGE, tx, hege_trades.get(sig), ref[sig])

    # --- PumpSwap: (a) tx trong cửa sổ đã thu (đối chiếu transfer), (b) tx GẦN ĐÂY có trong trades của Gecko
    manifest = list(csv.DictReader((ROOT / "data/interim/solana_swaps/manifest.csv").open(encoding="utf-8")))
    seen: set[str] = set()

    def fetch(sig: str) -> dict:
        reply = helius.rpc(rpc_url, "getTransaction", [sig, {
            "encoding": "jsonParsed", "maxSupportedTransactionVersion": config["max_supported_transaction_version"],
            "commitment": "confirmed"}])
        return reply.data["result"]

    picked = 0
    all_trades: dict[str, dict[str, dict]] = {}
    for m in manifest:
        pool = m["pool_address"]
        all_trades[pool] = gecko_trades(gecko, pool)
        if picked >= MAX_PUMP_POOLS:
            continue
        swaps = list(csv.DictReader((ROOT / "data/interim/solana_swaps" / f"{pool}.csv").open(encoding="utf-8")))
        chosen = []
        for side in ("buy", "sell"):
            chosen += [x for x in swaps if x["side"] == side][len(swaps) // 3:][:1]   # lệch khỏi đầu cửa sổ
        if len(chosen) < PER_POOL:
            continue
        picked += 1
        for x in chosen:
            seen.add(x["tx_hash"])
            add("PumpSwap", pool, m["token_address"], fetch(x["tx_hash"]), all_trades[pool].get(x["tx_hash"]), None)
    mint_of = {m["pool_address"]: m["token_address"] for m in manifest}
    extra = 0
    for pool, trades in all_trades.items():
        for sig in list(trades)[:3]:
            if sig in seen or extra >= MAX_GECKO_EXTRA:
                continue
            seen.add(sig)
            extra += 1
            add("PumpSwap", pool, mint_of[pool], fetch(sig), trades[sig], None)

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    for ex in ("Raydium AMM", "PumpSwap"):
        sel = [r for r in rows if r["exchange"] == ex]
        ok = sum(r["auto_result"] == "khớp tự động" for r in sel)
        print(f"{ex}: {len(sel)} tx, khớp tự động {ok}/{len(sel)}")
        for r in sel:
            if r["auto_result"] != "khớp tự động":
                print("  ", r["signature"][:12], r["auto_result"], r["transfer_check"], r["gecko_check"], r["raydium_check"])
    print("gecko khớp:", sum(r["gecko_check"] == "khớp" for r in rows), "| helius", helius.stats(), "| gecko", gecko.stats())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
