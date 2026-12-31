"""Dựng holder snapshot Solana (Token-2022) tại cutoff từ lịch sử giao dịch của địa chỉ mint, rồi đối chiếu.

Module làm gì:
1. **Dựng lại:** đọc mọi giao dịch thành công có tham chiếu mint, từ lúc tạo token tới hết ngày cutoff (Helius
   `getTransactionsForAddress`, `sortOrder=asc`). Với mỗi tài khoản token (token account) của mint, số dư tại
   cutoff = `postTokenBalances` ở lần xuất hiện CUỐI trong các giao dịch đó ("lần quan sát cuối").
2. **Đối chiếu độc lập:** với tối đa N tài khoản lớn nhất, đọc lịch sử của CHÍNH tài khoản đó (không qua mint),
   lấy giao dịch thành công cuối cùng có `blockTime` ≤ cutoff và số dư sau giao dịch đó. Bắt được các lệnh SPL
   `Transfer` không ghi mint (docs đọc 01/12) mà bước 1 bỏ sót.

Vì sao cần cách này: Solana RPC không cho hỏi số dư quá khứ (không có `eth_call` tại block cũ như EVM), nên số
dư tại cutoff chỉ suy được từ chính các giao dịch.

Ba số đo cho `quality` (cùng ý nghĩa và cùng hàm `snapshot_quality` với EVM; ngưỡng ở configs/chains.yaml):
- `supply_rel_diff`: |Σ số dư dựng lại − tổng cung tại cutoff| / tổng cung. Tổng cung tính từ chính dữ liệu:
  Σ qua mọi giao dịch của mint (Σ post − Σ pre) — mint/burn luôn tham chiếu mint nên không sót, còn lệnh chuyển
  ví → ví không đổi tổng. KHÔNG so với 1 tỷ vì token có thể bị đốt (burn).
- `balance_mismatch_share_of_supply`: Σ|số dư thật − dựng lại| của các tài khoản đã đối chiếu / tổng cung.
- `negative_share_of_supply`: luôn 0 (lần quan sát cuối không tạo số dư âm).
Thêm một chẩn đoán riêng Solana: **đứt chuỗi** (số dư TRƯỚC giao dịch ≠ số dư SAU ở lần xuất hiện trước, hoặc
lần đầu xuất hiện đã có số dư) = có giao dịch bị sót; khi đó bảng không bao giờ là `exact` (cùng tinh thần EVM:
"bảng không khớp tuyệt đối với chuỗi thì không complete").

Credit Helius (docs https://www.helius.dev/docs/billing/credits, đọc 2026-12-02): `getTransactionsForAddress`
full 10 credit/100 giao dịch trả về (làm tròn lên, tối thiểu 10); chế độ chỉ chữ ký 10 credit/lần;
`getSignaturesForAddress`, `getTransaction`, `getAccountInfo` 1 credit/lần. Số credit ở đây là ƯỚC TÍNH theo
bảng đó, chỉ cộng cho lần gọi mạng thành công (đọc cache = 0).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

from ..features.holder_snapshot import snapshot_quality
from .http import CollectionError, HttpClient, Response
from .raw_store import compress_body

TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
SPL_TOKEN = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
# Ví "đốt" thông dụng trên Solana: token gửi tới tài khoản của ví này không ai lấy ra được (không giảm cung).
BURN_OWNERS = frozenset({"1nc1nerator11111111111111111111111111111111"})


# ---------------------------------------------------------------------------------------------------------------
# Phần thuần (không gọi mạng)
# ---------------------------------------------------------------------------------------------------------------

def account_keys(tx: dict[str, Any]) -> list[str]:
    """Danh sách địa chỉ của giao dịch jsonParsed (gồm cả địa chỉ nạp từ lookup table)."""
    keys = tx["transaction"]["message"]["accountKeys"]
    return [k["pubkey"] if isinstance(k, dict) else k for k in keys]


def signature_of(tx: dict[str, Any]) -> str:
    return tx["transaction"]["signatures"][0]


def token_balances(tx: dict[str, Any], mint: str, side: str) -> dict[int, dict[str, Any]]:
    """`preTokenBalances`/`postTokenBalances` của đúng mint, theo chỉ số tài khoản."""
    rows = tx["meta"].get(f"{side}TokenBalances") or []
    return {b["accountIndex"]: b for b in rows if b.get("mint") == mint}


def _amount(entry: dict[str, Any] | None) -> int:
    return int(entry["uiTokenAmount"]["amount"]) if entry else 0


def rel_diff(a: int, b: int) -> float:
    """Sai lệch tương đối đối xứng |a-b| / max(a,b) trong [0,1] (giống EVM)."""
    top = max(a, b)
    return 0.0 if top == 0 else abs(a - b) / top


@dataclass
class HolderReplay:
    """Trạng thái khi đi qua giao dịch của mint theo thứ tự thời gian (xem docstring module).

    Chỉ nhận giao dịch có `blockTime` < `cutoff_end` (đầu ngày sau cutoff, Unix); giao dịch muộn hơn KHÔNG được
    dùng và được đếm ở `ignored_after_cutoff` (kiểm tra rò rỉ tương lai).
    """

    mint: str
    cutoff_end: int
    last: dict[str, int] = field(default_factory=dict)          # tài khoản token → số dư sau lần xuất hiện cuối
    owner: dict[str, str] = field(default_factory=dict)         # tài khoản token → ví chủ
    last_sig: dict[str, str] = field(default_factory=dict)      # tài khoản token → chữ ký lần xuất hiện cuối
    last_time: dict[str, int] = field(default_factory=dict)
    seen: set[str] = field(default_factory=set)
    supply: int = 0                                             # Σ(post − pre) = mint − burn tới cutoff
    breaks: int = 0
    break_mass: int = 0
    broken_accounts: set[str] = field(default_factory=set)
    first_seen_nonzero: int = 0
    transactions: int = 0
    duplicates: int = 0
    ignored_after_cutoff: int = 0
    max_block_time: int | None = None
    decimals: int | None = None
    programs: set[str] = field(default_factory=set)
    initial_mint_owner: str | None = None                       # ví nhận lệnh MintTo ở giao dịch đầu (bonding curve)

    def add(self, tx: dict[str, Any]) -> None:
        """Cộng một giao dịch; bỏ qua (và đếm) nếu sau cutoff hoặc trùng chữ ký."""
        block_time = int(tx["blockTime"])
        if block_time >= self.cutoff_end:
            self.ignored_after_cutoff += 1
            return
        if tx["meta"].get("err") is not None:
            raise CollectionError("Giao dịch lỗi lọt vào lịch sử (đã lọc status=succeeded).")
        signature = signature_of(tx)
        if signature in self.seen:
            self.duplicates += 1
            return
        if self.max_block_time is not None and block_time < self.max_block_time:
            raise CollectionError("Lịch sử không theo thứ tự thời gian tăng dần.")
        self.seen.add(signature)
        self.transactions += 1
        self.max_block_time = block_time
        keys = account_keys(tx)
        pre, post = token_balances(tx, self.mint, "pre"), token_balances(tx, self.mint, "post")
        first = self.transactions == 1
        for index in sorted(set(pre) | set(post)):
            account = keys[index]
            before, after = _amount(pre.get(index)), _amount(post.get(index))
            self.supply += after - before
            if account in self.last:
                if before != self.last[account]:
                    self.breaks += 1
                    self.break_mass += abs(before - self.last[account])
                    self.broken_accounts.add(account)
            elif before != 0:  # lần đầu thấy mà đã có số dư: thiếu giao dịch trước đó
                self.first_seen_nonzero += 1
                self.breaks += 1
                self.break_mass += before
                self.broken_accounts.add(account)
            self.last[account] = after
            self.last_sig[account] = signature
            self.last_time[account] = block_time
            entry = post.get(index) or pre.get(index) or {}
            if entry.get("owner"):
                self.owner[account] = entry["owner"]
            if entry.get("programId"):
                self.programs.add(entry["programId"])
            if self.decimals is None and entry.get("uiTokenAmount"):
                self.decimals = int(entry["uiTokenAmount"]["decimals"])
        if first:
            self.initial_mint_owner = initial_mint_owner(tx, self.mint)

    def positive_accounts(self) -> list[tuple[str, int]]:
        """Tài khoản có số dư > 0, sắp giảm dần (hoà thì theo địa chỉ để ổn định)."""
        return sorted(((a, v) for a, v in self.last.items() if v > 0), key=lambda kv: (-kv[1], kv[0]))

    def total_balance(self) -> int:
        return sum(self.last.values())


def initial_mint_owner(tx: dict[str, Any], mint: str) -> str | None:
    """Ví chủ của tài khoản nhận lệnh `mintTo` đầu tiên (pump.fun: kho của bonding curve).

    Không lấy "ví nhận nhiều nhất" vì creator có thể mua phần lớn cung ngay trong giao dịch tạo (gặp ở bài thử).
    """
    instructions = list(tx["transaction"]["message"].get("instructions") or [])
    for inner in tx["meta"].get("innerInstructions") or []:
        instructions.extend(inner.get("instructions") or [])
    keys = account_keys(tx)
    owners = {keys[i]: b.get("owner") for side in ("pre", "post") for i, b in token_balances(tx, mint, side).items()}
    for instruction in instructions:
        parsed = instruction.get("parsed")
        if isinstance(parsed, dict) and parsed.get("type") in ("mintTo", "mintToChecked"):
            info = parsed.get("info") or {}
            if info.get("mint") == mint and info.get("account") in owners:
                return owners[info["account"]]
    return None


def signatures_before(entries: Iterable[dict[str, Any]], cutoff_end: int) -> list[dict[str, Any]]:
    """Lọc kết quả `getSignaturesForAddress` (mới → cũ): chỉ giao dịch THÀNH CÔNG có blockTime < cutoff_end.

    Mục thiếu blockTime bị bỏ (không đoán thời điểm). Giữ nguyên thứ tự mới → cũ.
    """
    return [e for e in entries
            if e.get("blockTime") is not None and int(e["blockTime"]) < cutoff_end and e.get("err") is None]


def balance_in_tx(tx: dict[str, Any], account: str, mint: str) -> int | None:
    """Số dư của `account` (đúng mint) SAU giao dịch; None nếu giao dịch không cho biết số dư đó.

    - Có ở `postTokenBalances` → số dư đó.
    - Có ở `preTokenBalances` mà không có ở post (bị đóng/rút hết trong giao dịch) → 0.
    - Không có ở cả hai (tài khoản không có trong giao dịch, hoặc chỉ được đọc mà RPC không ghi số dư — gặp
      02/12: giao dịch `ObserveFeePrice` của một oracle đọc kho pool, không có token balance nào) → None:
      KHÔNG suy ra 0, nơi gọi phải lùi về giao dịch trước đó.
    """
    keys = account_keys(tx)
    if account not in keys:
        return None
    for side in ("post", "pre"):
        for index, entry in token_balances(tx, mint, side).items():
            if keys[index] == account:
                return _amount(entry) if side == "post" else 0
    return None


def diagnose(checks: list[dict[str, Any]], supply: int) -> dict[str, Any]:
    """Gộp kết quả đối chiếu từng tài khoản: số lệch, Σ|lệch|/tổng cung, lệch tương đối lớn nhất.

    `checks`: mỗi mục có `account`, `reconstructed`, `onchain` (None = không đọc được). Có mục None thì
    `status=unavailable` và không trả tỷ lệ lệch (không đoán), giống EVM khi eth_call lỗi.
    """
    unavailable = [c for c in checks if c.get("onchain") is None]
    done = [c for c in checks if c.get("onchain") is not None]
    bad = [c for c in done if int(c["onchain"]) != int(c["reconstructed"])]
    total_abs = sum(abs(int(c["onchain"]) - int(c["reconstructed"])) for c in bad)
    max_rel = max((rel_diff(int(c["onchain"]), int(c["reconstructed"])) for c in done), default=0.0)
    net = sum(int(c["reconstructed"]) - int(c["onchain"]) for c in bad)  # dựng lại − thật (dùng cho chẩn đoán)
    out = {"status": "unavailable" if unavailable else "done", "checked": len(done), "unavailable": len(unavailable),
           "n_mismatch": len(bad), "mismatch_abs_raw": str(total_abs), "net_excess_raw": str(net),
           "max_balance_rel_diff": max_rel,
           "mismatch_share_of_supply": (total_abs / supply if supply > 0 else None) if not unavailable else None,
           "worst": sorted(({"account": c["account"], "reconstructed": str(c["reconstructed"]), "onchain": str(c["onchain"])}
                            for c in bad), key=lambda b: -abs(int(b["onchain"]) - int(b["reconstructed"])))[:10]}
    return out


def classify(*, replay: HolderReplay, diagnosis: dict[str, Any] | None, tolerance: float,
             history_complete: bool) -> dict[str, Any]:
    """Xếp `sanity_status`, `fail_reason`, `quality` cho một token đã dựng (cùng hàm `snapshot_quality` với EVM).

    sanity: `fail` nếu tổng cung lệch, có tài khoản lệch hoặc có đứt chuỗi; `pass` nếu đối chiếu xong và không
    lệch; `unchecked` nếu chưa đối chiếu được mà không thấy lệch. Lịch sử chưa đọc hết (`history_complete=False`)
    thì luôn `reject` vì số dư có thể thiếu cả giao dịch tham chiếu mint.
    """
    supply = replay.supply
    supply_rel = abs(replay.total_balance() - supply) / supply if supply > 0 else None
    codes: list[str] = []
    if not history_complete:
        codes.append("history_partial")
    if replay.breaks:
        codes.append("history_gap")
    if supply_rel is None:
        codes.append("empty_supply")
    elif supply_rel > 0:
        codes.append("supply_mismatch")
    done = bool(diagnosis) and diagnosis.get("status") == "done"
    if diagnosis and diagnosis.get("n_mismatch"):
        codes.append("holder_balance_mismatch")
    if not done:
        codes.append("verify_unavailable")
    if any(c in codes for c in ("history_gap", "supply_mismatch", "holder_balance_mismatch", "empty_supply")):
        sanity = "fail"
    else:
        sanity = "pass" if done else "unchecked"
    mismatch = diagnosis.get("mismatch_share_of_supply") if done else None
    quality = "reject" if not history_complete else snapshot_quality(
        sanity=sanity, tolerance=tolerance, supply_rel_diff=supply_rel, mismatch_share=mismatch, negative_share=0.0)
    # CHẨN ĐOÁN, không dùng cho quality: nếu thay số dư các tài khoản lệch bằng số dư thật thì tổng cung còn lệch
    # bao nhiêu. Bằng 0 nghĩa là phần lệch nằm gọn trong các tài khoản đã đối chiếu (chỉ ghi lại, không sửa số).
    corrected = None
    if done and supply > 0:
        corrected = abs(replay.total_balance() - int(diagnosis.get("net_excess_raw", "0")) - supply) / supply
    return {"sanity_status": sanity, "fail_reason": ";".join(codes), "supply_rel_diff": supply_rel,
            "supply_rel_diff_if_corrected": corrected,
            "balance_mismatch_share_of_supply": mismatch, "negative_share_of_supply": 0.0,
            "max_balance_rel_diff": diagnosis.get("max_balance_rel_diff") if done else None,
            "n_balance_mismatch": diagnosis.get("n_mismatch") if done else None, "quality": quality,
            "break_mass_share_of_supply": replay.break_mass / supply if supply > 0 else None}


def holder_rows(replay: HolderReplay, *, pool: str, creator: str | None,
                curve_owner: str | None = None) -> list[dict[str, Any]]:
    """Gộp số dư theo ví chủ (owner), gắn cờ như bảng EVM. Chỉ ví có số dư > 0, sắp giảm dần.

    `is_pool`: ví chủ là pool đã chọn (kho của pool do PDA pool sở hữu) hoặc bonding curve pump.fun
    (`curve_owner`, cũng là đường cong AMM). `is_burn`: ví đốt thông dụng. `is_contract` để None (chưa kiểm PDA).
    """
    balances: dict[str, int] = {}
    accounts: dict[str, int] = {}
    for account, value in replay.last.items():
        if value <= 0:
            continue
        holder = replay.owner.get(account, account)
        balances[holder] = balances.get(holder, 0) + value
        accounts[holder] = accounts.get(holder, 0) + 1
    return [{"address": a, "balance_raw": str(b), "is_pool": a == pool or (curve_owner is not None and a == curve_owner),
             "is_selected_pool": a == pool, "is_hook": False, "is_burn": a in BURN_OWNERS,
             "is_creator": creator is not None and a == creator, "is_factory": False, "is_contract": None,
             "is_known_cex": False, "token_accounts": accounts[a]}
            for a, b in sorted(balances.items(), key=lambda kv: (-kv[1], kv[0]))]


def full_page_credits(n_returned: int) -> int:
    """Credit ước tính cho một trang full: 10 credit/100 giao dịch, làm tròn lên, tối thiểu 10."""
    return max(10, 10 * math.ceil(n_returned / 100))


# Credit ước tính một lần `getTransactionsForAddress` theo nhà cung cấp (details, số giao dịch trả về).
# Helius: docs đọc 2026-12-02 (full 10/100 tx, chữ ký 10/lần). Solana Tracker: docs đọc 2026-12-07
# (docs.solanatracker.io/solana-rpc/credits-and-rate-limits.md, "Full-history scans" 5 credit/lần, mọi chế độ).
# Các lời gọi khác (getSignaturesForAddress, getTransaction, getAccountInfo) là 1 credit ở cả hai.
TFA_PRICING: dict[str, Callable[[str, int], int]] = {
    "helius": lambda details, n: full_page_credits(n) if details == "full" else 10,
    "solanatracker": lambda details, n: 5,
}
# Cỡ trang tối đa của chế độ full: Helius nhận 1.000 (giữ nguyên để dùng lại cache cũ); Solana Tracker trả
# lỗi -32602 "limit must be between 1 and 100" khi xin 1.000 (đo 2026-12-07).
FULL_PAGE_LIMIT: dict[str, int] = {"helius": 1000, "solanatracker": 100}


# ---------------------------------------------------------------------------------------------------------------
# Phần gọi mạng (qua HttpClient: cache + retry + rate limit)
# ---------------------------------------------------------------------------------------------------------------

class BudgetExceeded(CollectionError):
    """Chạm trần credit ước tính của lượt chạy; dừng, chạy lại từ cache được."""


@dataclass
class CreditLedger:
    """Đếm credit Helius ƯỚC TÍNH cho các lần gọi mạng mới (đọc cache = 0) và dừng khi chạm trần."""

    budget: int
    spent: int = 0
    calls: int = 0
    fresh_raw_refs: list[str] = field(default_factory=list)

    def check(self, upcoming: int) -> None:
        if self.spent + upcoming > self.budget:
            raise BudgetExceeded(f"Chạm trần {self.budget} credit ước tính (đã dùng {self.spent}).")


class HeliusHolders:
    """Các lời gọi Helius cho holder snapshot; mỗi lời gọi đi qua HttpClient và cộng credit vào sổ."""

    def __init__(self, client: HttpClient, url: str, ledger: CreditLedger, max_tx_version: int = 1,
                 pricing: str = "helius", std_client: HttpClient | None = None) -> None:
        """`std_client` (tuỳ chọn): client riêng cho các phương thức THƯỜNG (không phải getTransactionsForAddress),
        dùng khi nhà cung cấp giới hạn nhịp khác nhau theo nhóm phương thức (Solana Tracker Free: Full-history
        1 lần/giây, còn lại 5 lần/giây chung). None = mọi lời gọi qua `client` như cũ."""
        if pricing not in TFA_PRICING:
            raise ValueError(f"Không biết bảng giá {pricing!r}.")
        self.client, self.url, self.ledger, self.max_tx_version = client, url, ledger, max_tx_version
        self.pricing, self.std_client = pricing, std_client

    def _clients(self) -> list[HttpClient]:
        return [self.client] + ([self.std_client] if self.std_client is not None else [])

    @property
    def network_requests(self) -> int:
        return sum(c.network_requests for c in self._clients())

    @property
    def cache_hits(self) -> int:
        return sum(c.cache_hits for c in self._clients())

    def _tfa_credits(self, details: str, n_returned: int) -> int:
        """Credit ước tính của một lần `getTransactionsForAddress` theo bảng giá của nhà cung cấp."""
        return TFA_PRICING[self.pricing](details, n_returned)

    def _call(self, method: str, params: list[Any], credits: Callable[[Response], int], worst: int) -> Response:
        """Gọi một RPC; trước khi gọi kiểm còn đủ `worst` credit, sau khi gọi mạng cộng credit thật ước tính."""
        client = self.std_client if (self.std_client is not None and method != "getTransactionsForAddress") else self.client
        hits = client.cache_hits
        if not client.offline:
            self.ledger.check(worst)
        response = client.rpc(self.url, method, params)
        if client.cache_hits == hits:  # gọi mạng thật
            self.ledger.spent += credits(response)
            self.ledger.calls += 1
            self.ledger.fresh_raw_refs.append(response.raw_ref)
        return response

    def token_program(self, mint: str) -> str | None:
        """Chương trình sở hữu tài khoản mint (Token-2022 hay SPL cổ điển); không đổi theo thời gian."""
        response = self._call("getAccountInfo", [mint, {"encoding": "jsonParsed"}], lambda r: 1, 1)
        value = (response.data.get("result") or {}).get("value")
        return value.get("owner") if value else None

    def _tfa_options(self, details: str, start: int, end: int, sort_order: str, limit: int,
                     cursor: str | None) -> dict[str, Any]:
        options: dict[str, Any] = {"transactionDetails": details, "sortOrder": sort_order, "limit": limit}
        if details == "full":  # giữ đúng thứ tự khoá của HeliusReader.history để dùng lại cache bài thử
            options.update({"encoding": "jsonParsed", "maxSupportedTransactionVersion": self.max_tx_version})
        options["filters"] = {"blockTime": {"gte": start, "lt": end}, "status": "succeeded"}
        if cursor:
            options["paginationToken"] = cursor
        return options

    def count_history(self, address: str, start: int, end: int, cap: int) -> dict[str, Any]:
        """Đếm giao dịch thành công trong [start, end) bằng chế độ chỉ chữ ký (10 credit/1.000); dừng khi > cap."""
        cursor, count, pages, complete = None, 0, 0, False
        while count <= cap:
            options = self._tfa_options("signatures", start, end, "asc", 1000, cursor)
            response = self._call("getTransactionsForAddress", [address, options],
                                  lambda r: self._tfa_credits("signatures", 1000), self._tfa_credits("signatures", 1000))
            pages += 1
            result = response.data["result"]
            count += len(result["data"])
            cursor = result.get("paginationToken")
            if not cursor or not result["data"]:
                complete = True
                break
        return {"count": count, "complete": complete, "over_cap": count > cap, "pages": pages}

    def replay_history(self, replay: HolderReplay, start: int, end: int, *, max_transactions: int) -> dict[str, Any]:
        """Đọc full từng trang 1.000 giao dịch (cũ → mới) và cộng ngay vào `replay` (không giữ cả lịch sử trong RAM)."""
        cursor, pages, complete, reason = None, 0, False, "transaction_cap"
        tokens: set[str] = set()
        while replay.transactions < max_transactions:
            options = self._tfa_options("full", start, end, "asc", FULL_PAGE_LIMIT[self.pricing], cursor)
            response = self._call("getTransactionsForAddress", [replay.mint, options],
                                  lambda r: self._tfa_credits("full", len(r.data["result"]["data"])),
                                  self._tfa_credits("full", FULL_PAGE_LIMIT[self.pricing]))
            pages += 1
            result = response.data["result"]
            for tx in result["data"]:
                if not start <= int(tx["blockTime"]) < end:
                    raise CollectionError("Helius trả giao dịch sai cửa sổ thời gian.")
                replay.add(tx)
            cursor = result.get("paginationToken")
            if not cursor:
                complete, reason = True, "provider_exhausted"
                break
            if cursor in tokens or not result["data"]:
                reason = "cursor_stalled"
                break
            tokens.add(cursor)
        return {"pages": pages, "complete": complete, "stop_reason": reason}

    def balance_at(self, account: str, mint: str, cutoff_end: int, known_sig: str | None,
                   known_balance: int, *, max_walk: int = 20) -> dict[str, Any]:
        """Số dư thật của tài khoản token sau giao dịch thành công cuối có blockTime < cutoff_end và CÓ ghi số dư.

        B1 `getSignaturesForAddress(limit=1000)` (1 credit), đi từ mới → cũ qua các mục ≤ cutoff: gặp `known_sig`
        (lần xuất hiện cuối trong lịch sử mint) thì số dư thật = số dư đã dựng; khác thì `getTransaction`
        (1 credit) và dùng nếu giao dịch có ghi số dư (`balance_in_tx` khác None), không thì lùi tiếp (tối đa
        `max_walk` giao dịch). B2 nếu trang toàn giao dịch sau cutoff hoặc chưa ra kết quả:
        `getTransactionsForAddress` full, desc, lọc blockTime < cutoff_end — trước hết limit 1 (10 credit), chưa
        đủ thì limit `max_walk` (10 credit).
        """
        response = self._call("getSignaturesForAddress", [account, {"limit": 1000}], lambda r: 1, 1)
        entries = signatures_before(response.data.get("result") or [], cutoff_end)
        for walked, entry in enumerate(entries[:max_walk]):
            if entry["signature"] == known_sig:
                return {"onchain": known_balance, "method": "signature_match" if walked == 0 else "signature_match_walk",
                        "signature": entry["signature"], "block_time": int(entry["blockTime"])}
            tx_response = self._call("getTransaction", [entry["signature"], {
                "encoding": "jsonParsed", "maxSupportedTransactionVersion": self.max_tx_version}], lambda r: 1, 1)
            tx = tx_response.data.get("result")
            if tx is None or int(tx["blockTime"]) >= cutoff_end:  # phòng thủ: không dùng giao dịch sau cutoff
                continue
            value = balance_in_tx(tx, account, mint)
            if value is not None:
                return {"onchain": value, "method": "get_transaction" if walked == 0 else "get_transaction_walk",
                        "signature": entry["signature"], "block_time": int(entry["blockTime"])}
        # Trang toàn giao dịch sau cutoff, hoặc chưa tìm được giao dịch có ghi số dư: lọc thời gian phía Helius.
        for limit in (1, max_walk):
            options = self._tfa_options("full", 0, cutoff_end, "desc", limit, None)
            tfa = self._call("getTransactionsForAddress", [account, options],
                             lambda r: self._tfa_credits("full", len(r.data["result"]["data"])), self._tfa_credits("full", limit))
            data = tfa.data["result"]["data"]
            for tx in data:
                if int(tx["blockTime"]) >= cutoff_end:
                    raise CollectionError("Helius trả giao dịch sau cutoff khi đối chiếu số dư.")
                value = balance_in_tx(tx, account, mint)
                if signature_of(tx) == known_sig:
                    if value is not None and value != known_balance:
                        raise CollectionError("Cùng giao dịch nhưng số dư khác: lỗi đọc dữ liệu.")
                    return {"onchain": known_balance, "method": "tfa_match", "signature": known_sig,
                            "block_time": int(tx["blockTime"])}
                if value is not None:
                    return {"onchain": value, "method": "tfa_desc", "signature": signature_of(tx),
                            "block_time": int(tx["blockTime"])}
            if len(data) < limit:
                break
        return {"onchain": None, "method": "not_found", "signature": None, "block_time": None}


def compress_fresh(root: Any, ledger: CreditLedger) -> dict[str, int]:
    """Nén các body thô DO LƯỢT NÀY ghi (đã có metadata SHA-256), không đụng file của tiến trình khác."""
    out = {"compressed": 0, "bytes_before": 0, "bytes_after": 0, "skipped": 0}
    for raw_ref in ledger.fresh_raw_refs:
        path = root / raw_ref
        if not path.exists():
            continue
        status, before, after = compress_body(path)
        if status == "compressed":
            out["compressed"] += 1
            out["bytes_before"] += before
            out["bytes_after"] += after
        else:
            out["skipped"] += 1
    ledger.fresh_raw_refs.clear()
    return out
