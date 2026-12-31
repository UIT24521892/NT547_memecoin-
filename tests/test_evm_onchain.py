"""Kiểm tra thu Transfer/Mint/Burn/Sync: giải mã, cutoff, cap/partial, creator (log giả lập)."""
from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from typing import Any

import pytest

from memecoin.collect.common import midnight
from memecoin.collect.evm import event_topic
from memecoin.collect.evm_onchain import (LIQ_TOPICS, candidate_holders, check_sync_all, collect_liquidity,
                                          collect_lp_transfers, collect_transfers, combine_checks, cutoff_end_ts,
                                          decode_liquidity, decode_transfer, eth_call_uint, fail_codes, fetch_creations,
                                          fetch_logs_newest_first, liquidity_protocol, make_block_reader, onchain_check,
                                          pool_holder_address, rel_diff, zero_holder_check, balance_diagnosis)
from memecoin.collect.evm_swaps import ERC20_TRANSFER
from memecoin.collect.http import CollectionError
from memecoin.features.holder_snapshot import SnapshotNotReconstructable, build_holder_snapshot

TOKEN = "0x" + "aa" * 20
POOL = "0x" + "bb" * 20
ALICE, BOB = "0x" + "11" * 20, "0x" + "22" * 20
ZERO = "0x" + "0" * 40
CUTOFF = "2026-06-15"
END = cutoff_end_ts(CUTOFF)


def pad(addr: str) -> str:
    return "0x" + "0" * 24 + addr[2:]


def word(n: int) -> str:
    return f"{n:064x}"


def log(address: str, topics: list[str], data: str, block: int, idx: int = 0, ts: int | None = None) -> dict[str, Any]:
    ts = END - 100 if ts is None else ts
    return {"address": address, "topics": topics + [None] * (4 - len(topics)), "data": data, "blockNumber": hex(block),
            "timeStamp": hex(ts), "logIndex": hex(idx), "transactionHash": f"0x{block:064x}"}


def transfer_log(src: str, dst: str, amount: int, block: int, idx: int = 0, ts: int | None = None) -> dict[str, Any]:
    return log(TOKEN, [ERC20_TRANSFER, pad(src), pad(dst)], "0x" + word(amount), block, idx, ts)


class FakeReader:
    """Reader giả: lọc log theo dải block + địa chỉ + topic0 và áp trần dòng như Blockscout."""
    chain = "ethereum"

    def __init__(self, logs: list[dict[str, Any]], max_rows: int = 1000) -> None:
        self.all, self.calls = logs, []
        self.logs = {"provider": "blockscout", "max_rows_per_request": max_rows}

    def block_at(self, ts: int) -> int:
        return 1000 if ts < END - 1000 else 2000

    def get_logs(self, start: int, end: int, address: str, topics: list[Any]):
        self.calls.append((start, end))
        hit = [dict(entry) for entry in self.all if start <= int(entry["blockNumber"], 16) <= end
               and entry["address"].lower() == address.lower() and entry["topics"][0] == topics[0]]
        return hit[: self.logs["max_rows_per_request"]], SimpleNamespace(raw_ref="raw/x", collected_at="t")


def test_decode_transfer_erc20_and_rejects_erc721() -> None:
    row = decode_transfer("ethereum", TOKEN, dict(transfer_log(ZERO, ALICE, 500, 5), source="s", raw_ref="r", collected_at="c"))
    assert row["from_address"] == ZERO and row["to_address"] == ALICE and row["amount_raw"] == "500"
    nft = log(TOKEN, [ERC20_TRANSFER, pad(ALICE), pad(BOB), word(1)], "0x", 5)
    assert decode_transfer("ethereum", TOKEN, dict(nft, source="s", raw_ref="r", collected_at="c")) is None


def test_event_topics_match_known_uniswap_v2_hashes_and_aerodrome_differs() -> None:
    assert LIQ_TOPICS["v2"]["sync"] == "0x1c411e9a96e071241c2f21f7726b17ae89e3cab4c78be50e062b03a9fffbbad1"
    assert LIQ_TOPICS["v2"]["mint"] == "0x4c209b5fc8ad50758f13e2e1088ba56a560dff690a1c6fef26394f4c03821c4f"
    assert LIQ_TOPICS["v2"]["burn"] == "0xdccd412f0b1252819cb1fd330b93224ca42612892bb3f4f789976e6d81936496"
    assert LIQ_TOPICS["aerodrome"]["sync"] != LIQ_TOPICS["v2"]["sync"]
    assert LIQ_TOPICS["aerodrome"]["burn"] == event_topic("Burn(address,address,uint256,uint256)")


def test_decode_liquidity_each_type() -> None:
    pool = {"pool_address": POOL, "token_address": TOKEN}
    base = {"source": "s", "raw_ref": "r", "collected_at": "c"}
    sync = decode_liquidity("ethereum", pool, "v2", "sync", dict(log(POOL, [LIQ_TOPICS["v2"]["sync"]], "0x" + word(7) + word(9), 5), **base), TOKEN)
    assert (sync["reserve0_raw"], sync["reserve1_raw"], sync["actor"]) == ("7", "9", None)
    mint = decode_liquidity("ethereum", pool, "v2", "mint", dict(log(POOL, [LIQ_TOPICS["v2"]["mint"], pad(ALICE)], "0x" + word(3) + word(4), 5), **base), TOKEN)
    assert (mint["amount0_raw"], mint["amount1_raw"], mint["actor"]) == ("3", "4", ALICE)
    burn = decode_liquidity("ethereum", pool, "v2", "burn", dict(log(POOL, [LIQ_TOPICS["v2"]["burn"], pad(ALICE), pad(BOB)], "0x" + word(1) + word(2), 5), **base), TOKEN)
    assert burn["actor"] == BOB and burn["type"] == "burn"
    aero = decode_liquidity("base", pool, "aerodrome", "burn", dict(log(POOL, [LIQ_TOPICS["aerodrome"]["burn"], pad(ALICE), pad(BOB)], "0x" + word(1) + word(2), 5), **base), TOKEN)
    assert aero["actor"] == BOB


def test_decode_liquidity_rejects_wrong_topic_and_bad_data() -> None:
    pool = {"pool_address": POOL, "token_address": TOKEN}
    base = {"source": "s", "raw_ref": "r", "collected_at": "c"}
    with pytest.raises(CollectionError):  # topic Sync của V2 dùng cho Aerodrome
        decode_liquidity("base", pool, "aerodrome", "sync", dict(log(POOL, [LIQ_TOPICS["v2"]["sync"]], "0x" + word(1) + word(2), 5), **base), TOKEN)
    with pytest.raises(CollectionError):
        decode_liquidity("ethereum", pool, "v2", "sync", dict(log(POOL, [LIQ_TOPICS["v2"]["sync"]], "0x" + word(1), 5), **base), TOKEN)


def test_cutoff_enforced_logs_after_cutoff_dropped() -> None:
    logs = [transfer_log(ZERO, ALICE, 100, 1500), transfer_log(ALICE, BOB, 10, 1600, ts=END)]  # log 2 đúng giây đầu sau cutoff
    reader = FakeReader(logs)
    rows, info = collect_transfers(reader, TOKEN, END - 5000, CUTOFF, cap=100)
    assert [r["amount_raw"] for r in rows] == ["100"] and not info["transfers_partial"]
    assert all(r["block_ts"] < END for r in rows) and info["after_cutoff_dropped"] == 1
    assert max(b for _, b in reader.calls) == 2000  # không hỏi block sau cutoff


def test_cap_marks_partial_and_keeps_newest() -> None:
    logs = [transfer_log(ZERO, ALICE, i + 1, 1100 + i) for i in range(10)]
    rows, info = collect_transfers(FakeReader(logs), TOKEN, END - 5000, CUTOFF, cap=4)
    assert info["transfers_partial"] and info["stop_reason"] == "cap"
    assert [r["amount_raw"] for r in rows] == ["7", "8", "9", "10"]  # giữ phần mới nhất, sát cutoff
    rows2, info2 = collect_transfers(FakeReader(logs), TOKEN, END - 5000, CUTOFF, cap=10)
    assert not info2["transfers_partial"] and len(rows2) == 10


def test_row_cap_bisects_and_reads_newest_first() -> None:
    logs = [transfer_log(ZERO, ALICE, 1, 1000 + i) for i in range(9)]
    reader = FakeReader(logs, max_rows=4)
    read = fetch_logs_newest_first(reader, TOKEN, [ERC20_TRANSFER], 1000, 1008, END, cap=100)
    assert len(read.logs) == 9 and not read.partial
    assert reader.calls[1] == (1005, 1008) and (1000, 1004) in reader.calls[2:]  # nửa mới hơn đọc trước nửa cũ


def test_max_calls_is_partial() -> None:
    logs = [transfer_log(ZERO, ALICE, 1, 1000 + i) for i in range(9)]
    read = fetch_logs_newest_first(FakeReader(logs), TOKEN, [ERC20_TRANSFER], 1000, 1008, END, cap=100, chunk_blocks=3, max_calls=1)
    assert read.partial and read.stop_reason == "max_calls" and len(read.logs) == 3


def test_liquidity_v2_supported_and_v3_v4_unsupported() -> None:
    sync = log(POOL, [LIQ_TOPICS["v2"]["sync"]], "0x" + word(7) + word(9), 1500)
    pool = {"pool_address": POOL, "token_address": TOKEN, "dex": "uniswap_v2", "version": "v2"}
    reader = FakeReader([sync])
    reader.chain = "ethereum"
    rows, info = collect_liquidity(reader, pool, TOKEN, END - 5000, CUTOFF, cap=10)
    assert info["liquidity_status"] == "supported" and [r["type"] for r in rows] == ["sync"]
    for version, dex in (("v3", "uniswap_v3"), ("v4", "uniswap_v4")):
        rows, info = collect_liquidity(FakeReader([]), dict(pool, version=version, dex=dex), TOKEN, 0, CUTOFF, cap=10)
        assert rows == [] and info["liquidity_status"] == "unsupported" and info["log_calls"] == 0
    assert liquidity_protocol({"dex": "aerodrome", "version": "stable"}) == "aerodrome"


def test_pool_holder_address_v4_uses_pool_manager() -> None:
    cfg = {"factories": [{"name": "uniswap_v4", "address": "0xABCDEF"}]}
    assert pool_holder_address({"pool_address": "0x" + "cc" * 32, "version": "v4", "dex": "uniswap_v4"}, cfg) == "0xabcdef"
    assert pool_holder_address({"pool_address": POOL.upper().replace("X", "x"), "version": "v2", "dex": "uniswap_v2"}, cfg) == POOL


class CreationClient:
    """Client giả cho getcontractcreation: ghi lại các lô địa chỉ đã hỏi."""
    def __init__(self, known: dict[str, dict[str, Any]]) -> None:
        self.known, self.batches = known, []

    def request(self, method: str, url: str, params: dict[str, Any]):
        wanted = params["contractaddresses"].split(",")
        self.batches.append(wanted)
        rows = [dict(self.known[a], contractAddress=a) for a in wanted if a in self.known]
        return SimpleNamespace(data={"result": rows}, raw_ref="raw/c", collected_at="t")


def _creation_reader(known: dict[str, dict[str, Any]]) -> SimpleNamespace:
    return SimpleNamespace(client=CreationClient(known), url="u", key="k")


def test_fetch_creations_batches_by_ten_keeps_factory_and_missing() -> None:
    addrs = ["0x" + f"{i:040x}" for i in range(1, 26)]
    known = {a: {"timestamp": "5", "contractCreator": "0xC", "contractFactory": "0xF", "txHash": "0xt", "blockNumber": "9"}
             for a in addrs if a != addrs[4]}
    reader = _creation_reader(known)
    out = fetch_creations(reader, addrs + [addrs[0]])  # trùng bị bỏ
    assert [len(b) for b in reader.client.batches] == [10, 10, 5] and len(out) == 25
    assert out[addrs[0]]["creator"] == "0xc" and out[addrs[0]]["factory"] == "0xf" and out[addrs[0]]["creation_block"] == 9
    assert out[addrs[4]]["creation_ts"] is None and out[addrs[4]]["creator"] is None
    no_factory = _creation_reader({addrs[0]: {"timestamp": "5", "contractCreator": "0xC", "txHash": "0xt"}})
    assert fetch_creations(no_factory, [addrs[0]])[addrs[0]]["factory"] is None
    with pytest.raises(ValueError):
        fetch_creations(reader, addrs, batch=11)


# ---------- các ca biên bổ sung ----------
def test_s1_non_indexed_transfer_is_skipped_and_snapshot_refuses() -> None:
    weird = log(TOKEN, [ERC20_TRANSFER], "0x" + word(1) + word(2) + word(3), 1500)  # from/to không indexed
    rows, info = collect_transfers(FakeReader([weird]), TOKEN, END - 5000, CUTOFF, cap=10)
    assert rows == [] and info["skipped_non_erc20"] == 1 and not info["transfers_complete"]
    with pytest.raises(SnapshotNotReconstructable):
        build_holder_snapshot(rows, cutoff_ts=END, transfers_partial=info["transfers_partial"], pool_addresses=set(),
                              skipped_logs=info["skipped_non_erc20"])


def test_s2_out_of_range_log_raises() -> None:
    class Leaky(FakeReader):
        def get_logs(self, start, end, address, topics):
            return [transfer_log(ALICE, BOB, 5, end + 50)], SimpleNamespace(raw_ref="raw/x", collected_at="t")
    with pytest.raises(CollectionError):
        collect_transfers(Leaky([]), TOKEN, END - 5000, CUTOFF, cap=10)


def test_removed_or_wrong_address_log_raises() -> None:
    class Bad(FakeReader):
        def __init__(self, kind):
            super().__init__([])
            self.kind = kind

        def get_logs(self, start, end, address, topics):
            entry = transfer_log(ALICE, BOB, 5, start)
            entry = dict(entry, removed=True) if self.kind == "removed" else dict(entry, address="0x" + "99" * 20)
            return [entry], SimpleNamespace(raw_ref="raw/x", collected_at="t")
    for kind in ("removed", "address"):
        with pytest.raises(CollectionError):
            collect_transfers(Bad(kind), TOKEN, END - 5000, CUTOFF, cap=10)


def test_transfer_data_must_be_exactly_one_word() -> None:
    base = {"source": "s", "raw_ref": "r", "collected_at": "c"}
    two_words = dict(transfer_log(ALICE, BOB, 1, 5), data="0x" + word(1) + word(1), **base)
    short = dict(transfer_log(ALICE, BOB, 1, 5), data="0x01", **base)
    ok = dict(transfer_log(ALICE, BOB, 1, 5), **base)
    assert decode_transfer("ethereum", TOKEN, two_words) is None and decode_transfer("ethereum", TOKEN, short) is None
    assert decode_transfer("ethereum", TOKEN, ok)["amount_raw"] == "1"


def test_log_index_zero_and_block_zero_hex() -> None:
    row = decode_transfer("ethereum", TOKEN, dict(transfer_log(ZERO, ALICE, 7, 1500, idx=0), source="s", raw_ref="r", collected_at="c"))
    assert row["event_index"] == 0 and row["amount_raw"] == "7"
    rows, info = collect_transfers(FakeReader([transfer_log(ZERO, ALICE, 7, 1500, idx=0)]), TOKEN, END - 5000, CUTOFF, cap=5)
    assert len(rows) == 1 and info["transfers_complete"]


def test_more_logs_in_one_block_than_row_limit_is_partial() -> None:
    logs = [transfer_log(ZERO, ALICE, 1, 1500, idx=i) for i in range(6)]
    rows, info = collect_transfers(FakeReader(logs, max_rows=4), TOKEN, END - 5000, CUTOFF, cap=100)
    assert info["transfers_partial"] and info["stop_reason"] == "block_hits_row_cap" and not info["transfers_complete"]


def test_duplicate_logs_deduplicated_with_cap_and_bisection() -> None:
    class Dup(FakeReader):
        def get_logs(self, start, end, address, topics):
            logs, response = super().get_logs(start, end, address, topics)
            return logs + logs[:1], response  # mỗi phản hồi lặp lại log đầu

    logs = [transfer_log(ZERO, ALICE, i + 1, 1100 + i) for i in range(3)]
    rows, info = collect_transfers(Dup(logs), TOKEN, END - 5000, CUTOFF, cap=3)
    assert len(rows) == 3 and not info["transfers_partial"]
    rows, info = collect_transfers(Dup(logs), TOKEN, END - 5000, CUTOFF, cap=2)
    assert info["transfers_partial"] and len(rows) == 2


def test_max_calls_counts_network_requests_only() -> None:
    logs = [transfer_log(ZERO, ALICE, 1, 1000 + i) for i in range(9)]

    class Cached(FakeReader):
        def __init__(self, logs):
            super().__init__(logs)
            self.client = SimpleNamespace(network_requests=0)

        def get_logs(self, start, end, address, topics):
            return super().get_logs(start, end, address, topics)  # không tăng network_requests: như đọc cache

    read = fetch_logs_newest_first(Cached(logs), TOKEN, [ERC20_TRANSFER], 1000, 1008, END, cap=100, chunk_blocks=3, max_calls=1)
    assert not read.partial and len(read.logs) == 9 and read.network_calls == 0 and read.calls == 3


def test_aerodrome_mint_sync_against_real_topic_constants() -> None:
    # Hằng số topic0 lấy từ chữ ký trong IPool.sol của Aerodrome (kiểm 2026-11-30), tính độc lập bằng keccak.
    assert LIQ_TOPICS["aerodrome"]["mint"] == event_topic("Mint(address,uint256,uint256)")
    assert LIQ_TOPICS["aerodrome"]["sync"] == event_topic("Sync(uint256,uint256)")
    pool = {"pool_address": POOL, "token_address": TOKEN}
    base = {"source": "s", "raw_ref": "r", "collected_at": "c"}
    mint = decode_liquidity("base", pool, "aerodrome", "mint", dict(log(POOL, [LIQ_TOPICS["aerodrome"]["mint"], pad(ALICE)], "0x" + word(3) + word(4), 5, idx=0), **base), TOKEN)
    sync = decode_liquidity("base", pool, "aerodrome", "sync", dict(log(POOL, [LIQ_TOPICS["aerodrome"]["sync"]], "0x" + word(10) + word(20), 5, idx=1), **base), TOKEN)
    assert mint["actor"] == ALICE and mint["event_index"] == 0 and (sync["reserve0_raw"], sync["reserve1_raw"]) == ("10", "20")
    with pytest.raises(CollectionError):  # topic Sync của Uniswap V2 (uint112) không hợp lệ cho Aerodrome
        decode_liquidity("base", pool, "aerodrome", "sync", dict(log(POOL, [LIQ_TOPICS["v2"]["sync"]], "0x" + word(1) + word(2), 5), **base), TOKEN)


def _sync(block: int, idx: int, r0: int, r1: int) -> dict[str, Any]:
    return {"block_number": block, "event_index": idx, "reserve0_raw": str(r0), "reserve1_raw": str(r1), "token0_address": TOKEN}


def _tr(src: str, dst: str, amount: int, block: int, idx: int) -> dict[str, Any]:
    return {"from_address": src, "to_address": dst, "amount_raw": str(amount), "block_number": block, "event_index": idx, "block_ts": 1}


def test_check_sync_all_checks_every_sync_and_catches_a_middle_failure() -> None:
    transfers = [_tr(ZERO, POOL, 100, 1, 0), _tr(POOL, ALICE, 30, 2, 0), _tr(ALICE, POOL, 10, 3, 0)]
    good = [_sync(1, 1, 100, 5), _sync(2, 1, 70, 5), _sync(3, 1, 80, 5)]
    assert check_sync_all(transfers, good, POOL, TOKEN, transfers_complete=True) == {
        "result": "pass", "checked": 3, "mismatches": 0, "first_mismatch": None}
    bad = [_sync(1, 1, 100, 5), _sync(2, 1, 71, 5), _sync(3, 1, 80, 5)]  # chỉ Sync giữa sai, Sync cuối vẫn đúng
    result = check_sync_all(transfers, bad, POOL, TOKEN, transfers_complete=True)
    assert result["result"] == "fail" and result["mismatches"] == 1 and result["first_mismatch"]["block"] == 2
    assert check_sync_all(transfers, good, POOL, TOKEN, transfers_complete=False)["result"] == "skipped"
    assert check_sync_all(transfers, [], POOL, TOKEN, transfers_complete=True)["result"] == "skipped"
    token1 = [dict(_sync(2, 1, 5, 70), token0_address="0x" + "dd" * 20)]  # meme là token1
    assert check_sync_all(transfers, token1, POOL, TOKEN, transfers_complete=True)["result"] == "pass"


def test_combine_checks_fail_dominates_and_unchecked_is_not_pass() -> None:
    assert combine_checks({"result": "pass"}, {"status": "fail"}) == "fail"
    assert combine_checks({"result": "skipped"}, {"status": "pass"}) == "pass"
    assert combine_checks({"result": "not_applicable"}, {"status": "unavailable"}) == "unchecked"
    assert combine_checks(None) == "unchecked"


class FakeRpc:
    def __init__(self, supply: int, balances: dict[str, int]) -> None:
        self.supply, self.balances = supply, balances

    def call(self, method: str, params: list[Any]):
        data = params[0]["data"]
        value = self.supply if data == "0x18160ddd" else self.balances["0x" + data[-40:]]
        return SimpleNamespace(data={"result": "0x" + word(value)})


def test_onchain_check_pass_fail_and_unavailable() -> None:
    rpc = FakeRpc(1000, {ALICE: 600})
    assert onchain_check(rpc, TOKEN, 5, 1000, [(ALICE, 600)])["status"] == "pass"
    assert onchain_check(rpc, TOKEN, 5, 999, [(ALICE, 600)])["status"] == "fail"
    assert onchain_check(rpc, TOKEN, 5, 1000, [(ALICE, 599)])["balances"][0]["match"] is False

    class Down:
        def call(self, *a):
            raise CollectionError("RPC error -32000")
    assert onchain_check(Down(), TOKEN, 5, 1, [])["status"] == "unavailable"
    with pytest.raises(CollectionError):
        eth_call_uint(SimpleNamespace(call=lambda *a: SimpleNamespace(data={"result": "0x"})), TOKEN, "0x18160ddd", 1)


def test_candidate_holders_all_pools_and_hooks() -> None:
    cfg = {"factories": [{"name": "uniswap_v4", "address": "0xPM"}]}
    cands = [{"pool_address": POOL, "version": "v2", "dex": "uniswap_v2", "hooks": ""},
             {"pool_address": "0x" + "cc" * 32, "version": "v4", "dex": "uniswap_v4", "hooks": "0x" + "ab" * 20},
             {"pool_address": "0x" + "dd" * 32, "version": "v4", "dex": "uniswap_v4", "hooks": "0x" + "0" * 40}]
    holders, hooks = candidate_holders(cands, cfg)
    assert holders == {POOL, "0xpm"} and hooks == {"0x" + "ab" * 20}


def test_lp_transfers_v2_collected_and_v3_v4_unsupported() -> None:
    lp = log(POOL, [ERC20_TRANSFER, pad(ZERO), pad(ALICE)], "0x" + word(55), 1500)
    pool = {"pool_address": POOL, "token_address": TOKEN, "dex": "uniswap_v2", "version": "v2"}
    rows, info = collect_lp_transfers(FakeReader([lp]), pool, END - 5000, CUTOFF, cap=10)
    assert info["lp_status"] == "collected" and rows[0]["token_address"] == POOL and rows[0]["amount_raw"] == "55"
    rows, info = collect_lp_transfers(FakeReader([]), dict(pool, version="v3", dex="uniswap_v3"), 0, CUTOFF, cap=10)
    assert rows == [] and info["lp_status"] == "unsupported"


# ---------- block bão hoà (≥ trần dòng/lần trong MỘT block) ----------
def _saturated_logs() -> list[dict[str, Any]]:
    return [transfer_log(ZERO, ALICE, 1, 1500, idx=i) for i in range(6)] + [transfer_log(ALICE, BOB, 1, 1400, idx=0)]


def test_saturated_block_unresolved_without_block_reader() -> None:
    read = fetch_logs_newest_first(FakeReader(_saturated_logs(), max_rows=4), TOKEN, [ERC20_TRANSFER], 1000, 2000, END, cap=100)
    assert read.partial and read.stop_reason == "block_hits_row_cap"
    assert read.saturated_blocks == (1500,) and read.saturated_unresolved == (1500,)


def test_saturated_block_read_fully_through_block_reader() -> None:
    logs = _saturated_logs()
    reader = FakeReader(logs, max_rows=4)
    seen: list[int] = []

    def block_reader(block: int):
        seen.append(block)
        full = [dict(e, source="drpc") for e in logs if int(e["blockNumber"], 16) == block]
        return full, SimpleNamespace(raw_ref="raw/rpc", collected_at="t")

    read = fetch_logs_newest_first(reader, TOKEN, [ERC20_TRANSFER], 1000, 2000, END, cap=100, block_reader=block_reader)
    assert not read.partial and len(read.logs) == 7 and seen == [1500]
    assert read.saturated_blocks == (1500,) and read.saturated_unresolved == ()
    assert {r["source"] for r in read.logs if int(r["blockNumber"], 16) == 1500} == {"drpc"}


def test_block_reader_with_fewer_rows_than_cap_is_inconsistent() -> None:
    with pytest.raises(CollectionError):
        fetch_logs_newest_first(FakeReader(_saturated_logs(), max_rows=4), TOKEN, [ERC20_TRANSFER], 1000, 2000, END, cap=100,
                                block_reader=lambda b: ([transfer_log(ZERO, ALICE, 1, b)], SimpleNamespace(raw_ref="r", collected_at="t")))


def test_make_block_reader_injects_block_timestamp_and_checks_header() -> None:
    class Rpc:
        logs = {"provider": "drpc"}

        def get_logs(self, start, end, address, topics):
            assert start == end == 77
            return [{"blockNumber": "0x4d", "logIndex": "0x0", "transactionHash": "0xaa", "address": TOKEN,
                     "topics": [ERC20_TRANSFER, pad(ALICE), pad(BOB)], "data": "0x" + word(3)}], SimpleNamespace(raw_ref="raw/rpc", collected_at="t")

        def call(self, method, params):
            return SimpleNamespace(data={"result": {"number": hex(params and 77), "timestamp": "0x64"}})

    logs, response = make_block_reader(Rpc(), TOKEN, [ERC20_TRANSFER])(77)
    assert logs[0]["timeStamp"] == "0x64" and logs[0]["source"] == "drpc" and response.raw_ref == "raw/rpc"

    class BadHeader(Rpc):
        def call(self, method, params):
            return SimpleNamespace(data={"result": None})
    with pytest.raises(CollectionError):
        make_block_reader(BadHeader(), TOKEN, [ERC20_TRANSFER])(77)


def test_collect_transfers_uses_rpc_for_saturated_block_and_stays_complete() -> None:
    logs = [transfer_log(ZERO, ALICE, 1, 1500, idx=i) for i in range(6)]

    class Rpc:
        logs = {"provider": "drpc"}

        def get_logs(self, start, end, address, topics):
            return [dict(e) for e in logs], SimpleNamespace(raw_ref="raw/rpc", collected_at="t")

        def call(self, method, params):
            return SimpleNamespace(data={"result": {"number": hex(1500), "timestamp": hex(END - 100)}})

    rows, info = collect_transfers(FakeReader(logs, max_rows=4), TOKEN, END - 5000, CUTOFF, cap=100, block_reader_rpc=Rpc())
    assert len(rows) == 6 and info["transfers_complete"] and info["saturated_blocks"] == [1500] and info["saturated_unresolved"] == []


# ---------- kiểm tra độc lập và mã lỗi ----------
def test_rel_diff_is_symmetric_bounded_and_safe_at_zero() -> None:
    assert rel_diff(0, 0) == 0.0 and rel_diff(100, 0) == 1.0 and rel_diff(0, 100) == 1.0 and rel_diff(90, 100) == 0.1


def test_onchain_check_reports_max_balance_rel_diff_even_when_rpc_balance_is_zero() -> None:
    rpc = FakeRpc(1000, {ALICE: 0, BOB: 400})
    out = onchain_check(rpc, TOKEN, 5, 1000, [(ALICE, 50), (BOB, 400)])
    assert out["status"] == "fail" and out["max_balance_rel_diff"] == 1.0 and out["balances"][0]["rel_diff"] == 1.0


def test_zero_holder_check_positive_and_negative() -> None:
    class R:
        def __init__(self, supply, zero_balance):
            self.s, self.z = supply, zero_balance

        def call(self, method, params):
            data = params[0]["data"]
            return SimpleNamespace(data={"result": "0x" + word(self.s if data == "0x18160ddd" else self.z)})
    assert zero_holder_check(R(1000, 7), TOKEN, 5, 1000, 7)["applies"] is True      # supply không giảm, ví zero giữ 7
    assert zero_holder_check(R(993, 0), TOKEN, 5, 1000, 7)["applies"] is False      # burn thật: supply giảm 7
    assert zero_holder_check(R(1000, 0), TOKEN, 5, 1000, 7)["applies"] is False     # supply không giảm nhưng ví zero rỗng

    class Down:
        def call(self, *a):
            raise CollectionError("x")
    assert zero_holder_check(Down(), TOKEN, 5, 1000, 7)["status"] == "unavailable"


def test_balance_diagnosis_counts_and_shares() -> None:
    rpc = FakeRpc(0, {ALICE: 100, BOB: 0})
    rows = [{"address": ALICE, "balance_raw": "100"}, {"address": BOB, "balance_raw": "40"}]
    out = balance_diagnosis(rpc, TOKEN, 5, rows, supply_raw=140, limit=10)
    assert out["checked"] == 2 and out["n_mismatch"] == 1 and out["mismatch_abs_raw"] == "40"
    assert out["max_balance_rel_diff"] == 1.0 and out["mismatch_share_of_supply"] == 40 / 140
    assert balance_diagnosis(rpc, TOKEN, 5, rows, supply_raw=140, limit=1)["n_mismatch"] == 0  # chỉ kiểm top-1


def test_fail_codes_each_reason_and_clean_case() -> None:
    clean = {"eth_call": {"status": "pass"}, "sync_all": {"result": "pass"}}
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts=clean) == []
    assert fail_codes(tinfo={"saturated_unresolved": [5], "transfers_partial": True}, snapshot_code="transfers_partial",
                      sanity_parts={}) == ["saturated_block"]
    assert fail_codes(tinfo={"transfers_partial": True}, snapshot_code="transfers_partial", sanity_parts={}) == ["transfers_partial"]
    assert fail_codes(tinfo={}, snapshot_code="negative_balance", sanity_parts={}) == ["negative_balance"]
    assert fail_codes(tinfo={"skipped_non_erc20": 2}, snapshot_code="skipped_logs", sanity_parts={}) == ["skipped_logs"]
    both = {"eth_call": {"status": "fail", "supply_match": False, "balances": [{"match": False}]}, "sync_all": {"result": "fail"}}
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts=both) == ["supply_mismatch", "holder_balance_mismatch", "sync_mismatch"]
    only_supply = {"eth_call": {"status": "fail", "supply_match": False, "balances": [{"match": True}]}}
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts=only_supply) == ["supply_mismatch"]
    via_diag = {"eth_call": {"status": "fail", "supply_match": True, "balances": [{"match": True}]}}
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts=via_diag, diagnosis={"n_mismatch": 3}) == ["holder_balance_mismatch"]
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts={"eth_call": {"status": "unavailable"}}) == ["eth_call_unavailable"]


def test_fail_codes_số_dư_âm_đã_bỏ_và_lệch_chỉ_thấy_khi_đối_chiếu_rộng() -> None:
    passed = {"eth_call": {"status": "pass", "balances": []}}
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts=passed, negative_clamped=True) == ["negative_balance_clamped"]
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts=passed, negative_clamped=True,
                      diagnosis={"status": "done", "n_mismatch": 2}) == ["negative_balance_clamped", "holder_balance_mismatch"]
    assert fail_codes(tinfo={}, snapshot_code=None, sanity_parts=passed, diagnosis={"status": "done", "n_mismatch": 0}) == []
