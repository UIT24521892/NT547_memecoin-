"""Bộ thu lịch sử ví EVM: đếm token creator đã tạo, thời điểm đầu của ví (reader giả, không gọi mạng)."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from memecoin.collect.evm_wallets import first_activity, paged_rows, summarize_creator

TOKEN, OTHER, HOOK = "0x" + "aa" * 20, "0x" + "bb" * 20, "0x" + "cc" * 20
LAUNCH = "0x" + "dd" * 20
END = 2_000_000


def tx(h: str, ts: int, *, to: str = "", contract: str = "", data: str = "0x", err: str = "0") -> dict[str, Any]:
    return {"hash": h, "timeStamp": str(ts), "to": to, "contractAddress": contract, "input": data, "isError": err}


def ttx(contract: str, ts: int) -> dict[str, Any]:
    return {"contractAddress": contract, "timeStamp": str(ts)}


def test_tạo_trực_tiếp_chỉ_đếm_token_đã_xác_minh_và_trước_cutoff() -> None:
    txs = [tx("0x1", 100, contract=OTHER), tx("0x2", 200, contract=HOOK), tx("0x3", 300, contract=TOKEN),
           tx("0x4", 400, contract="0x" + "ee" * 20, err="1"),           # tạo lỗi: không tính
           tx("0x5", END + 5, contract="0x" + "ff" * 20)]                # sau cutoff: không tính
    s = summarize_creator(txs, [ttx(OTHER, 150), ttx(TOKEN, 310)], TOKEN, "0x3", END)
    assert s["route"] == "direct" and s["self_tx_found"] and s["self_in_tokentx"]
    assert s["n_direct_contracts"] == 3 and s["n_direct_tokens_verified"] == 2
    assert s["other_token_ts"] == [100]                  # OTHER là token; HOOK không có lệnh chuyển ERC-20
    assert s["other_contract_ts"] == [100, 200]


def test_qua_launcher_đếm_cùng_đích_cùng_hàm() -> None:
    sel = "0xaa7ec999" + "0" * 64
    txs = [tx("0x1", 100, to=LAUNCH, data=sel), tx("0x2", 200, to=LAUNCH, data="0x12345678"),  # hàm khác
           tx("0x3", 300, to=LAUNCH, data=sel), tx("0x4", 350, to=LAUNCH, data=sel, err="1"),
           tx("0x5", END, to=LAUNCH, data=sel)]                                                  # đúng mốc end: sau cutoff
    s = summarize_creator(txs, [], TOKEN, "0x3", END)
    assert s["route"] == "launcher" and s["launcher_to"] == LAUNCH and s["launcher_method"] == "0xaa7ec999"
    assert s["n_launcher_calls"] == 2 and s["other_token_ts"] == [100]


def test_không_thấy_giao_dịch_tạo_token_thì_route_unknown_không_đếm_launcher() -> None:
    s = summarize_creator([tx("0x1", 100, to=LAUNCH, data="0xaa7ec999")], [], TOKEN, "0x9", END)
    assert s["route"] == "unknown" and not s["self_tx_found"] and s["other_token_ts"] == []


class FakeClient:
    network_requests = 0


class FakeReader:
    """Reader giả trả theo (action, page)."""
    def __init__(self, pages: dict[tuple[str, int], list[dict[str, Any]]], status: str = "1") -> None:
        self.pages, self.status, self.calls = pages, status, []
        self.key, self.url = "k", "u"
        self.client = SimpleNamespace(request=self.request, network_requests=0)

    def request(self, method: str, url: str, params: dict[str, Any]):
        self.calls.append(dict(params))
        rows = self.pages.get((params["action"], params["page"]), [])
        status = self.status if params["action"] == "txlistinternal" else ("1" if rows else "0")
        return SimpleNamespace(data={"status": status, "message": "m", "result": rows}, raw_ref="r", collected_at="c")


def test_first_activity_lấy_nhỏ_nhất_của_ba_nguồn() -> None:
    reader = FakeReader({("txlist", 1): [{"timeStamp": "500"}], ("tokentx", 1): [{"timeStamp": "300"}]}, status="2")
    a = first_activity(reader, "0xABC")
    assert a["first_activity_ts"] == 300 and a["first_txlistinternal_ts"] is None and a["calls"] == 3
    assert a["notes"] == ["txlistinternal:status2:m"]
    assert all(c["sort"] == "asc" and c["offset"] == 1 for c in reader.calls)


def test_first_activity_ví_trống() -> None:
    assert first_activity(FakeReader({}), "0xabc")["first_activity_ts"] is None


def test_paged_rows_dừng_khi_trang_thiếu_và_báo_chưa_đủ_khi_hết_trang() -> None:
    full = [{"timeStamp": str(i)} for i in range(2)]
    reader = FakeReader({("txlist", 1): full, ("txlist", 2): [{"timeStamp": str(END + 1)}]})
    r = paged_rows(reader, "txlist", "0xabc", 10, END, page_size=2, max_pages=5)
    assert r["complete"] and r["calls"] == 2 and len(r["rows"]) == 2 and r["after_cutoff_dropped"] == 1
    assert reader.calls[0]["endblock"] == 10
    r = paged_rows(FakeReader({("txlist", 1): full, ("txlist", 2): full}), "txlist", "0xabc", 10, END,
                   page_size=2, max_pages=2)
    assert not r["complete"] and r["calls"] == 2
