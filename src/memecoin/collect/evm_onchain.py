"""Thu dữ liệu on-chain EVM cho 3 nhóm feature: holder (Transfer), thanh khoản (Mint/Burn/Sync), creator.

Mọi thứ đọc từ lúc token ra đời đến HẾT ngày cutoff (as-of), không bao giờ vượt: log sau cutoff là rò rỉ tương lai.
Đọc từ cutoff lùi về quá khứ (mới nhất trước) như swap; chạm trần thì đánh dấu partial và dừng.
Pool V3/V4 không có reserve kiểu x*y=k: ghi `unsupported`, không giả lập reserve.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
from datetime import date, timedelta
from typing import Any

from .common import iso_time, midnight
from .evm import EvmReader, as_int, event_topic, log_matches_filter
from .evm_swaps import ERC20_TRANSFER, NATIVE, _topic_address, protocol_of  # noqa: F401
from .http import CollectionError

# Sự kiện cặp V2 (Uniswap V2: Sync dùng uint112) và Aerodrome classic (Sync uint256; Burn có `to` indexed
# ở vị trí 2 và đứng trước amounts — đối chiếu IPool.sol của Aerodrome, 2026-11-30).
LIQ_TOPICS = {
    "v2": {"mint": event_topic("Mint(address,uint256,uint256)"),
           "burn": event_topic("Burn(address,uint256,uint256,address)"),
           "sync": event_topic("Sync(uint112,uint112)")},
    "aerodrome": {"mint": event_topic("Mint(address,uint256,uint256)"),
                  "burn": event_topic("Burn(address,address,uint256,uint256)"),
                  "sync": event_topic("Sync(uint256,uint256)")},
}
TRANSFER_FIELDS = ["chain", "token_address", "tx_hash", "event_index", "block_number", "block_time", "block_ts",
                   "from_address", "to_address", "amount_raw", "transfers_partial", "source", "collected_at", "raw_ref"]
LIQ_FIELDS = ["chain", "pool_address", "token_address", "token0_address", "tx_hash", "event_index", "block_number",
              "block_time", "block_ts", "type", "reserve0_raw", "reserve1_raw", "amount0_raw", "amount1_raw", "actor",
              "partial", "source", "collected_at", "raw_ref"]


def cutoff_end_ts(cutoff: str | date) -> int:
    """Giây UNIX đầu tiên SAU ngày cutoff (loại trừ). Cùng quy ước as-of với swap: gồm cả ngày cutoff."""
    day = date.fromisoformat(cutoff) if isinstance(cutoff, str) else cutoff
    return midnight(day + timedelta(days=1))


def liquidity_protocol(pool: dict[str, Any]) -> str | None:
    """'v2' | 'aerodrome' nếu đọc được reserve; None nếu V3/V4 (không hỗ trợ)."""
    if pool.get("dex") == "aerodrome":
        return "aerodrome"
    return "v2" if pool.get("version") == "v2" else None


def pool_holder_address(pool: dict[str, Any], chain_config: dict[str, Any]) -> str:
    """Địa chỉ thực sự giữ token của pool: chính pool (V2/V3) hoặc PoolManager (V4)."""
    if protocol_of(pool) == "v4":
        return next(f["address"] for f in chain_config["factories"] if f["name"] == "uniswap_v4").lower()
    return pool["pool_address"].lower()


@dataclass
class LogRead:
    """Kết quả đọc log một (địa chỉ, topic) theo dải block."""
    logs: list[dict[str, Any]]
    partial: bool
    stop_reason: str
    calls: int
    network_calls: int
    after_cutoff: int
    block_range: tuple[int, int]
    saturated_blocks: tuple[int, ...] = ()       # block có ≥ trần dòng/lần của Blockscout (đã đọc hết hoặc chưa)
    saturated_unresolved: tuple[int, ...] = ()   # block bão hoà mà không đọc hết được (làm partial)


def fetch_logs_newest_first(reader: EvmReader, address: str, topics: list[Any], low: int, high: int,
                            end_ts: int, cap: int, *, chunk_blocks: int | None = None, max_calls: int = 3000,
                            block_reader: Callable[[int], tuple[list[dict[str, Any]], Any]] | None = None) -> LogRead:
    """Đọc log trong [low, high] từ block mới nhất lùi về; chạm 1.000 dòng/lần thì chia đôi.

    Log có timeStamp >= `end_ts` (sau cutoff) bị bỏ và đếm ở `after_cutoff` (chuyện bình thường). Log `removed`,
    sai địa chỉ/topic hoặc nằm ngoài dải block vừa hỏi KHÔNG được bỏ lặng lẽ: ném CollectionError như
    `EvmReader.collect_logs`, vì lịch sử có thể sai. Quá `cap` log thì dừng (partial, giữ `cap` log mới nhất).
    `max_calls` chỉ đếm lần gọi MẠNG (đọc cache không tính) nên chạy lại tiến xa hơn lần trước; hết thì partial.
    """
    if cap < 1 or low > high:
        raise ValueError("cap phải dương và dải block hợp lệ.")
    max_rows = int(reader.logs.get("max_rows_per_request", 10 ** 9))
    step = chunk_blocks or (high - low + 1)
    pending = [(a, min(a + step - 1, high)) for a in range(low, high + 1, step)]
    records: dict[tuple[str, int], dict[str, Any]] = {}
    calls = network = after = 0
    stop = "complete"
    saturated: list[int] = []
    unresolved: list[int] = []
    client = getattr(reader, "client", None)
    while pending:
        if network >= max_calls:
            stop = "max_calls"
            break
        left, right = pending[-1]
        before = getattr(client, "network_requests", None)
        logs, response = reader.get_logs(left, right, address, topics)
        calls += 1
        network += 1 if before is None else getattr(client, "network_requests", before) - before
        if len(logs) >= max_rows:
            if left == right:
                saturated.append(left)
                if block_reader is None:
                    unresolved.append(left)
                    stop = "block_hits_row_cap"
                    break
                # Một block chứa ≥ trần dòng/lần: đọc cả block bằng nguồn khác (vd. dRPC eth_getLogs một block).
                logs, response = block_reader(left)
                calls += 1
                network += 1
                if len(logs) < max_rows:
                    raise CollectionError(f"Block {left} bão hoà ở Blockscout nhưng nguồn khác chỉ trả {len(logs)} log: không khớp.")
            else:
                mid = (left + right) // 2
                pending[-1:] = [(left, mid), (mid + 1, right)]  # nửa phải (mới hơn) nằm cuối nên đọc trước
                continue
        for log in logs:
            if log.get("removed") or not log_matches_filter(log, address, topics):
                raise CollectionError(f"Log removed hoặc sai địa chỉ/topic ở dải {left}-{right}; raw={response.raw_ref}")
            if not log.get("timeStamp"):
                raise CollectionError("Log thiếu timeStamp; không gán được thời điểm.")
            if not left <= as_int(log["blockNumber"]) <= right:
                raise CollectionError(f"Log ngoài dải block {left}-{right} (block {as_int(log['blockNumber'])}); raw={response.raw_ref}")
            if as_int(log["timeStamp"]) >= end_ts:
                after += 1
                continue
            records[(log["transactionHash"], as_int(log["logIndex"]))] = dict(
                log, source=log.get("source") or reader.logs["provider"], raw_ref=response.raw_ref,
                collected_at=response.collected_at)
        pending.pop()
        if len(records) > cap:
            stop = "cap"
            break
    ordered = sorted(records.values(), key=lambda r: (as_int(r["blockNumber"]), as_int(r["logIndex"])))
    partial = stop != "complete"
    return LogRead(ordered[-cap:] if partial else ordered, partial, stop, calls, network, after, (low, high),
                   tuple(saturated), tuple(unresolved))


def decode_transfer(chain: str, token: str, log: dict[str, Any]) -> dict[str, Any] | None:
    """Log Transfer ERC-20 (3 topic, data = amount). ERC-721 (4 topic) hoặc lạ → None, người gọi đếm."""
    topics = [t for t in (log.get("topics") or []) if t]  # Blockscout đệm topic thiếu bằng null
    if len(topics) != 3 or topics[0].lower() != ERC20_TRANSFER or log.get("address", "").lower() != token.lower():
        return None
    data = log.get("data") or "0x"
    if len(data) != 66 or not data.startswith("0x"):  # đúng một word 32 byte; khác thì không phải Transfer chuẩn
        return None
    stamp = as_int(log["timeStamp"])
    return {"chain": chain, "token_address": token.lower(), "tx_hash": log["transactionHash"],
            "event_index": as_int(log["logIndex"]), "block_number": as_int(log["blockNumber"]),
            "block_time": iso_time(stamp), "block_ts": stamp,
            "from_address": _topic_address(topics, 1), "to_address": _topic_address(topics, 2),
            "amount_raw": str(int(data, 16)), "source": log["source"], "collected_at": log["collected_at"],
            "raw_ref": log["raw_ref"]}


def _words(data: str) -> list[int]:
    body = (data or "0x")[2:]
    if len(body) % 64:
        raise CollectionError("Data log không chia hết word 32 byte.")
    return [int(body[i:i + 64], 16) for i in range(0, len(body), 64)]


def decode_liquidity(chain: str, pool: dict[str, Any], protocol: str, kind: str, log: dict[str, Any],
                     token0: str) -> dict[str, Any]:
    """Giải mã Mint/Burn/Sync của cặp V2/Aerodrome. Sync: reserve0/1; Mint/Burn: amount0/1 + actor.

    actor: Mint = `sender` (thường là router); Burn = `to` (người nhận token rút). Đây KHÔNG chắc là người cấp vốn.
    """
    topics = [t for t in (log.get("topics") or []) if t]
    if not topics or topics[0].lower() != LIQ_TOPICS[protocol][kind]:
        raise CollectionError(f"Log không phải {kind} của {protocol}.")
    words = _words(log.get("data"))
    if len(words) != 2:
        raise CollectionError(f"{kind} phải có đúng 2 trường data.")
    row: dict[str, Any] = {"chain": chain, "pool_address": pool["pool_address"].lower(),
                           "token_address": pool["token_address"].lower(), "token0_address": token0,
                           "tx_hash": log["transactionHash"], "event_index": as_int(log["logIndex"]),
                           "block_number": as_int(log["blockNumber"]), "block_time": iso_time(as_int(log["timeStamp"])),
                           "block_ts": as_int(log["timeStamp"]), "type": kind, "reserve0_raw": None, "reserve1_raw": None,
                           "amount0_raw": None, "amount1_raw": None, "actor": None, "source": log["source"],
                           "collected_at": log["collected_at"], "raw_ref": log["raw_ref"]}
    if kind == "sync":
        row.update(reserve0_raw=str(words[0]), reserve1_raw=str(words[1]))
    else:
        row.update(amount0_raw=str(words[0]), amount1_raw=str(words[1]))
        row["actor"] = _topic_address(topics, 2 if kind == "burn" else 1)
        if kind == "burn" and len(topics) < 3:
            raise CollectionError("Burn thiếu topic `to`.")
    return row


def creation_start_block(reader: EvmReader, creation_ts: int) -> int:
    """Block ngay trước thời điểm tạo contract (an toàn: đọc dư vài block, không bỏ sót mint đầu tiên)."""
    return reader.block_at(creation_ts - 1)


def make_block_reader(rpc: EvmReader, address: str, topics: list[Any]) -> Callable[[int], tuple[list[dict[str, Any]], Any]]:
    """Hàm đọc TOÀN BỘ log của một block qua JSON-RPC `eth_getLogs` (dRPC), dùng khi Blockscout bão hoà 1.000 dòng.

    Log RPC không có `timeStamp` nên lấy từ `eth_getBlockByNumber` của đúng block đó rồi gắn vào từng log.
    """
    def read(block: int) -> tuple[list[dict[str, Any]], Any]:
        logs, response = rpc.get_logs(block, block, address, topics)
        header = rpc.call("eth_getBlockByNumber", [hex(block), False]).data.get("result")
        if not header or as_int(header["number"]) != block:
            raise CollectionError(f"RPC không trả header block {block}.")
        stamp = header["timestamp"]
        return [dict(log, timeStamp=stamp, source=rpc.logs["provider"]) for log in logs], response
    return read


def collect_transfers(reader: EvmReader, token: str, creation_ts: int, cutoff: str, cap: int,
                      *, chunk_blocks: int | None = None, max_calls: int = 3000,
                      block_reader_rpc: EvmReader | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Transfer ERC-20 từ lúc tạo đến hết ngày cutoff. `transfers_partial` nếu chạm cap/max_calls.

    `block_reader_rpc`: reader JSON-RPC để đọc nốt block bão hoà (≥1.000 Transfer trong một block, thường là
    airdrop/bundle lúc phát hành); không có thì block đó làm partial (`block_hits_row_cap`).
    """
    end_ts = cutoff_end_ts(cutoff)
    low, high = creation_start_block(reader, creation_ts), reader.block_at(end_ts - 1)
    block_reader = make_block_reader(block_reader_rpc, token.lower(), [ERC20_TRANSFER]) if block_reader_rpc else None
    read = fetch_logs_newest_first(reader, token.lower(), [ERC20_TRANSFER], low, high, end_ts, cap,
                                   chunk_blocks=chunk_blocks, max_calls=max_calls, block_reader=block_reader)
    rows, skipped = [], 0
    for log in read.logs:
        row = decode_transfer(reader.chain, token, log)
        if row is None:
            skipped += 1
        else:
            rows.append(row)
    return rows, {"transfers": len(rows), "transfers_partial": read.partial, "stop_reason": read.stop_reason,
                  "log_calls": read.calls, "network_calls": read.network_calls, "skipped_non_erc20": skipped,
                  "after_cutoff_dropped": read.after_cutoff, "saturated_blocks": list(read.saturated_blocks),
                  "saturated_unresolved": list(read.saturated_unresolved), "transfers_complete": not read.partial and skipped == 0,
                  "block_range": list(read.block_range), "cap": cap,
                  "oldest_block_kept": rows[0]["block_number"] if rows else None}


def collect_liquidity(reader: EvmReader, pool: dict[str, Any], token0: str, creation_ts: int, cutoff: str, cap: int,
                      *, chunk_blocks: int | None = None, max_calls: int = 3000) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Mint/Burn/Sync của pool V2/Aerodrome đến hết ngày cutoff; pool V3/V4 → manifest `unsupported`."""
    protocol = liquidity_protocol(pool)
    if protocol is None:
        return [], {"liquidity_status": "unsupported", "reason": f"pool {pool.get('version')} không có reserve x*y=k",
                    "log_calls": 0}
    end_ts = cutoff_end_ts(cutoff)
    low, high = creation_start_block(reader, creation_ts), reader.block_at(end_ts - 1)
    rows: list[dict[str, Any]] = []
    parts: dict[str, Any] = {}
    calls = 0
    for kind, topic in LIQ_TOPICS[protocol].items():
        read = fetch_logs_newest_first(reader, pool["pool_address"].lower(), [topic], low, high, end_ts, cap,
                                       chunk_blocks=chunk_blocks, max_calls=max_calls)
        decoded = [dict(decode_liquidity(reader.chain, pool, protocol, kind, log, token0), partial=read.partial)
                   for log in read.logs]
        rows += decoded
        calls += read.calls
        parts[kind] = {"rows": len(decoded), "partial": read.partial, "stop_reason": read.stop_reason,
                       "log_calls": read.calls, "network_calls": read.network_calls, "after_cutoff_dropped": read.after_cutoff}
    rows.sort(key=lambda r: (r["block_number"], r["event_index"]))
    return rows, {"liquidity_status": "supported", "protocol": protocol, "events": parts, "log_calls": calls,
                  "block_range": [low, high], "cap": cap}


def fetch_creations(reader: EvmReader, addresses: list[str], batch: int = 10) -> dict[str, dict[str, Any]]:
    """Thời điểm/người tạo contract qua Blockscout `getcontractcreation`, mỗi lần gọi tối đa `batch` (≤10) địa chỉ.

    Giữ cả `creator` (contractCreator) lẫn `factory` (contractFactory, nếu contract do contract khác tạo). Địa chỉ
    không có bản ghi (ví thường, hoặc Blockscout chưa index) có `creation_ts=None`. Cùng tham số với
    `EvmReader.prefetch_contract_creations` nên đọc lại cache của lần chạy trước.
    """
    if not 1 <= batch <= 10:
        raise ValueError("batch phải trong 1..10.")
    wanted = list(dict.fromkeys(a.lower() for a in addresses))
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(wanted), batch):
        chunk = wanted[i:i + batch]
        response = reader.client.request("GET", reader.url, params={
            "module": "contract", "action": "getcontractcreation", "contractaddresses": ",".join(chunk),
            "apikey": reader.key})
        found = {str(r.get("contractAddress", "")).lower(): r for r in response.data.get("result") or []}
        for address in chunk:
            row = found.get(address)
            if not row or not row.get("timestamp"):
                out[address] = {"creation_ts": None, "creator": None, "factory": None, "creation_tx": None,
                                "creation_block": None, "raw_ref": response.raw_ref}
            else:
                out[address] = {"creation_ts": int(row["timestamp"]), "creator": str(row.get("contractCreator", "")).lower() or None,
                                "factory": str(row.get("contractFactory") or "").lower() or None,
                                "creation_tx": row.get("txHash"), "raw_ref": response.raw_ref,
                                "creation_block": int(row["blockNumber"]) if row.get("blockNumber") else None}
    return out


lookup_creators = fetch_creations  # tên cũ


def candidate_holders(candidates: list[dict[str, Any]], chain_config: dict[str, Any]) -> tuple[set[str], set[str]]:
    """(địa chỉ giữ token của MỌI pool ứng viên, địa chỉ hook V4 khác 0) cho một token.

    V2/V3/Aerodrome: chính pool; V4: PoolManager (PoolId không phải địa chỉ). Pool lạ phiên bản: dùng pool_address
    nếu đúng dạng địa chỉ 20 byte, nếu không bỏ qua.
    """
    holders: set[str] = set()
    hooks: set[str] = set()
    for cand in candidates:
        try:
            holders.add(pool_holder_address(cand, chain_config))
        except ValueError:
            if len(cand["pool_address"]) == 42:
                holders.add(cand["pool_address"].lower())
        hook = (cand.get("hooks") or "").lower()
        if hook and int(hook, 16) != 0:
            hooks.add(hook)
    return holders, hooks


def collect_lp_transfers(reader: EvmReader, pool: dict[str, Any], creation_ts: int, cutoff: str, cap: int,
                         *, chunk_blocks: int | None = None, max_calls: int = 3000,
                         block_reader_rpc: EvmReader | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Transfer của LP token. Pair V2/Aerodrome chính là LP token; V3/V4 là NFT/sổ cái chung: `unsupported`."""
    if liquidity_protocol(pool) is None:
        return [], {"lp_status": "unsupported", "reason": f"pool {pool.get('version')}: vị thế là NFT/sổ cái singleton, không có LP ERC-20"}
    rows, info = collect_transfers(reader, pool["pool_address"], creation_ts, cutoff, cap,
                                   chunk_blocks=chunk_blocks, max_calls=max_calls, block_reader_rpc=block_reader_rpc)
    return rows, dict(info, lp_status="collected")


def eth_call_uint(rpc: EvmReader, to: str, data: str, block: int) -> int:
    """`eth_call` chỉ đọc tại block lịch sử, kết quả một word uint256."""
    result = rpc.call("eth_call", [{"to": to, "data": data}, hex(block)]).data.get("result")
    if not isinstance(result, str) or not result.startswith("0x") or len(result) != 66:
        raise CollectionError("eth_call không trả đúng một word uint256.")
    return int(result, 16)


ZERO_ADDRESS = "0x" + "0" * 40


def rel_diff(a: int, b: int) -> float:
    """Sai lệch tương đối đối xứng |a-b| / max(a,b) trong [0,1]; hai số cùng 0 thì 0 (không chia cho 0)."""
    top = max(a, b)
    return 0.0 if top == 0 else abs(a - b) / top


def onchain_check(rpc: EvmReader, token: str, block: int, supply_raw: int,
                  top_holders: list[tuple[str, int]]) -> dict[str, Any]:
    """Kiểm tra ĐỘC LẬP số dư dựng lại: totalSupply() và balanceOf(holder) tại block cutoff (dRPC, chỉ đọc).

    Không có dịch vụ/lỗi RPC → `status: unavailable` kèm lỗi (không giả vờ đã kiểm).
    """
    try:
        supply = eth_call_uint(rpc, token, "0x18160ddd", block)
        balances = [{"address": a, "reconstructed": str(b),
                     "rpc": str(rpc_b := eth_call_uint(rpc, token, "0x70a08231" + "0" * 24 + a[2:], block)),
                     "match": rpc_b == b, "rel_diff": rel_diff(rpc_b, b)} for a, b in top_holders]
    except CollectionError as exc:
        return {"status": "unavailable", "error": str(exc)[:200], "block": block}
    ok = supply == supply_raw and all(b["match"] for b in balances)
    return {"status": "pass" if ok else "fail", "block": block, "total_supply_rpc": str(supply),
            "total_supply_reconstructed": str(supply_raw), "supply_match": supply == supply_raw,
            "supply_rel_diff": rel_diff(supply, supply_raw), "balances": balances,
            "max_balance_rel_diff": max((b["rel_diff"] for b in balances), default=0.0)}


def check_sync_all(transfers: list[dict[str, Any]], sync_rows: list[dict[str, Any]], holder: str, token: str,
                   *, transfers_complete: bool) -> dict[str, Any]:
    """Đối chiếu MỌI Sync: reserve phía meme == số dư meme của pool dựng từ Transfer ngay trước log Sync đó."""
    from ..features.holder_snapshot import balances_before
    if not transfers_complete:
        return {"result": "skipped", "reason": "transfers chưa đủ", "checked": 0}
    if not sync_rows:
        return {"result": "skipped", "reason": "không có Sync", "checked": 0}
    seen = balances_before(transfers, holder, [(r["block_number"], r["event_index"]) for r in sync_rows])
    bad = []
    for row in sync_rows:
        meme_is_0 = row["token0_address"].lower() == token.lower()
        reserve = int(row["reserve0_raw"] if meme_is_0 else row["reserve1_raw"])
        got = seen[(row["block_number"], row["event_index"])]
        if got != reserve:
            bad.append({"block": row["block_number"], "log_index": row["event_index"], "reserve": str(reserve), "from_transfers": str(got)})
    return {"result": "fail" if bad else "pass", "checked": len(sync_rows), "mismatches": len(bad), "first_mismatch": bad[0] if bad else None}


def combine_checks(*checks: dict[str, Any] | None) -> str:
    """fail nếu có kiểm tra nào lệch; pass nếu có ít nhất một kiểm tra độc lập đạt; ngược lại unchecked."""
    verdicts = [(c.get("result") or c.get("status")) for c in checks if c]
    if "fail" in verdicts:
        return "fail"
    return "pass" if "pass" in verdicts else "unchecked"


def zero_holder_check(rpc: EvmReader, token: str, block: int, minted_raw: int, to_zero_raw: int) -> dict[str, Any]:
    """Token phát Transfer về ví zero mà KHÔNG giảm totalSupply? Đúng khi totalSupply == tổng mint và
    balanceOf(ví zero) == tổng Transfer về ví zero (ví zero là holder thường, không phải burn thật)."""
    try:
        supply = eth_call_uint(rpc, token, "0x18160ddd", block)
        zero_balance = eth_call_uint(rpc, token, "0x70a08231" + "0" * 64, block)
    except CollectionError as exc:
        return {"applies": False, "status": "unavailable", "error": str(exc)[:200]}
    return {"applies": supply == minted_raw and zero_balance == to_zero_raw, "status": "checked",
            "total_supply_rpc": str(supply), "minted_raw": str(minted_raw),
            "zero_balance_rpc": str(zero_balance), "transfers_to_zero_raw": str(to_zero_raw)}


def balance_diagnosis(rpc: EvmReader, token: str, block: int, rows: list[dict[str, Any]], supply_raw: int,
                      limit: int) -> dict[str, Any]:
    """balanceOf cho tối đa `limit` holder lớn nhất: bao nhiêu holder lệch, lệch bao nhiêu (chỉ dùng khi đã có lỗi).

    `mismatch_share_of_supply` = Σ|rpc − dựng lại| / tổng cung dựng lại; `max_balance_rel_diff` = lệch tương đối
    lớn nhất của một holder (đối xứng, trong [0,1]) — để giai đoạn feature áp dung sai lấy từ config.
    """
    checked, bad, total_abs, max_rel = 0, [], 0, 0.0
    try:
        for row in rows[:limit]:
            got = eth_call_uint(rpc, token, "0x70a08231" + "0" * 24 + row["address"][2:], block)
            want = int(row["balance_raw"])
            checked += 1
            if got != want:
                total_abs += abs(got - want)
                max_rel = max(max_rel, rel_diff(got, want))
                bad.append({"address": row["address"], "reconstructed": str(want), "rpc": str(got), "rel_diff": rel_diff(got, want)})
    except CollectionError as exc:
        return {"status": "unavailable", "error": str(exc)[:200], "checked": checked}
    bad.sort(key=lambda b: -abs(int(b["rpc"]) - int(b["reconstructed"])))
    return {"status": "done", "checked": checked, "limit": limit, "n_mismatch": len(bad),
            "mismatch_abs_raw": str(total_abs), "mismatch_share_of_supply": total_abs / supply_raw if supply_raw else None,
            "max_balance_rel_diff": max_rel, "worst": bad[:10]}


def fail_codes(*, tinfo: dict[str, Any], snapshot_code: str | None, sanity_parts: dict[str, Any],
               diagnosis: dict[str, Any] | None = None, negative_clamped: bool = False) -> list[str]:
    """Mã lỗi máy đọc được, theo thứ tự ưu tiên; rỗng nghĩa là không lỗi.

    saturated_block | transfers_partial | skipped_logs | negative_balance | negative_balance_clamped |
    supply_mismatch | holder_balance_mismatch | sync_mismatch | eth_call_unavailable.
    `negative_balance_clamped`: có số dư âm trong dung sai của config, đã đưa về 0 (bảng chỉ gần đúng).
    """
    codes: list[str] = []
    if tinfo.get("saturated_unresolved"):
        codes.append("saturated_block")
    elif tinfo.get("transfers_partial"):
        codes.append("transfers_partial")
    if tinfo.get("skipped_non_erc20"):
        codes.append("skipped_logs")
    if snapshot_code == "negative_balance":
        codes.append("negative_balance")
    if negative_clamped:
        codes.append("negative_balance_clamped")
    call = sanity_parts.get("eth_call") or {}
    if call.get("status") == "fail":
        if call.get("supply_match") is False:
            codes.append("supply_mismatch")
        if any(not b["match"] for b in call.get("balances", [])) or (diagnosis and diagnosis.get("n_mismatch")):
            codes.append("holder_balance_mismatch")
    elif diagnosis and diagnosis.get("n_mismatch"):  # eth_call top-3 đạt nhưng đối chiếu rộng hơn thấy lệch
        codes.append("holder_balance_mismatch")
    elif call.get("status") == "unavailable" and not codes:
        codes.append("eth_call_unavailable")
    if (sanity_parts.get("sync_all") or {}).get("result") == "fail":
        codes.append("sync_mismatch")
    return codes
