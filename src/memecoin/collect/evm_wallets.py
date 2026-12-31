"""Thu lịch sử ví EVM qua Blockscout cho hai feature: số token creator đã tạo (serial deployer) và ví mới (fresh).

Module làm gì:
1. Creator: đọc danh sách giao dịch (`txlist`) và lệnh chuyển ERC-20 (`tokentx`) của ví creator đến HẾT ngày
   cutoff, đếm contract ví đó đã tạo trực tiếp và số lần gọi cùng launcher/factory với cùng hàm đã tạo token này.
2. Ví mới: với các holder lớn tại cutoff, lấy thời điểm hoạt động ĐẦU TIÊN của địa chỉ trên chuỗi (giao dịch
   thường, giao dịch nội bộ, lệnh chuyển ERC-20; mỗi loại 1 lần gọi, sắp tăng dần, lấy 1 dòng).

Vì sao cần: paper chính §5.1.1 (trang 3938, PDF 9) coi ví "không có lịch sử trước đó" nắm > 30% cung là dấu hiệu
che giấu sở hữu; Cernera et al. (USENIX Sec 2023, §6) cho thấy một ít địa chỉ tạo rất nhiều token (token spammer).

Quy tắc thời điểm: dữ liệu creator chỉ lấy tới block cuối của ngày cutoff (`endblock`) và lọc lại theo
`timeStamp`; thời điểm đầu tiên của ví là sự kiện quá khứ (bản ghi sớm nhất), không phải trạng thái hiện tại.
Mọi lời gọi đi qua `HttpClient` (cache + retry + rate limit), chạy lại offline được.
"""
from __future__ import annotations

from typing import Any

from .evm import EvmReader, as_int
from .http import CollectionError

FIRST_ACTIVITY_ACTIONS = ("txlist", "txlistinternal", "tokentx")
# Giới hạn kỹ thuật của API Blockscout (không phải ngưỡng phân tích): page × offset ≤ 10.000.
# Đo 2026-12-06: vượt thì trả status 0 "Result window is too large" (13 token creator > 10.000 giao dịch).
BLOCKSCOUT_RESULT_WINDOW = 10_000


def account_rows(reader: EvmReader, action: str, address: str, *, sort: str = "asc", page: int = 1,
                 offset: int = 1, end_block: int | None = None, start_block: int = 0
                 ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Một trang của module `account` Blockscout (txlist / txlistinternal / tokentx). Trả (dòng, thông tin).

    "No transactions found" (status 0, result rỗng) là kết quả hợp lệ: ví chưa có bản ghi loại đó.
    """
    params: dict[str, Any] = {"module": "account", "action": action, "address": address.lower(), "sort": sort,
                              "page": page, "offset": offset, "apikey": reader.key}
    if end_block is not None:
        params.update(startblock=start_block, endblock=end_block)  # startblock=0 giữ nguyên khoá cache cũ
    response = reader.client.request("GET", reader.url, params=params)
    result = response.data.get("result")
    if not isinstance(result, list):
        raise CollectionError(f"Blockscout {action} không trả danh sách; raw={response.raw_ref}")
    return result, {"raw_ref": response.raw_ref, "collected_at": response.collected_at,
                    "status": str(response.data.get("status")), "message": str(response.data.get("message") or "")}


def first_activity(reader: EvmReader, address: str) -> dict[str, Any]:
    """Thời điểm (Unix) bản ghi sớm nhất của địa chỉ theo từng nguồn và nhỏ nhất của cả ba.

    Ba nguồn vì ví mới có thể chỉ NHẬN token (không gửi giao dịch nào) hoặc chỉ nhận ETH qua giao dịch nội bộ.
    Blockscout trả status "2" cho `txlistinternal` khi còn khối chưa xử lý xong: ghi lại ở `notes`.
    Chưa xét NFT (ERC-721/1155): ví chỉ có lịch sử NFT sẽ bị coi là "mới" hơn thực tế (hạn chế đã biết).

    Một nguồn lỗi (gặp 2026-12-06: `tokentx` của ví rất nhiều giao dịch bị Cloudflare HTTP 524) mà nguồn khác có
    bản ghi: ghi `notes` "<nguồn>:error" và `first_activity_incomplete=True`; khi đó `first_activity_ts` chỉ là CẬN
    TRÊN (nguồn thiếu chỉ có thể sớm hơn). Người gọi chỉ dùng được khi cận trên đã đủ kết luận "không mới"
    (`fresh_verdict_determined`). Cả ba nguồn đều không có bản ghi mà có nguồn lỗi → ném lỗi như cũ.
    """
    out: dict[str, Any] = {"address": address.lower(), "notes": [], "raw_refs": [], "calls": 0,
                           "first_activity_incomplete": False}
    errors: list[CollectionError] = []
    times = []
    for action in FIRST_ACTIVITY_ACTIONS:
        out["calls"] += 1
        try:
            rows, info = account_rows(reader, action, address, sort="asc", offset=1)
        except CollectionError as exc:
            errors.append(exc)
            out["notes"].append(f"{action}:error")
            out[f"first_{action}_ts"] = None
            continue
        out["raw_refs"].append(info["raw_ref"])
        if info["status"] not in ("0", "1"):
            out["notes"].append(f"{action}:status{info['status']}:{info['message'][:60]}")
        stamps = [as_int(r["timeStamp"]) for r in rows if r.get("timeStamp")]
        value = min(stamps) if stamps else None
        out[f"first_{action}_ts"] = value
        if value is not None:
            times.append(value)
    if errors and not times:
        raise errors[0]
    out["first_activity_ts"] = min(times) if times else None
    out["first_activity_incomplete"] = bool(errors)
    return out


def fresh_verdict_determined(act: dict[str, Any], verdict: bool | None) -> bool:
    """Kết luận "mới/không mới" có chắc không khi `first_activity_ts` có thể chỉ là cận trên.

    Đủ ba nguồn: luôn chắc. Thiếu nguồn: chỉ chắc khi đã là "không mới" (mốc thật chỉ có thể sớm hơn, càng
    không mới); "mới" hoặc None thì chưa chắc.
    """
    return not act.get("first_activity_incomplete") or verdict is False


def paged_rows(reader: EvmReader, action: str, address: str, end_block: int, end_ts: int, *,
               page_size: int, max_pages: int, result_window: int = BLOCKSCOUT_RESULT_WINDOW) -> dict[str, Any]:
    """Mọi dòng `action` của địa chỉ tới `end_block`, sắp tăng dần, tối đa `max_pages` × `page_size` dòng.

    Dòng có `timeStamp` >= `end_ts` (sau cutoff) bị bỏ và đếm. Đủ `max_pages` × `page_size` dòng mà vẫn còn
    thì `complete=False`: ví hoạt động quá nhiều, số đếm chỉ là cận dưới (docs/FEATURES.md: `high_activity`).

    Blockscout chỉ cho `page × offset ≤ result_window` (10.000, gặp 2026-12-06). Khi trang kế tiếp vượt mức đó,
    đọc tiếp bằng con trỏ block: `startblock` = block của dòng cuối, `page` = 1, và bỏ các dòng đã lấy thuộc
    đúng block đó để đọc lại trọn block (không thiếu, không trùng). Cả cửa sổ nằm trong một block thì không
    tiến được: báo lỗi thay vì lặp vô hạn.
    """
    raw: list[dict[str, Any]] = []
    refs: list[str] = []
    calls, start, page = 0, 0, 1
    complete = False
    while len(raw) < max_pages * page_size:
        if page * page_size > result_window:
            last = as_int(raw[-1]["blockNumber"])
            if last == start:
                raise CollectionError(f"Blockscout {action} {address}: hơn {result_window} dòng trong block {last}")
            raw = [row for row in raw if as_int(row["blockNumber"]) < last]
            start, page = last, 1
        batch, info = account_rows(reader, action, address, sort="asc", page=page, offset=page_size,
                                   end_block=end_block, start_block=start)
        calls += 1
        page += 1
        refs.append(info["raw_ref"])
        raw.extend(batch)
        if len(batch) < page_size:
            complete = True
            break
    rows = [row for row in raw if as_int(row.get("timeStamp") or 0) < end_ts]
    return {"rows": rows, "complete": complete, "calls": calls, "after_cutoff_dropped": len(raw) - len(rows),
            "raw_refs": refs}


def creator_tokentx(reader: EvmReader, creator: str, end_block: int, end_ts: int, txlist_complete: bool, *,
                    page_size: int, max_pages: int) -> tuple[dict[str, Any], str]:
    """`tokentx` của creator; trả (kết quả như `paged_rows`, lỗi hoặc "").

    Gặp 2026-12-06: `tokentx` của vài creator Base luôn trả HTTP 500 tại một bản ghi cố định (kể cả trang 1 dòng).
    Khi `txlist` đã vượt trần (creator `high_activity`), số token khác không được đếm nên `tokentx` không ảnh hưởng
    feature: ghi lỗi và trả rỗng. Creator có `txlist` đủ thì `tokentx` cần cho số token xác minh → vẫn ném lỗi.
    """
    try:
        return paged_rows(reader, "tokentx", creator, end_block, end_ts, page_size=page_size, max_pages=max_pages), ""
    except CollectionError as exc:
        if txlist_complete:
            raise
        return {"rows": [], "complete": False, "calls": 0, "after_cutoff_dropped": 0, "raw_refs": []}, str(exc)[:200]


def _selector(tx: dict[str, Any]) -> str:
    """4 byte đầu của input (hàm được gọi); input rỗng → '0x'."""
    return str(tx.get("input") or "0x").lower()[:10]


def _ok(tx: dict[str, Any]) -> bool:
    return str(tx.get("isError", "0")) == "0" and str(tx.get("txreceipt_status", "1")) in ("1", "")


def summarize_creator(txs: list[dict[str, Any]], token_txs: list[dict[str, Any]], token: str, creation_tx: str,
                      end_ts: int) -> dict[str, Any]:
    """Đếm contract/token creator đã tạo đến hết ngày cutoff (hàm thuần, test được không cần mạng).

    - `direct`: giao dịch tạo contract thành công (to rỗng, có `contractAddress`).
    - `launcher`: nếu token này được tạo qua contract khác, các giao dịch thành công gửi tới CÙNG địa chỉ đó với
      CÙNG hàm (4 byte đầu input) như giao dịch đã tạo token này; mỗi lần gọi coi như tạo một token (xấp xỉ).
    - Token đã xác minh (cận dưới): contract tạo trực tiếp có xuất hiện trong `tokentx` của creator ≤ cutoff.
    `other_*_ts`: thời điểm các token/contract KHÁC token này, đều < `end_ts`.
    """
    token, creation_tx = token.lower(), (creation_tx or "").lower()
    txs = [t for t in txs if as_int(t.get("timeStamp") or 0) < end_ts]
    token_contracts = {str(t.get("contractAddress", "")).lower() for t in token_txs
                       if as_int(t.get("timeStamp") or 0) < end_ts}
    self_tx = next((t for t in txs if str(t.get("hash", "")).lower() == creation_tx), None)
    direct = [(str(t["contractAddress"]).lower(), as_int(t["timeStamp"]), str(t.get("hash", "")).lower()) for t in txs
              if not t.get("to") and t.get("contractAddress") and _ok(t)]
    route, launcher_to, method = "unknown", None, None
    launcher: list[tuple[str, int]] = []
    if self_tx is not None:
        if str(self_tx.get("contractAddress") or "").lower() == token:
            route = "direct"
        else:
            route, launcher_to, method = "launcher", str(self_tx.get("to") or "").lower(), _selector(self_tx)
            launcher = [(str(t.get("hash", "")).lower(), as_int(t["timeStamp"])) for t in txs
                        if str(t.get("to") or "").lower() == launcher_to and _selector(t) == method and _ok(t)]
    other_direct = [(a, ts) for a, ts, h in direct if a != token and h != creation_tx]
    other_launcher = [ts for h, ts in launcher if h != creation_tx]
    other_tokens = [ts for a, ts in other_direct if a in token_contracts] + other_launcher
    other_contracts = [ts for _, ts in other_direct] + other_launcher
    return {"route": route, "self_tx_found": self_tx is not None, "launcher_to": launcher_to, "launcher_method": method,
            "self_creation_ts": as_int(self_tx["timeStamp"]) if self_tx else None,
            "n_direct_contracts": len(direct), "n_direct_tokens_verified": sum(a in token_contracts for a, _, _ in direct),
            "n_launcher_calls": len(launcher), "self_in_tokentx": token in token_contracts,
            "other_token_ts": sorted(other_tokens), "other_contract_ts": sorted(other_contracts)}
