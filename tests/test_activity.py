"""Lọc trước pool EVM bằng số ngày có log Swap (dữ liệu giả, chỉ dùng trong test)."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from memecoin.collect.activity import V4_SWAP, count_swap_days, swap_filter
from memecoin.collect.common import load_config, midnight
from memecoin.collect.evm import event_topic
from memecoin.collect.http import CollectionError
from memecoin.collect.swaps import V2_SWAP

CHAINS = load_config("chains.yaml")
CREATED = date(2026, 6, 1)
LAST = date(2026, 10, 23)
POOL_V2 = {"version": "v2", "pool_address": "0x" + "ab" * 20}
POOL_V4 = {"version": "v4", "pool_address": "0x" + "cd" * 32}


class FakeReader:
    """Block = giây Unix (đơn giản hoá); trả log theo dải block, có trần dòng như Blockscout."""

    def __init__(self, days: list[date], address: str, topics: list[str], max_rows: int = 1000,
                 per_day: int = 1, fail: bool = False) -> None:
        self.logs = {"max_rows_per_request": max_rows}
        self.calls = 0
        self.fail = fail
        self.items = []
        for day in days:
            for i in range(per_day):
                stamp = midnight(day) + 3600 + i
                self.items.append({"address": address, "topics": topics, "blockNumber": hex(stamp),
                                   "timeStamp": hex(stamp), "transactionHash": f"0x{stamp:x}", "logIndex": "0x0"})

    def block_at(self, timestamp: int) -> int:
        return timestamp

    def get_logs(self, start: int, end: int, address: Any, topics: list[Any]) -> tuple[list[dict], None]:
        self.calls += 1
        if self.fail:
            raise CollectionError("giả lập lỗi mạng")
        found = [x for x in self.items if start <= int(x["blockNumber"], 16) <= end]
        return found[: self.logs["max_rows_per_request"]], None


def _days(n: int, first: date = date(2026, 6, 2), step: int = 1) -> list[date]:
    return [first + timedelta(days=i * step) for i in range(n)]


def _reader(days: list[date], pool: dict = POOL_V2, **kw: Any) -> FakeReader:
    address, topics = swap_filter(pool, CHAINS["ethereum"])
    return FakeReader(days, address, [t for t in topics], **kw)


def test_v4_swap_topic_matches_official_signature() -> None:
    # Chữ ký event Swap trong IPoolManager (v4-core, đọc 2026-11-13).
    assert V4_SWAP == event_topic("Swap(bytes32,address,int128,int128,uint160,uint128,int24,uint24)")
    address, topics = swap_filter(POOL_V4, CHAINS["ethereum"])
    assert address == "0x000000000004444c5dc75cb358380d2e3de08a90"
    assert topics == [V4_SWAP, POOL_V4["pool_address"]]
    assert swap_filter(POOL_V2, CHAINS["ethereum"]) == (POOL_V2["pool_address"], [V2_SWAP])


def test_passes_with_seven_swap_days() -> None:
    result = count_swap_days(_reader(_days(7)), POOL_V2, CHAINS["ethereum"], CREATED, LAST, 7)
    assert (result.passed, result.swap_days, result.reason) == (True, 7, "enough_days")


def test_rejects_with_six_swap_days_even_if_many_swaps() -> None:
    # Ca âm: nhiều swap nhưng chỉ trong 6 ngày khác nhau.
    result = count_swap_days(_reader(_days(6), per_day=50), POOL_V2, CHAINS["ethereum"], CREATED, LAST, 7)
    assert (result.passed, result.swap_days, result.reason) == (False, 6, "too_few_days")


def test_ignores_creation_day_and_days_after_last_cutoff() -> None:
    # Ngày tạo không tính (giống quy tắc "ngày giao dịch đầy đủ"); sau cutoff muộn nhất không tính.
    days = [CREATED] + _days(5) + [LAST + timedelta(days=1), LAST + timedelta(days=2)]
    reader = _reader(days)
    # Block giả = giây Unix nên dải truy vấn đã loại ngày ngoài khoảng; kiểm tra thêm bằng cách nới dải.
    reader.block_at = lambda ts: ts - 86400 * 3 if ts < midnight(LAST) else ts + 86400 * 3  # type: ignore[assignment]
    result = count_swap_days(reader, POOL_V2, CHAINS["ethereum"], CREATED, LAST, 7)
    assert (result.passed, result.swap_days) == (False, 5)


def test_full_page_splits_until_complete_before_rejecting() -> None:
    # 6 ngày, mỗi ngày 30 swap, trần 10 dòng/lần: phải chia dải và đọc hết mới được loại.
    reader = _reader(_days(6, step=10), per_day=30, max_rows=10)
    result = count_swap_days(reader, POOL_V2, CHAINS["ethereum"], CREATED, LAST, 7, max_calls=500)
    assert (result.passed, result.swap_days) == (False, 6)
    assert reader.calls > 1


def test_full_page_counts_early_and_stops() -> None:
    # Trang đầy vẫn là swap thật: đủ 7 ngày ngay trang đầu thì dừng, không chia tiếp.
    reader = _reader(_days(20), max_rows=10)
    result = count_swap_days(reader, POOL_V2, CHAINS["ethereum"], CREATED, LAST, 7)
    assert (result.passed, reader.calls) == (True, 1)


def test_uncertain_cases_never_reject() -> None:
    # Lỗi mạng, thiếu timestamp hoặc vượt số lần gọi: trả None để vẫn hỏi GeckoTerminal.
    failed = count_swap_days(_reader(_days(3), fail=True), POOL_V2, CHAINS["ethereum"], CREATED, LAST, 7)
    assert failed.passed is None
    reader = _reader(_days(3))
    for item in reader.items:
        del item["timeStamp"]
    assert count_swap_days(reader, POOL_V2, CHAINS["ethereum"], CREATED, LAST, 7).passed is None
    capped = count_swap_days(_reader(_days(6, step=10), per_day=30, max_rows=10), POOL_V2, CHAINS["ethereum"],
                             CREATED, LAST, 7, max_calls=2)
    assert (capped.passed, capped.reason) == (None, "max_calls")


def test_log_day_uses_utc() -> None:
    # 23:30 UTC ngày 2/6 vẫn là ngày 2/6 dù giờ Việt Nam đã sang 3/6.
    stamp = int(datetime(2026, 6, 2, 23, 30, tzinfo=timezone.utc).timestamp())
    reader = _reader([])
    address, topics = swap_filter(POOL_V2, CHAINS["ethereum"])
    reader.items = [{"address": address, "topics": topics, "blockNumber": hex(stamp), "timeStamp": hex(stamp),
                     "transactionHash": "0x1", "logIndex": "0x0"}]
    result = count_swap_days(reader, POOL_V2, CHAINS["ethereum"], date(2026, 6, 2), LAST, 1)
    assert (result.passed, result.swap_days) == (False, 0)  # đúng ngày tạo nên không tính


def test_batched_contract_creation_matches_single_lookup() -> None:
    # Hỏi tuổi theo lô phải cho cùng kết quả từng địa chỉ; địa chỉ thiếu bản ghi nhận None.
    from memecoin.collect.evm import EvmReader
    from memecoin.collect.http import Response

    a, b, c = ("0x" + x * 40 for x in "abc")

    class FakeClient:
        calls = 0

        def request(self, method: str, url: str, params: dict) -> Response:
            FakeClient.calls += 1
            asked = params["contractaddresses"].split(",")
            rows = [{"contractAddress": x.upper().replace("0X", "0x"), "timestamp": str(1000 + i),
                     "contractCreator": "0xDEAD", "txHash": "0x1"} for i, x in enumerate(asked) if x != c]
            return Response({"result": rows}, "raw/fake", "2026-11-13T00:00:00+00:00")

    reader = EvmReader.__new__(EvmReader)
    reader.chain, reader.client, reader.url, reader.key = "ethereum", FakeClient(), "http://fake", ""
    reader.prefetch_contract_creations([a, b, c])
    assert reader.contract_creation_time(a)[0] == 1000
    assert reader.contract_creation_time(b.upper().replace("0X", "0x"))[0] == 1001
    assert reader.contract_creation_time(c)[0] is None
    assert FakeClient.calls == 1  # ba địa chỉ, một lần gọi


# --- Base qua Blockscout (2026-11-18) -------------------------------------------------------------

AERODROME_SWAP = "0xb3e2773606abfd36b5bd91394b3a54d1398336c65005baf7bf7a05efeffaf75b"
POOL_AERO = {"dex": "aerodrome", "version": "v2", "pool_address": "0x" + "ef" * 20}
POOL_BASE_V4 = {"dex": "uniswap_v4", "version": "v4", "pool_address": "0x" + "12" * 32}


def test_aerodrome_swap_topic_differs_from_uniswap_v2() -> None:
    # IPool.sol (aerodrome-finance/contracts, main, đọc 2026-11-18): `to` indexed đứng thứ hai.
    assert event_topic("Swap(address,address,uint256,uint256,uint256,uint256)") == AERODROME_SWAP
    assert AERODROME_SWAP != V2_SWAP
    # Pool Aerodrome mang version "v2" (hoặc "stable") nhưng phải lọc theo topic Aerodrome.
    for version in ("v2", "stable"):
        assert swap_filter(dict(POOL_AERO, version=version), CHAINS["base"]) == (POOL_AERO["pool_address"],
                                                                                   [AERODROME_SWAP])
    # Uniswap V2 trên Base vẫn dùng topic V2.
    pool = {"dex": "uniswap_v2", "version": "v2", "pool_address": "0x" + "01" * 20}
    assert swap_filter(pool, CHAINS["base"]) == (pool["pool_address"], [V2_SWAP])


def test_aerodrome_pass_and_reject() -> None:
    address, topics = swap_filter(POOL_AERO, CHAINS["base"])
    ok = count_swap_days(FakeReader(_days(7), address, topics), POOL_AERO, CHAINS["base"], CREATED, LAST, 7)
    assert (ok.passed, ok.swap_days) == (True, 7)
    few = count_swap_days(FakeReader(_days(4), address, topics), POOL_AERO, CHAINS["base"], CREATED, LAST, 7)
    assert (few.passed, few.swap_days) == (False, 4)


def test_base_v4_filters_pool_manager_by_pool_id_topic1() -> None:
    from memecoin.collect.evm import log_matches_filter
    address, topics = swap_filter(POOL_BASE_V4, CHAINS["base"])
    assert address == "0x498581ff718922c3f8e6a244956af099b2652b2b"
    assert topics == [V4_SWAP, POOL_BASE_V4["pool_address"]]
    own = {"address": address, "topics": [V4_SWAP, POOL_BASE_V4["pool_address"], "0x" + "00" * 32]}
    other = {"address": address, "topics": [V4_SWAP, "0x" + "34" * 32, "0x" + "00" * 32]}
    assert log_matches_filter(own, address, topics) and not log_matches_filter(other, address, topics)
    # Nguồn trả nhầm log của PoolId khác thì không chắc → không loại.
    reader = FakeReader(_days(3), address, other["topics"])
    result = count_swap_days(reader, POOL_BASE_V4, CHAINS["base"], CREATED, LAST, 7)
    assert (result.passed, result.reason) == (None, "unexpected_log")
    ok = count_swap_days(FakeReader(_days(8), address, topics), POOL_BASE_V4, CHAINS["base"], CREATED, LAST, 7)
    assert ok.passed is True


def test_unsupported_pool_is_unknown_not_reject() -> None:
    pool = {"dex": "slipstream", "version": "cl", "pool_address": "0x" + "99" * 20}
    result = count_swap_days(_reader([]), pool, CHAINS["base"], CREATED, LAST, 7)
    assert result.passed is None and result.reason.startswith("unsupported_pool")


def test_base_blockscout_reader_uses_explorer_api_not_rpc(monkeypatch: Any) -> None:
    from memecoin.collect.evm import EvmReader, reader_uses_rpc
    from memecoin.collect.http import Response

    monkeypatch.setenv("BLOCKSCOUT_API_KEY", "k-scout")
    monkeypatch.setenv("DRPC_API_KEY", "k-drpc")

    class Client:
        offline = False

        def __init__(self) -> None:
            self.seen: list[dict] = []

        def request(self, method: str, url: str, params: dict) -> Response:
            self.seen.append(dict(params, url=url))
            return Response({"status": "1", "result": {"blockNumber": "47130126"}}, "raw", "now")

    client = Client()
    scout = EvmReader("base", client, CHAINS["base"])  # type: ignore[arg-type]  # khối logs = Blockscout
    assert not scout.uses_rpc and not reader_uses_rpc(scout)
    assert scout.url == "https://api.blockscout.com/8453/api"  # key đi trong tham số, không nối vào URL
    assert scout.block_at(midnight("2026-06-10") - 1) == 47130126
    assert client.seen[0]["action"] == "getblocknobytime"
    drpc = EvmReader("base", client, CHAINS["base"], logs_config=CHAINS["base"]["fallback_logs"])  # type: ignore[arg-type]
    assert drpc.uses_rpc and drpc.url.endswith("/k-drpc")


def test_token_age_falls_back_to_get_code_only_without_creation_record() -> None:
    from memecoin.collect.common import midnight as mid
    from memecoin.collect.window import token_is_new

    day = date(2026, 6, 10)

    class Scout:
        uses_rpc = False

        def __init__(self, created: int | None) -> None:
            self.created = created

        def contract_creation_time(self, token: str) -> tuple[int | None, dict]:
            return self.created, {"raw_ref": "scout"}

    class Rpc:
        uses_rpc = True
        chain = "base"
        config = {"block_time_seconds": 2}
        calls = 0

        def __init__(self, code_exists: bool) -> None:
            self.code_exists = code_exists

        def call(self, method: str, params: list) -> Any:
            from memecoin.collect.http import Response
            if method == "eth_blockNumber":
                return Response({"result": hex(60_000_000)}, "raw", "now")
            return Response({"result": {"timestamp": hex(1_700_000_000 + int(params[0], 16) * 2)}}, "raw", "now")

        def code_exists_at(self, token: str, block: int) -> tuple[bool, str]:
            Rpc.calls += 1
            return self.code_exists, "rpc"

    # Có bản ghi tạo: dùng Blockscout, không gọi dRPC.
    new, ev = token_is_new(Scout(mid(day) - 86400), "t", day, 7, fallback=Rpc(True))  # type: ignore[arg-type]
    assert new is True and ev["method"] == "getcontractcreation" and Rpc.calls == 0
    old, _ = token_is_new(Scout(mid(day) - 30 * 86400), "t", day, 7, fallback=Rpc(False))  # type: ignore[arg-type]
    assert old is False and Rpc.calls == 0
    # Không có bản ghi: hỏi eth_getCode như cách cũ (mã đã có 7 ngày trước → token cũ).
    old, ev = token_is_new(Scout(None), "t", day, 7, fallback=Rpc(True))  # type: ignore[arg-type]
    assert old is False and ev["method"] == "eth_getCode" and ev["fallback_from"] == "getcontractcreation_no_record"
    new, _ = token_is_new(Scout(None), "t", day, 7, fallback=Rpc(False))  # type: ignore[arg-type]
    assert new is True
    # Không có dự phòng (Ethereum): vẫn trả None như trước.
    assert token_is_new(Scout(None), "t", day, 7)[0] is None  # type: ignore[arg-type]


def test_base_prefilter_config() -> None:
    split = load_config("split.yaml")
    assert "base" in split["sampling"]["prefilter_swap_days_chains"]
    assert "ethereum" in split["sampling"]["prefilter_swap_days_chains"]
    # Solana 10.000 thêm 2026-12-04.
    assert split["sampling"]["screening_budget_pools_by_chain"] == {"ethereum": 10000, "base": 30000, "solana": 10000}
    scout = CHAINS["base"]["logs"]
    # Từ 2026-11-18: Blockscout là nguồn log chính của Base, dRPC là dự phòng.
    assert scout["provider"] == "blockscout" and scout["base_url"].endswith("/8453/api")
    assert CHAINS["base"]["fallback_logs"]["provider"] == "drpc"
    # Hai tiến trình dùng chung key Builder (15/giây): Base khoá nhịp riêng, tổng phải < 15.
    assert scout["client_name"] != CHAINS["ethereum"]["logs"]["provider"]
    assert scout["max_requests_per_second"] + CHAINS["ethereum"]["logs"]["max_requests_per_second"] < 15
    assert "discovery_logs" not in CHAINS["ethereum"]


def test_discovery_keeps_drpc_for_base_and_ethereum_unchanged() -> None:
    """Ứng viên Base dựng bằng dRPC 12/11: discovery phải đọc đúng khối dRPC để replay cache cũ."""
    from types import SimpleNamespace
    from memecoin.collect.cli import log_block

    base = SimpleNamespace(chain="base", log_source=None)
    assert log_block(base, CHAINS, discovery=True) == "fallback_logs"
    assert CHAINS["base"][log_block(base, CHAINS, discovery=True)]["provider"] == "drpc"
    assert log_block(base, CHAINS) == "logs"  # thu log/swap: Blockscout
    assert log_block(SimpleNamespace(chain="base", log_source="fallback_logs"), CHAINS) == "fallback_logs"
    eth = SimpleNamespace(chain="ethereum", log_source=None)
    assert log_block(eth, CHAINS, discovery=True) == log_block(eth, CHAINS) == "logs"
