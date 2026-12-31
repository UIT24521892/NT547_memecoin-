"""Giải mã swap EVM V2/V3/V4/Aerodrome bằng dữ liệu giả lập (chỉ dùng trong test)."""
from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from typing import Any

import pytest

from memecoin.collect.evm_swaps import (attach_usd, decode_pool_logs, default_ranges, fetch_swap_logs,
                                        merge_ranges, protocol_of, swap_query, token0_of)
from memecoin.collect.http import CollectionError
from memecoin.collect.swaps import AERODROME_SWAP, V2_SWAP, V3_SWAP, V4_SWAP, decode_amounts

MEME = "0x" + "bb" * 20
WETH = "0x4200000000000000000000000000000000000006"
POOL = "0x" + "11" * 20
POOL_ID = "0x" + "22" * 32
OTHER_ID = "0x" + "33" * 32
MANAGER = "0x498581ff718922c3f8e6a244956af099b2652b2b"
CHAIN_CFG = {"factories": [{"name": "uniswap_v4", "address": MANAGER}]}
ROUTER = "0x" + "aa" * 20
TRADER = "0x" + "cc" * 20


def word(value: int) -> str:
    return f"{value % 2 ** 256:064x}"


def addr_topic(address: str) -> str:
    return "0x" + "0" * 24 + address[2:]


def make_log(topic: str, values: list[int], *, address: str = POOL, topics_extra: list[str] | None = None,
             tx: str = "0x" + "01" * 32, block: int = 100, index: int = 0) -> dict[str, Any]:
    return {"address": address, "topics": [topic, *(topics_extra or [addr_topic(ROUTER), addr_topic(TRADER)])],
            "data": "0x" + "".join(word(v) for v in values), "transactionHash": tx, "blockNumber": hex(block),
            "logIndex": hex(index), "timeStamp": hex(1_780_000_000), "source": "blockscout",
            "collected_at": "now", "raw_ref": "raw"}


class FakeReader:
    """Reader giả: gettxinfo trả `from` của người ký, khác sender/recipient trong log."""
    chain = "base"

    def __init__(self) -> None:
        self.calls = 0

    def call(self, method: str, params: list[Any]) -> Any:
        self.calls += 1
        tx = {"hash": params[0], "blockNumber": "100", "from": "0x" + "dd" * 20, "to": ROUTER, "success": True}
        return SimpleNamespace(data={"result": tx}, raw_ref="txraw")


def pool(version: str, dex: str | None = None, quote: str = WETH, address: str = POOL) -> dict[str, Any]:
    return {"pool_address": address, "token_address": MEME, "quote_token": quote, "dex": dex or f"uniswap_{version}",
            "version": version, "hooks": ""}


def decode(p: dict[str, Any], logs: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    swaps, unresolved, _ = decode_pool_logs(FakeReader(), p, logs, token_dec=18, partial=False)
    return swaps, unresolved


# MEME (0xbb..) > WETH (0x42..) nên WETH là token0, MEME là token1.
def test_token0_is_numerically_smaller_address_and_native_is_always_token0() -> None:
    assert token0_of(MEME, WETH) == WETH
    assert token0_of(MEME, "0x0000000000000000000000000000000000000000") == "0x" + "0" * 40


def test_v2_buy_and_sell_use_tx_from_as_trader() -> None:
    # Mua: pool nhận 5 WETH (amount0In), trả 100 MEME (amount1Out). Bán: ngược lại.
    buy = make_log(V2_SWAP, [5, 0, 0, 100])
    sell = make_log(V2_SWAP, [0, 100, 5, 0], index=1)
    swaps, unresolved = decode(pool("v2"), [buy, sell])
    assert not unresolved
    assert [s["side"] for s in swaps] == ["buy", "sell"]
    assert swaps[0]["amount_token_raw"] == "100" and swaps[0]["amount_quote_raw"] == "5"
    assert swaps[0]["trader"] == "0x" + "dd" * 20          # tx.from, không phải router/recipient
    assert swaps[0]["swap_sender"] == ROUTER and swaps[0]["swap_recipient"] == TRADER
    assert swaps[0]["amount_usd"] is None and swaps[0]["tx_to"] == ROUTER


def test_v3_buy_and_sell_signed_amounts() -> None:
    # V3: dương = pool nhận. Mua meme: pool nhận WETH (+), mất MEME (-).
    buy = make_log(V3_SWAP, [5, -100, 1, 1, 0])
    sell = make_log(V3_SWAP, [-5, 100, 1, 1, 0], index=1)
    swaps, _ = decode(pool("v3"), [buy, sell])
    assert [s["side"] for s in swaps] == ["buy", "sell"]
    assert swaps[1]["amount_token_raw"] == "100"


def test_v4_sign_is_caller_perspective_and_uses_pool_id_not_manager_address() -> None:
    # V4: âm = người gọi trả. Mua meme: người gọi trả WETH (amount0 < 0), nhận MEME (amount1 > 0).
    topics = [POOL_ID, addr_topic(ROUTER)]
    buy = make_log(V4_SWAP, [-5, 100, 1, 1, 0, 3000], address=MANAGER, topics_extra=topics)
    sell = make_log(V4_SWAP, [5, -100, 1, 1, 0, 3000], address=MANAGER, topics_extra=topics, index=1)
    swaps, _ = decode(pool("v4", address=POOL_ID), [buy, sell])
    assert [s["side"] for s in swaps] == ["buy", "sell"]
    assert swaps[0]["pool_address"] == POOL_ID and swaps[0]["swap_sender"] == ROUTER
    assert swaps[0]["swap_recipient"] is None


def test_v4_native_eth_quote_makes_quote_currency0() -> None:
    native = "0x" + "0" * 40
    log = make_log(V4_SWAP, [-7, 50, 1, 1, 0, 3000], address=MANAGER, topics_extra=[POOL_ID, addr_topic(ROUTER)])
    swaps, _ = decode(pool("v4", quote=native, address=POOL_ID), [log])
    assert swaps[0]["side"] == "buy" and swaps[0]["amount_token_raw"] == "50" and swaps[0]["amount_quote_raw"] == "7"


def test_aerodrome_uses_own_topic_and_v2_layout() -> None:
    assert AERODROME_SWAP != V2_SWAP
    p = pool("v2", dex="aerodrome")
    assert protocol_of(p) == "aerodrome"
    buy = make_log(AERODROME_SWAP, [5, 0, 0, 100])
    swaps, unresolved = decode(p, [buy])
    assert swaps[0]["side"] == "buy" and not unresolved
    # Log Uniswap V2 đưa nhầm vào pool Aerodrome không được giải mã
    swaps, unresolved = decode(p, [make_log(V2_SWAP, [5, 0, 0, 100])])
    assert not swaps and "không khớp" in unresolved[0]["error"]


def test_malformed_swaps_are_unresolved_not_guessed() -> None:
    flash = make_log(V2_SWAP, [5, 0, 1, 100])                # có cả in và out cùng chân
    same_sign = make_log(V3_SWAP, [5, 100, 1, 1, 0])         # hai chân cùng dấu
    short = make_log(V4_SWAP, [1, 2], address=MANAGER)       # thiếu trường
    swaps, unresolved = decode(pool("v3"), [same_sign])
    assert not swaps and len(unresolved) == 1
    with pytest.raises(CollectionError):
        decode_amounts(flash, WETH, MEME, "v2")
    with pytest.raises(CollectionError):
        decode_amounts(short, WETH, MEME, "v4")


def test_swap_query_and_ranges() -> None:
    assert swap_query(pool("v2"), CHAIN_CFG) == (POOL, [V2_SWAP])
    assert swap_query(pool("v4", address=POOL_ID), CHAIN_CFG) == (MANAGER, [V4_SWAP, POOL_ID])
    assert default_ranges(date(2026, 6, 15)) == [(date(2026, 6, 9), date(2026, 6, 15))]
    merged = merge_ranges([(date(2026, 6, 9), date(2026, 6, 15)), (date(2026, 6, 16), date(2026, 6, 20)),
                           (date(2026, 7, 1), date(2026, 7, 2))])
    assert merged == [(date(2026, 6, 9), date(2026, 6, 20)), (date(2026, 7, 1), date(2026, 7, 2))]


class LogReader:
    """Reader giả cho fetch_swap_logs: trả log theo dải block, kèm 1 log của PoolId khác (phải bị bỏ)."""
    chain = "base"
    logs = {"provider": "blockscout", "max_rows_per_request": 3}

    def __init__(self, logs: list[dict[str, Any]]) -> None:
        self.all, self.requests = logs, []

    def block_at(self, ts: int) -> int:
        return ts // 1000

    def get_logs(self, start: int, end: int, address: Any, topics: Any) -> tuple[list[dict[str, Any]], Any]:
        self.requests.append((start, end))
        inside = [x for x in self.all if start <= int(x["blockNumber"], 16) <= end]
        return inside[:3], SimpleNamespace(raw_ref="r", collected_at="now")


def test_fetch_splits_on_row_cap_drops_foreign_logs_and_flags_partial() -> None:
    day = date(2026, 6, 15)
    from memecoin.collect.common import midnight
    base_block = midnight(day) // 1000
    stamp = hex(midnight(day) + 100)
    logs = []
    for i in range(5):
        log = make_log(V2_SWAP, [5, 0, 0, 100], block=base_block + i, index=i, tx=f"0x{i:064x}")
        log["timeStamp"] = stamp
        logs.append(log)
    foreign = make_log(V2_SWAP, [5, 0, 0, 100], address="0x" + "99" * 20, block=base_block + 1, index=9)
    foreign["timeStamp"] = stamp
    reader = LogReader(logs + [foreign])
    got, info = fetch_swap_logs(reader, pool("v2"), CHAIN_CFG, [(day, day)], cap=100)  # type: ignore[arg-type]
    assert len(got) == 5 and not info["swaps_partial"] and len(reader.requests) > 1     # đã chia dải
    got, info = fetch_swap_logs(reader, pool("v2"), CHAIN_CFG, [(day, day)], cap=2)     # type: ignore[arg-type]
    assert len(got) == 2 and info["swaps_partial"] and info["stop_reason"] == "swap_cap"
    assert [int(x["blockNumber"], 16) for x in got] == sorted(int(x["blockNumber"], 16) for x in got)


def test_attach_usd_only_where_hourly_price_exists() -> None:
    from decimal import Decimal
    rows = [{"pool_address": POOL, "block_time": "2026-06-15T10:20:00+00:00", "amount_token": "100",
             "amount_usd": None, "usd_method": None},
            {"pool_address": POOL, "block_time": "2026-06-15T11:20:00+00:00", "amount_token": "100",
             "amount_usd": None, "usd_method": None}]
    assert attach_usd(rows, {(POOL, "2026-06-15T10"): Decimal("0.5")}) == 1
    assert rows[0]["amount_usd"] == "50.0" and rows[1]["amount_usd"] is None


def test_network_or_budget_error_aborts_pool_instead_of_becoming_unresolved() -> None:
    class Broken(FakeReader):
        def call(self, method: str, params: list[Any]) -> Any:
            raise CollectionError("Hết ngân sách request")
    with pytest.raises(CollectionError, match="ngân sách"):
        decode_pool_logs(Broken(), pool("v2"), [make_log(V2_SWAP, [5, 0, 0, 100])], token_dec=18, partial=False)


def test_transfer_check_match_mismatch_and_aerodrome_fee_tolerance() -> None:
    from memecoin.collect.evm_swaps import ERC20_TRANSFER, transfer_check

    def transfer(token: str, src: str, dst: str, amount: int) -> dict[str, Any]:
        return {"address": token, "topics": [ERC20_TRANSFER, addr_topic(src), addr_topic(dst), None], "data": hex(amount)}
    swap_sell = {"side": "sell", "amount_token_raw": "1000", "amount_quote_raw": "7"}
    logs = [transfer(MEME, TRADER, POOL, 1000), transfer(WETH, POOL, TRADER, 7)]
    assert transfer_check(logs, [swap_sell], holder=POOL, token=MEME, quote=WETH)["auto_result"] == "match"
    wrong_sign = [transfer(MEME, POOL, TRADER, 1000), transfer(WETH, TRADER, POOL, 7)]
    assert transfer_check(wrong_sign, [swap_sell], holder=POOL, token=MEME, quote=WETH)["auto_result"] == "mismatch"
    taxed = [transfer(MEME, TRADER, POOL, 997), transfer(WETH, POOL, TRADER, 7)]
    assert transfer_check(taxed, [swap_sell], holder=POOL, token=MEME, quote=WETH)["auto_result"] == "mismatch"
    assert transfer_check(taxed, [swap_sell], holder=POOL, token=MEME, quote=WETH,
                          inbound_fee_max=0.01)["auto_result"] == "match"
    assert transfer_check(logs, [swap_sell], holder=POOL, token=MEME, quote=WETH,
                          tx_truncated=True)["auto_result"] == "not_comparable"


def test_chunk_blocks_pre_splits_window_without_losing_logs() -> None:
    from memecoin.collect.common import midnight
    day = date(2026, 6, 15)
    base_block = midnight(day) // 1000
    logs = []
    for i in range(0, 80, 8):
        log = make_log(V2_SWAP, [5, 0, 0, 100], block=base_block + i, index=i, tx=f"0x{i:064x}")
        log["timeStamp"] = hex(midnight(day) + 10)
        logs.append(log)
    reader = LogReader(logs)
    reader.logs = {"provider": "blockscout", "max_rows_per_request": 1000}
    got, info = fetch_swap_logs(reader, pool("v2"), CHAIN_CFG, [(day, day)], cap=100, chunk_blocks=20)  # type: ignore[arg-type]
    assert len(got) == 10 and len(reader.requests) >= 4 and not info["swaps_partial"]
    assert all(b - a <= 19 for a, b in reader.requests)


def test_pool_bỏ_ít_log_dùng_được_bỏ_nhiều_hoặc_partial_thì_không() -> None:
    from memecoin.collect.evm_swaps import dropped_log_share, usable_for_analysis
    # số đo thật 2026-12-06 (Ethereum): 0x63e54047, 0x970502ec, 0x05d1136e
    ok_small = {"complete": False, "swaps_partial": False, "swaps": 9612, "unresolved": 12}
    ok_v4 = {"complete": False, "swaps_partial": False, "swaps": 1271, "unresolved": 62}
    bad = {"complete": False, "swaps_partial": False, "swaps": 323, "unresolved": 316}
    partial = {"complete": False, "swaps_partial": True, "swaps": 50000, "unresolved": 0}
    assert abs(dropped_log_share(ok_v4) - 62 / 1333) < 1e-12
    assert usable_for_analysis(ok_small, 0.05) and usable_for_analysis(ok_v4, 0.05)
    assert not usable_for_analysis(bad, 0.05) and not usable_for_analysis(partial, 0.05)
    assert not usable_for_analysis(ok_v4, 0.01)                        # ngưỡng chặt hơn thì loại
    assert usable_for_analysis({"complete": True, "swaps_partial": False, "swaps": 0}, 0.0)
    assert dropped_log_share({"swaps": 0, "unresolved": 0}) == 0.0
