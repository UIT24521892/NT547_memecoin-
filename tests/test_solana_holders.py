"""Holder snapshot Solana: dựng số dư từ pre/postTokenBalances giả lập, đối chiếu, xếp quality (dữ liệu giả)."""
from __future__ import annotations

from typing import Any

import pytest

from memecoin.collect.http import Response
from memecoin.collect.solana_holders import (BudgetExceeded, CreditLedger, HeliusHolders, HolderReplay, balance_in_tx,
                                             classify, diagnose, full_page_credits, holder_rows, initial_mint_owner,
                                             signatures_before)

MINT = "MintPump111"
OTHER = "OtherMint11"
CUTOFF_END = 1_000


def bal(index: int, owner: str, amount: int, mint: str = MINT) -> dict[str, Any]:
    return {"accountIndex": index, "mint": mint, "owner": owner, "programId": "TokenzQd",
            "uiTokenAmount": {"amount": str(amount), "decimals": 6}}


def tx(sig: str, t: int, keys: list[str], pre: list[dict], post: list[dict], *, err: Any = None,
       instructions: list[dict] | None = None) -> dict[str, Any]:
    return {"blockTime": t, "transaction": {"signatures": [sig], "message": {
                "accountKeys": [{"pubkey": k} for k in keys], "instructions": instructions or []}},
            "meta": {"err": err, "preTokenBalances": pre, "postTokenBalances": post, "innerInstructions": []}}


def create_tx() -> dict[str, Any]:
    """Tạo token: mint 1.000 vào kho bonding curve (CURVE_ATA), creator mua 700 ngay trong giao dịch tạo."""
    mint_to = {"parsed": {"type": "mintTo", "info": {"mint": MINT, "account": "CURVE_ATA", "amount": "1000"}}}
    return tx("s1", 100, ["CREATOR", "CURVE_ATA", "CREATOR_ATA"], [],
              [bal(1, "CURVE", 300), bal(2, "CREATOR", 700)], instructions=[mint_to])


def history() -> list[dict[str, Any]]:
    return [
        create_tx(),
        # creator chuyển 200 cho USER (có tham chiếu mint, ví dụ TransferChecked)
        tx("s2", 200, ["CREATOR", "CREATOR_ATA", "USER_ATA"], [bal(1, "CREATOR", 700)],
           [bal(1, "CREATOR", 500), bal(2, "USER", 200)]),
        # USER đốt 50 (burn giảm tổng cung)
        tx("s3", 300, ["USER", "USER_ATA"], [bal(1, "USER", 200)], [bal(1, "USER", 150)]),
        # creator bán 100 vào pool
        tx("s4", 400, ["CREATOR", "CREATOR_ATA", "POOL_VAULT"], [bal(1, "CREATOR", 500), bal(2, "POOL", 0)],
           [bal(1, "CREATOR", 400), bal(2, "POOL", 100)]),
    ]


def replay_of(txs: list[dict[str, Any]], cutoff_end: int = CUTOFF_END) -> HolderReplay:
    r = HolderReplay(mint=MINT, cutoff_end=cutoff_end)
    for t in txs:
        r.add(t)
    return r


def test_replay_last_observation_supply_and_flags() -> None:
    r = replay_of(history())
    assert r.last == {"CURVE_ATA": 300, "CREATOR_ATA": 400, "USER_ATA": 150, "POOL_VAULT": 100}
    assert r.supply == 950  # 1.000 mint − 50 burn: KHÔNG so với cung ban đầu
    assert r.total_balance() == r.supply and r.breaks == 0
    assert r.initial_mint_owner == "CURVE"  # không phải creator dù creator nhận nhiều hơn trong giao dịch tạo
    rows = holder_rows(r, pool="POOL", creator="CREATOR", curve_owner=r.initial_mint_owner)
    by = {x["address"]: x for x in rows}
    assert [x["address"] for x in rows] == ["CREATOR", "CURVE", "USER", "POOL"]
    assert by["POOL"]["is_pool"] and by["POOL"]["is_selected_pool"]
    assert by["CURVE"]["is_pool"] and not by["CURVE"]["is_selected_pool"]
    assert by["CREATOR"]["is_creator"] and not by["USER"]["is_creator"]
    assert by["USER"]["is_contract"] is None and not by["USER"]["is_burn"]


def test_holder_rows_aggregate_accounts_of_same_owner_and_burn_owner() -> None:
    r = replay_of([tx("a", 10, ["X1", "X2", "B"], [], [bal(0, "W", 5), bal(1, "W", 7),
                                                       bal(2, "1nc1nerator11111111111111111111111111111111", 3)])])
    rows = holder_rows(r, pool="POOL", creator=None)
    assert rows[0]["address"] == "W" and rows[0]["balance_raw"] == "12" and rows[0]["token_accounts"] == 2
    assert rows[1]["is_burn"]


def test_missing_transfer_creates_break_and_supply_mismatch() -> None:
    """Một lệnh Transfer không ghi mint bị sót: USER_ATA → OTHER_ATA 100; OTHER_ATA xuất hiện lại sau đó."""
    txs = history() + [tx("s6", 600, ["OTHER", "OTHER_ATA", "POOL_VAULT"], [bal(1, "OTHER", 100), bal(2, "POOL", 100)],
                          [bal(1, "OTHER", 0), bal(2, "POOL", 200)])]
    r = replay_of(txs)
    assert r.breaks == 1 and r.first_seen_nonzero == 1 and r.break_mass == 100
    assert r.last["USER_ATA"] == 150  # người gửi bị tính dư 100 (thật: 50)
    assert r.total_balance() - r.supply == 100


def test_replay_rejects_out_of_order_and_failed_and_dedupes() -> None:
    r = replay_of(history())
    r.add(history()[1])  # trùng chữ ký
    assert r.duplicates == 1 and r.transactions == 4
    with pytest.raises(Exception):
        r.add(tx("late", 50, ["A"], [], []))
    with pytest.raises(Exception):
        replay_of([tx("bad", 10, ["A"], [], [], err={"x": 1})])


def test_signatures_before_skips_future_and_failed() -> None:
    entries = [{"signature": "f", "blockTime": 1_500, "err": None},
               {"signature": "e", "blockTime": 900, "err": {"x": 1}},
               {"signature": "nt", "blockTime": None, "err": None},
               {"signature": "ok", "blockTime": 800, "err": None}]
    assert [e["signature"] for e in signatures_before(entries, CUTOFF_END)] == ["ok"]
    assert signatures_before(entries[:1], CUTOFF_END) == []


def test_balance_in_tx_absent_closed_and_uninformative() -> None:
    t = tx("x", 10, ["A_ATA", "B_ATA", "C_ATA"], [bal(0, "A", 5), bal(1, "B", 1)], [bal(1, "B", 6)])
    assert balance_in_tx(t, "A_ATA", MINT) == 0  # có ở pre, mất ở post: bị đóng/rút hết
    assert balance_in_tx(t, "B_ATA", MINT) == 6
    assert balance_in_tx(t, "C_ATA", MINT) is None  # chỉ được đọc, RPC không ghi số dư: không suy ra 0
    assert balance_in_tx(t, "D_ATA", MINT) is None
    assert balance_in_tx(t, "B_ATA", OTHER) is None


def check(account: str, rec: int, onchain: int | None) -> dict[str, Any]:
    return {"account": account, "reconstructed": rec, "onchain": onchain}


def test_classify_exact() -> None:
    r = replay_of(history())
    d = diagnose([check(a, v, v) for a, v in r.positive_accounts()], r.supply)
    v = classify(replay=r, diagnosis=d, tolerance=1e-4, history_complete=True)
    assert v["quality"] == "exact" and v["sanity_status"] == "pass" and v["fail_reason"] == ""


def test_classify_reject_when_mismatch_above_tolerance_and_corrected_diagnostic() -> None:
    txs = history() + [tx("s6", 600, ["OTHER", "OTHER_ATA", "POOL_VAULT"], [bal(1, "OTHER", 100), bal(2, "POOL", 100)],
                          [bal(1, "OTHER", 0), bal(2, "POOL", 200)])]
    r = replay_of(txs)
    truth = {"USER_ATA": 50}
    d = diagnose([check(a, v, truth.get(a, v)) for a, v in r.positive_accounts()], r.supply)
    v = classify(replay=r, diagnosis=d, tolerance=1e-4, history_complete=True)
    assert v["quality"] == "reject" and "holder_balance_mismatch" in v["fail_reason"]
    assert "history_gap" in v["fail_reason"] and "supply_mismatch" in v["fail_reason"]
    assert v["balance_mismatch_share_of_supply"] == pytest.approx(100 / 950)
    assert v["supply_rel_diff_if_corrected"] == 0  # chỉ là chẩn đoán, không đổi quality


def test_classify_approx_when_small_mismatch_within_tolerance() -> None:
    big = 10**12
    r = replay_of([tx("a", 10, ["X", "Y"], [], [bal(0, "W1", big), bal(1, "W2", big)])])
    d = diagnose([check("X", big, big - 10), check("Y", big, big)], r.supply)  # lệch 5e-12 tổng cung
    v = classify(replay=r, diagnosis=d, tolerance=1e-4, history_complete=True)
    assert v["quality"] == "approx" and v["sanity_status"] == "fail"


def test_classify_break_alone_is_never_exact() -> None:
    r = replay_of([tx("a", 10, ["X"], [], [bal(0, "W", 10)]), tx("b", 20, ["X"], [bal(0, "W", 9)], [bal(0, "W", 9)])])
    assert r.breaks == 1
    d = diagnose([check("X", 9, 9)], r.supply)
    r.supply = r.total_balance()  # giả định tổng cung khớp để chỉ còn lỗi đứt chuỗi
    v = classify(replay=r, diagnosis=d, tolerance=1e-4, history_complete=True)
    assert v["quality"] == "approx" and "history_gap" in v["fail_reason"]


def test_classify_unchecked_and_partial() -> None:
    r = replay_of(history())
    d = diagnose([check("CREATOR_ATA", 400, None)], r.supply)
    assert d["status"] == "unavailable" and d["mismatch_share_of_supply"] is None
    assert classify(replay=r, diagnosis=d, tolerance=1e-4, history_complete=True)["quality"] == "unchecked"
    v = classify(replay=r, diagnosis=None, tolerance=1e-4, history_complete=False)
    assert v["quality"] == "reject" and "history_partial" in v["fail_reason"]


def test_full_page_credits() -> None:
    assert full_page_credits(0) == 10 and full_page_credits(100) == 10 and full_page_credits(101) == 20
    assert full_page_credits(1000) == 100


def test_initial_mint_owner_none_without_mint_to() -> None:
    assert initial_mint_owner(tx("a", 1, ["X"], [], [bal(0, "W", 1)]), MINT) is None


class FakeClient:
    """Thay HttpClient: trả phản hồi định sẵn theo phương thức, đếm như gọi mạng thật."""

    def __init__(self, replies: dict[str, list[Any]]) -> None:
        self.replies, self.offline, self.cache_hits, self.network_requests, self.calls = replies, False, 0, 0, []

    def rpc(self, url: str, method: str, params: list[Any]) -> Response:
        self.network_requests += 1
        self.calls.append((method, params))
        return Response({"result": self.replies[method].pop(0)}, f"raw/{len(self.calls)}", "t")


def api_with(replies: dict[str, list[Any]], budget: int = 1000) -> tuple[HeliusHolders, FakeClient]:
    client = FakeClient(replies)
    return HeliusHolders(client, "u", CreditLedger(budget=budget)), client  # type: ignore[arg-type]


def test_balance_at_signature_match_costs_one_credit() -> None:
    api, client = api_with({"getSignaturesForAddress": [[{"signature": "s4", "blockTime": 400, "err": None}]]})
    got = api.balance_at("CREATOR_ATA", MINT, CUTOFF_END, "s4", 400)
    assert got["onchain"] == 400 and got["method"] == "signature_match" and api.ledger.spent == 1


def test_balance_at_reads_later_transaction_not_in_mint_history() -> None:
    later = tx("s9", 900, ["USER_ATA", "OTHER_ATA"], [bal(0, "USER", 150)], [bal(0, "USER", 50)])
    api, _ = api_with({"getSignaturesForAddress": [[{"signature": "s9", "blockTime": 900, "err": None}]],
                       "getTransaction": [later]})
    got = api.balance_at("USER_ATA", MINT, CUTOFF_END, "s3", 150)
    assert got["onchain"] == 50 and got["method"] == "get_transaction" and api.ledger.spent == 2


def test_balance_at_falls_back_when_page_is_all_after_cutoff() -> None:
    page = [{"signature": f"f{i}", "blockTime": 2_000, "err": None} for i in range(1000)]
    last = tx("s4", 400, ["POOL_VAULT"], [], [bal(0, "POOL", 100)])
    api, client = api_with({"getSignaturesForAddress": [page], "getTransactionsForAddress": [{"data": [last]}]})
    got = api.balance_at("POOL_VAULT", MINT, CUTOFF_END, "s4", 100)
    assert got["onchain"] == 100 and got["method"] == "tfa_match" and api.ledger.spent == 11
    options = client.calls[-1][1][1]
    assert options["filters"]["blockTime"]["lt"] == CUTOFF_END and options["sortOrder"] == "desc"


def test_balance_at_walks_back_over_read_only_transaction() -> None:
    """Giao dịch mới nhất chỉ ĐỌC kho pool (không ghi số dư, như ObserveFeePrice) → lùi về giao dịch trước."""
    observe = tx("obs", 950, ["ORACLE", "POOL_VAULT"], [], [])
    api, _ = api_with({"getSignaturesForAddress": [[{"signature": "obs", "blockTime": 950, "err": None},
                                                    {"signature": "s4", "blockTime": 400, "err": None}]],
                       "getTransaction": [observe]})
    got = api.balance_at("POOL_VAULT", MINT, CUTOFF_END, "s4", 100)
    assert got["onchain"] == 100 and got["method"] == "signature_match_walk" and api.ledger.spent == 2


def test_balance_at_tfa_fallback_walks_back() -> None:
    page = [{"signature": f"f{i}", "blockTime": 2_000, "err": None} for i in range(1000)]
    observe = tx("obs", 950, ["ORACLE", "POOL_VAULT"], [], [])
    sell = tx("s7", 900, ["POOL_VAULT"], [bal(0, "POOL", 100)], [bal(0, "POOL", 80)])
    api, client = api_with({"getSignaturesForAddress": [page],
                            "getTransactionsForAddress": [{"data": [observe]}, {"data": [observe, sell]}]})
    got = api.balance_at("POOL_VAULT", MINT, CUTOFF_END, "s4", 100)
    assert got["onchain"] == 80 and got["method"] == "tfa_desc" and api.ledger.spent == 21
    assert client.calls[-1][1][1]["limit"] == 20


def test_budget_stops_before_call() -> None:
    api, client = api_with({"getSignaturesForAddress": [[]]}, budget=0)
    with pytest.raises(BudgetExceeded):
        api.balance_at("X", MINT, CUTOFF_END, None, 0)
    assert client.network_requests == 0


def test_replay_history_pages_and_counts_credits() -> None:
    pages = [{"data": history()[:2], "paginationToken": "p2"}, {"data": history()[2:], "paginationToken": None}]
    api, _ = api_with({"getTransactionsForAddress": pages})
    r = HolderReplay(mint=MINT, cutoff_end=CUTOFF_END)
    meta = api.replay_history(r, 0, CUTOFF_END, max_transactions=100)
    assert meta["complete"] and r.transactions == 4 and api.ledger.spent == 20


def test_solanatracker_pricing_tfa_five_credits_per_call() -> None:
    """Solana Tracker (docs 07/12): getTransactionsForAddress 5 credit/lần, không theo số giao dịch trả về."""
    page = [{"signature": f"f{i}", "blockTime": 2_000, "err": None} for i in range(1000)]
    last = tx("s4", 400, ["POOL_VAULT"], [], [bal(0, "POOL", 100)])
    client = FakeClient({"getSignaturesForAddress": [page], "getTransactionsForAddress": [{"data": [last]}]})
    api = HeliusHolders(client, "u", CreditLedger(budget=1000), pricing="solanatracker")  # type: ignore[arg-type]
    got = api.balance_at("POOL_VAULT", MINT, CUTOFF_END, "s4", 100)
    assert got["method"] == "tfa_match" and api.ledger.spent == 1 + 5


def test_unknown_pricing_rejected() -> None:
    with pytest.raises(ValueError):
        HeliusHolders(FakeClient({}), "u", CreditLedger(budget=10), pricing="khác")  # type: ignore[arg-type]


def test_replay_page_size_follows_provider() -> None:
    """Solana Tracker chỉ nhận limit ≤ 100 ở chế độ full (lỗi -32602 thật ngày 07/12); Helius giữ 1.000."""
    for pricing, expected in (("helius", 1000), ("solanatracker", 100)):
        client = FakeClient({"getTransactionsForAddress": [{"data": [], "paginationToken": None}]})
        api = HeliusHolders(client, "u", CreditLedger(budget=1000), pricing=pricing)  # type: ignore[arg-type]
        api.replay_history(HolderReplay(mint=MINT, cutoff_end=CUTOFF_END), 0, CUTOFF_END, max_transactions=10)
        assert client.calls[0][1][1]["limit"] == expected


def test_std_client_takes_ordinary_methods_only() -> None:
    """Có std_client: getSignaturesForAddress/getTransaction đi client thường, getTransactionsForAddress đi client chính."""
    page = [{"signature": f"f{i}", "blockTime": 2_000, "err": None} for i in range(1000)]
    last = tx("s4", 400, ["POOL_VAULT"], [], [bal(0, "POOL", 100)])
    main = FakeClient({"getTransactionsForAddress": [{"data": [last]}]})
    std = FakeClient({"getSignaturesForAddress": [page]})
    api = HeliusHolders(main, "u", CreditLedger(budget=1000), pricing="solanatracker", std_client=std)  # type: ignore[arg-type]
    api.balance_at("POOL_VAULT", MINT, CUTOFF_END, "s4", 100)
    assert [m for m, _ in main.calls] == ["getTransactionsForAddress"]
    assert [m for m, _ in std.calls] == ["getSignaturesForAddress"]
    assert api.network_requests == 2 and api.ledger.spent == 6
