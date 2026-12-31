"""Thu swap EVM có địa chỉ trader cho mẫu Ethereum/Base (V2, V3, V4, Aerodrome classic).

Làm gì: với mỗi pool trong `selected.csv`, lấy log Swap trong các dải ngày cần dùng (mặc định 7 ngày UTC
kết thúc ở ngày cutoff, gồm cả ngày cutoff), giải mã chiều mua/bán theo token meme, và lấy trader.

Vì sao `trader` = `tx.from`: log Swap chỉ có `sender` (thường là router/PoolManager) và `recipient`.
Người ký giao dịch là `tx.from`, nên đó là địa chỉ khởi tạo giao dịch; nếu đi qua bot, aggregator hoặc ví
smart contract thì CHƯA chắc là người dùng cuối. Hai cột phụ `swap_sender`, `swap_recipient` được giữ lại.

Dải ngày: hàm nhận danh sách (ngày đầu, ngày cuối) bất kỳ, nên sau này thêm ngày bị gắn cờ wash trading
bằng `--extra-ranges` mà không phải sửa code. Trần `cap` swap/token; vượt thì `swaps_partial=True`
và chỉ giữ `cap` swap MỚI NHẤT (sát cutoff) theo (block, logIndex) — đọc từ cuối dải lùi về
(từ 2026-11-20; trước đó giữ phần đầu cửa sổ).

Không gọi GeckoTerminal. `amount_usd` để trống trừ khi truyền bảng giá giờ có sẵn (`attach_usd`).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from .common import ROOT, iso_time, midnight
from .evm import EvmReader, as_int, log_matches_filter
from .http import CollectionError
from .swaps import SWAP_TOPICS, V4_SWAP, decode_amounts

NATIVE = "0x0000000000000000000000000000000000000000"
QUOTE_DECIMALS = 18  # WETH (Ethereum, Base) và ETH gốc đều 18 chữ số thập phân.

FIELDS = ["chain", "pool_address", "token_address", "quote_token", "dex", "version", "tx_hash", "event_index",
          "block_number", "block_time", "trader", "trader_method", "side", "amount_token", "amount_quote",
          "amount_usd", "usd_method", "amount_token_raw", "amount_quote_raw", "swap_sender", "swap_recipient",
          "tx_to", "hooks", "swaps_partial", "source", "collected_at", "raw_ref", "tx_raw_ref"]
POOL_FIELDS = ["chain", "pool_address", "token_address", "dex", "version", "split", "selected_group", "cutoff",
               "ranges", "swaps", "swaps_partial", "stop_reason", "log_calls", "unresolved", "complete"]


def protocol_of(pool: dict[str, Any]) -> str:
    """Aerodrome có version 'v2'/'stable' nhưng topic Swap riêng, nên xét dex trước (như activity.swap_filter)."""
    if pool.get("dex") == "aerodrome":
        return "aerodrome"
    if pool["version"] in ("v2", "v3", "v4"):
        return pool["version"]
    raise ValueError(f"Chưa hỗ trợ phiên bản pool {pool['version']!r}.")


def swap_query(pool: dict[str, Any], chain_config: dict[str, Any]) -> tuple[str, list[Any]]:
    """Địa chỉ + topic lọc log Swap của đúng một pool (V4: PoolManager + PoolId ở topic1)."""
    protocol = protocol_of(pool)
    address = pool["pool_address"].lower()
    if protocol == "v4":
        manager = next(f["address"] for f in chain_config["factories"] if f["name"] == "uniswap_v4")
        return manager.lower(), [V4_SWAP, address]
    return address, [SWAP_TOPICS[protocol]]


def token0_of(token: str, quote: str) -> str:
    """Cặp token được sắp theo giá trị địa chỉ (V2/V3/V4/Aerodrome); ETH gốc (0x0) luôn là currency0."""
    return min(token.lower(), quote.lower(), key=lambda a: int(a, 16))


def merge_ranges(ranges: list[tuple[date, date]]) -> list[tuple[date, date]]:
    """Gộp dải ngày chồng lấn/liền kề (bao gồm hai đầu), sắp theo thời gian."""
    merged: list[tuple[date, date]] = []
    for start, end in sorted(ranges):
        if end < start:
            raise ValueError(f"Dải ngày ngược: {start}..{end}")
        if merged and start <= merged[-1][1] + timedelta(days=1):
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def default_ranges(cutoff: date, days: int = 7) -> list[tuple[date, date]]:
    """`days` ngày UTC kết thúc ở ngày cutoff, gồm cả ngày cutoff (as-of: không lấy gì sau hết ngày cutoff)."""
    return [(cutoff - timedelta(days=days - 1), cutoff)]


def load_pools(chain: str, root: Path = ROOT) -> list[dict[str, Any]]:
    """Ghép `selected.csv` với `pool_candidates.csv` để có quote_token và hooks (selected không lưu)."""
    selected = list(csv.DictReader((root / f"data/interim/task2/screening/{chain}/selected.csv").open(encoding="utf-8")))
    candidates = {r["pool_address"].lower(): r for r in
                  csv.DictReader((root / f"data/interim/task2/candidates/{chain}/pool_candidates.csv").open(encoding="utf-8"))}
    pools = []
    for row in selected:
        cand = candidates.get(row["pool_address"].lower())
        if cand is None:
            raise CollectionError(f"Pool {row['pool_address']} không có trong pool_candidates.csv.")
        pools.append(dict(row, quote_token=cand["quote_token"].lower(), hooks=cand.get("hooks") or ""))
    return pools


def token_decimals(reader: EvmReader, token: str) -> int:
    """Số chữ số thập phân qua Blockscout `token/getToken` (module proxy trả 400 nên không dùng eth_call)."""
    if token.lower() == NATIVE:
        return QUOTE_DECIMALS
    response = reader.client.request("GET", reader.url, params={
        "module": "token", "action": "getToken", "contractaddress": token.lower(), "apikey": reader.key})
    result = response.data.get("result")
    if not isinstance(result, dict) or result.get("decimals") in (None, ""):
        raise CollectionError(f"Blockscout không trả decimals cho {token}; raw={response.raw_ref}")
    return int(result["decimals"])


def fetch_swap_logs(reader: EvmReader, pool: dict[str, Any], chain_config: dict[str, Any],
                    ranges: list[tuple[date, date]], cap: int, *, max_calls: int = 2000,
                    chunk_blocks: int | None = None, newest_first: bool = True
                    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Lấy log Swap theo từng dải; chạm trần dòng của API thì chia đôi dải.

    `newest_first=True` (mặc định từ 2026-11-20): đọc dải muộn nhất trước, trong dải đọc đoạn cuối trước,
    nên khi chạm `cap` thì phần thiếu là đầu cửa sổ, không phải phần sát cutoff.

    Dừng sớm khi đã đủ hơn `cap` log (đánh dấu partial). Chỉ giữ log có timeStamp trong dải ngày.
    `chunk_blocks`: cắt sẵn dải thành các đoạn ngắn. Blockscout Ethereum trả HTTP 524/timeout với dải 7 ngày
    (~50.000 block) của địa chỉ pool V2/V3 (đo 2026-11-19), trong khi đoạn ≤ 3.600 block trả trong ~0,3 giây.
    """
    address, topics = swap_query(pool, chain_config)
    max_rows = int(reader.logs.get("max_rows_per_request", 10 ** 9))
    records: dict[tuple[str, int], dict[str, Any]] = {}
    calls, stop, foreign = 0, "complete", 0
    merged = merge_ranges(ranges)
    for first, last in (reversed(merged) if newest_first else merged):
        lo_ts, hi_ts = midnight(first), midnight(last + timedelta(days=1))
        low, high = reader.block_at(lo_ts), reader.block_at(hi_ts - 1)
        step = chunk_blocks or (high - low + 1)
        pending = [(a, min(a + step - 1, high)) for a in range(low, high + 1, step)]
        # Đọc từ cuối: lấy phần tử cuối của `pending`; khi chia đôi, nửa phải nằm cuối nên được đọc trước.
        pick = -1 if newest_first else 0
        while pending:
            if calls >= max_calls:
                stop = "max_calls"
                break
            left, right = pending[pick]
            logs, response = reader.get_logs(left, right, address, topics)
            calls += 1
            if reader.logs.get("provider") != "drpc" and len(logs) >= max_rows:
                if left == right:
                    stop = "block_hits_row_cap"
                    break
                middle = (left + right) // 2
                halves = [(left, middle), (middle + 1, right)]
                if newest_first:
                    pending[-1:] = halves
                else:
                    pending[:1] = halves
                continue
            for log in logs:
                if log.get("removed") or not log_matches_filter(log, address, topics):
                    foreign += 1  # log của pool/sự kiện khác (vd. PoolId khác ở V4): bỏ, nhưng đếm để báo cáo
                    continue
                if not log.get("timeStamp"):
                    raise CollectionError("Log thiếu timeStamp; không gán được ngày.")
                if not lo_ts <= as_int(log["timeStamp"]) < hi_ts:
                    continue
                records[(log["transactionHash"], as_int(log["logIndex"]))] = dict(
                    log, source=reader.logs["provider"], raw_ref=response.raw_ref, collected_at=response.collected_at)
            pending.pop(pick)
            if len(records) > cap:
                stop = "swap_cap"
                break
        if stop != "complete":
            break
    ordered = sorted(records.values(), key=lambda r: (as_int(r["blockNumber"]), as_int(r["logIndex"])))
    partial = stop != "complete" or len(ordered) > cap
    kept = ordered[-cap:] if newest_first else ordered[:cap]
    return kept, {"swaps_partial": partial, "stop_reason": stop if partial else "complete", "log_calls": calls,
                  "foreign_logs": foreign, "cap_order": "newest_first" if newest_first else "oldest_first"}


def _topic_address(topics: list[Any], index: int) -> str | None:
    if len(topics) > index and topics[index]:
        return "0x" + topics[index][-40:].lower()
    return None


def decode_pool_logs(reader: EvmReader, pool: dict[str, Any], logs: list[dict[str, Any]],
                     *, token_dec: int, partial: bool) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Giải mã log → hàng swaps. Trả (swaps, unresolved, tx_cache) để bộ kiểm tra dùng lại log của giao dịch."""
    protocol = protocol_of(pool)
    token, quote = pool["token_address"].lower(), pool["quote_token"].lower()
    token0 = token0_of(token, quote)
    # Mẫu A/B chỉ có quote WETH/ETH (18 chữ số). Nhóm C có pool ghép USDC (6 chữ số) nên pool có thể mang
    # `quote_decimals` riêng (script đọc qua Blockscout getToken); thiếu thì giữ 18 như cũ.
    quote_dec = int(pool.get("quote_decimals") or QUOTE_DECIMALS)
    swaps, unresolved, txs = [], [], {}
    for log in logs:
        try:
            amounts = decode_amounts(log, token0, token, protocol)
        except CollectionError as exc:  # log hỏng/không phải swap hợp lệ: ghi lại, không đoán
            unresolved.append({"tx_hash": log["transactionHash"], "log_index": log["logIndex"], "error": str(exc)})
            continue
        tx_hash = log["transactionHash"]
        if tx_hash not in txs:
            # Lỗi mạng/hết ngân sách ở đây PHẢI làm dừng pool (chạy lại đọc tiếp từ cache), không được tính là "log hỏng".
            response = reader.call("eth_getTransactionByHash", [tx_hash])
            txs[tx_hash] = dict(response.data["result"], _raw_ref=response.raw_ref)
        tx = txs[tx_hash]
        try:
            if str(tx.get("hash", "")).lower() != tx_hash.lower() or as_int(tx["blockNumber"]) != as_int(log["blockNumber"]):
                raise CollectionError("Giao dịch không khớp log/block.")
            if tx.get("success") is False:
                raise CollectionError("Giao dịch thất bại nhưng có log Swap.")
        except CollectionError as exc:
            unresolved.append({"tx_hash": tx_hash, "log_index": log["logIndex"], "error": str(exc)})
            continue
        stamp = as_int(log["timeStamp"])
        topics = log["topics"]
        # V2/V3/Aerodrome: topics = [sig, sender, recipient]; V4: [sig, poolId, sender] (không có recipient).
        sender = _topic_address(topics, 2 if protocol == "v4" else 1)
        recipient = None if protocol == "v4" else _topic_address(topics, 2)
        swaps.append({
            "chain": reader.chain, "pool_address": pool["pool_address"].lower(), "token_address": token,
            "quote_token": quote, "dex": pool["dex"], "version": pool["version"], "tx_hash": tx_hash,
            "event_index": as_int(log["logIndex"]), "block_number": as_int(log["blockNumber"]),
            "block_time": iso_time(stamp), "trader": tx["from"].lower(), "trader_method": "evm_tx_from",
            "side": amounts["side"],
            "amount_token": str(Decimal(amounts["amount_token_raw"]).scaleb(-token_dec)),
            "amount_quote": str(Decimal(amounts["amount_quote_raw"]).scaleb(-quote_dec)),
            "amount_usd": None, "usd_method": None,
            "amount_token_raw": amounts["amount_token_raw"], "amount_quote_raw": amounts["amount_quote_raw"],
            "swap_sender": sender, "swap_recipient": recipient,
            "tx_to": (tx.get("to") or "").lower() or None, "hooks": pool.get("hooks") or None,
            "swaps_partial": partial, "source": log["source"], "collected_at": log["collected_at"],
            "raw_ref": log["raw_ref"], "tx_raw_ref": tx["_raw_ref"]})
    return swaps, unresolved, txs


def attach_usd(swaps: list[dict[str, Any]], hourly_close: dict[tuple[str, str], Decimal]) -> int:
    """Gán `amount_usd` = lượng meme × giá đóng cửa nến giờ của chính pool (GeckoTerminal) nếu CÓ SẴN.

    `hourly_close[(pool_address, "YYYY-MM-DDTHH")]`. Chỉ là xấp xỉ theo nến giờ (`usd_method` ghi rõ),
    không phải giá khớp lệnh. Trả số hàng đã gán; hàng không có nến giờ giữ trống, không điền 0.
    """
    count = 0
    for row in swaps:
        price = hourly_close.get((row["pool_address"], row["block_time"][:13]))
        if price is not None:
            row["amount_usd"] = str(Decimal(row["amount_token"]) * price)
            row["usd_method"] = "token_amount_x_gecko_hour_close"
            count += 1
    return count


def collect_pool(reader: EvmReader, pool: dict[str, Any], chain_config: dict[str, Any],
                 ranges: list[tuple[date, date]], cap: int, *, chunk_blocks: int | None = None
                 ) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Một pool: log → giải mã → trader. Trả (swaps, báo cáo, cache tx)."""
    logs, info = fetch_swap_logs(reader, pool, chain_config, ranges, cap, chunk_blocks=chunk_blocks)
    dec = token_decimals(reader, pool["token_address"])
    swaps, unresolved, txs = decode_pool_logs(reader, pool, logs, token_dec=dec, partial=info["swaps_partial"])
    report = dict(info, swaps=len(swaps), unresolved=len(unresolved), unresolved_detail=unresolved[:20],
                  complete=not info["swaps_partial"] and not unresolved, token_decimals=dec,
                  ranges=[f"{a}..{b}" for a, b in merge_ranges(ranges)])
    return swaps, report, txs


def dropped_log_share(meta: dict[str, Any]) -> float:
    """Tỷ lệ log Swap bị bỏ vì không giải mã được: unresolved / (swaps + unresolved). Pool không có log thì 0."""
    swaps, dropped = int(meta.get("swaps") or 0), int(meta.get("unresolved") or 0)
    return dropped / (swaps + dropped) if swaps + dropped else 0.0


def usable_for_analysis(meta: dict[str, Any], max_dropped_share: float) -> bool:
    """Pool EVM dùng được cho wash/LPI/feature: đọc đủ cửa sổ (không partial) và bỏ ≤ `max_dropped_share` log.

    `complete=True` của collector nghĩa là không partial VÀ không bỏ log nào; hàm này nới riêng điều kiện thứ hai
    theo `thresholds.yaml` `data_quality.evm_swap_max_dropped_log_share` (chốt 2026-12-06).
    """
    if str(meta.get("swaps_partial")).lower() == "true":
        return False
    return bool(meta.get("complete")) or dropped_log_share(meta) <= max_dropped_share


ERC20_TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _net_into(logs: list[dict[str, Any]], token: str, holder: str) -> int:
    """Tổng token chuyển VÀO holder trừ tổng chuyển RA khỏi holder, theo log Transfer ERC-20 của một token."""
    net = 0
    for log in logs:
        topics = [t for t in (log.get("topics") or []) if t]  # Blockscout đệm topic thiếu bằng null
        if (log.get("address", "").lower() != token or len(topics) != 3
                or topics[0].lower() != ERC20_TRANSFER):
            continue
        amount = int(log["data"], 16) if log.get("data") not in (None, "", "0x") else 0
        if _topic_address(topics, 2) == holder:
            net += amount
        if _topic_address(topics, 1) == holder:
            net -= amount
    return net


def transfer_check(tx_logs: list[dict[str, Any]], swaps_in_tx: list[dict[str, Any]], *, holder: str,
                   token: str, quote: str | None, tx_truncated: bool = False, inbound_fee_max: float = 0.0) -> dict[str, Any]:
    """Đối chiếu swap đã giải mã với log Transfer ERC-20 CÙNG giao dịch (sự kiện khác loại với Swap).

    holder = địa chỉ pool (V2/V3/Aerodrome) hoặc PoolManager (V4). Mong đợi: bán => holder nhận +token_raw
    và trả quote; mua => ngược lại; cộng dồn mọi swap của pool trong tx. `quote=None` (ETH gốc) thì bỏ qua chân quote
    vì ETH gốc không phát log Transfer. Kết quả: match / mismatch / not_comparable kèm lý do.

    `inbound_fee_max` > 0 (Aerodrome, đọc thực tế 2026-11-19: 0,3%): pool chuyển phí ra contract phí NGAY trong giao
    dịch nên lượng chuyển vào pool thấp hơn amountIn của Swap một chút; chân VÀO được chấp nhận trong
    [expected*(1-fee_max), expected]. Chân RA vẫn phải khớp tuyệt đối. Swap giữ amountIn gộp phí (đúng nghĩa volume).
    """
    if tx_truncated:
        return {"auto_result": "not_comparable", "auto_note": "logs của giao dịch bị phân trang, thiếu dữ liệu"}
    expect_token = sum(int(s["amount_token_raw"]) * (1 if s["side"] == "sell" else -1) for s in swaps_in_tx)
    expect_quote = sum(int(s["amount_quote_raw"]) * (-1 if s["side"] == "sell" else 1) for s in swaps_in_tx)
    seen_token = _net_into(tx_logs, token.lower(), holder.lower())
    seen_quote = _net_into(tx_logs, quote.lower(), holder.lower()) if quote else None
    def leg_ok(seen: int, expected: int) -> bool:
        if inbound_fee_max > 0 and expected > 0:  # chân vào pool
            return expected - int(expected * inbound_fee_max) <= seen <= expected
        return seen == expected

    token_ok = leg_ok(seen_token, expect_token)
    quote_ok = None if quote is None else leg_ok(seen_quote, expect_quote)
    ok = token_ok and quote_ok is not False
    note = []
    if not token_ok:
        note.append("lượng meme lệch")
    if quote_ok is False:
        note.append("lượng quote lệch")
    if quote is None:
        note.append("quote là ETH gốc: chỉ đối chiếu chân meme")
    return {"auto_result": "match" if ok else "mismatch", "auto_note": "; ".join(note),
            "token_expected_raw": str(expect_token), "token_observed_raw": str(seen_token),
            "quote_expected_raw": str(expect_quote), "quote_observed_raw": None if seen_quote is None else str(seen_quote)}
