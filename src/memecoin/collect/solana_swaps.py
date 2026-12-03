"""Đọc swap Solana bằng cách so số dư token trước/sau giao dịch (không phụ thuộc từng sàn).

Làm gì: từ một giao dịch Helius đầy đủ (jsonParsed) suy ra "ví nào mua/bán bao nhiêu meme" ở một pool.
Vì sao: mỗi sàn (Raydium, PumpSwap, Meteora...) mã hoá lệnh swap khác nhau, nhưng mọi sàn đều phải
chuyển token vào/ra kho (vault) của pool, và việc đó luôn hiện ở `preTokenBalances`/`postTokenBalances`.

Quy tắc (PLAN Mục 6 "Cách đọc swap Solana"):
1. Kho của pool = chủ ví (owner) giữ nhiều meme nhất trong giao dịch; nếu `pool_address` chính là owner
   của kho meme (PumpSwap) thì dùng thẳng nó.
2. Kho mất meme => người dùng MUA; kho nhận meme => người dùng BÁN. Lượng = thay đổi của kho.
3. Trader = ví KÝ có thay đổi meme ròng đúng bằng phần pool đổi; không có thì lấy ví bất kỳ khớp tuyệt đối;
   không có nữa thì lấy ví trả phí (đánh dấu `fee_payer_assumed`, KHÔNG phải bằng chứng).
4. Giao dịch không phải swap đơn của pool này thì bỏ và ghi lý do (xem `SKIP_REASONS`).
5. Chân quote: ưu tiên WSOL/USDC. Nếu kho thuộc CHÍNH pool (PumpSwap) mà không có WSOL/USDC thì quote là
   mint duy nhất còn lại có số dư kho thay đổi (pool ghép meme với token khác, phát hiện 2026-11-30 khi đối
   chiếu GeckoTerminal). Kho dùng authority chung (Raydium) thì KHÔNG suy quote lạ, vì authority đó giữ kho
   của nhiều pool và một giao dịch nhiều chặng sẽ gây nhầm.

Sửa 2026-12-02 (sau kiểm tay 3 giao dịch lệch ví với GeckoTerminal và kiểm nhóm C):
6. Kho của pool chỉ lấy các tài khoản token nằm trong LỆNH có `pool_address` (lệnh chưa parse có ít tài khoản
   nhất chứa pool). Lý do: authority Raydium giữ kho của nhiều pool; ở giao dịch nhiều chặng, cộng theo owner
   sẽ gộp chân quote của pool khác. Không tìm được lệnh như vậy thì giữ cách cộng theo owner cũ.
7. Ví khớp lượng mà là địa chỉ PDA (nằm ngoài đường cong ed25519, không thể ký) thì KHÔNG phải người giao dịch:
   đó là authority/kho của pool khác mà bot đi qua (ví dụ Meteora Pool Authority `HLnpSz9h…` trong vòng
   arbitrage). Khi đó lấy ví trả phí và ghi `route_signer_assumed`.

Lượng dùng số nguyên raw rồi đổi sang chuỗi thập phân, không qua float. `amount_usd` luôn để trống
(chưa có giá quy đổi theo thời điểm; sẽ điền khi ghép với OHLCV) và `usd_method` ghi `not_computed`.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

WSOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
DEFAULT_QUOTES: tuple[str, ...] = (WSOL, USDC)

SKIP_REASONS = ("execution_failed", "pool_not_in_tx", "no_token_balance", "pool_meme_unchanged",
                "not_simple_swap", "no_quote_leg")

FIELDS = ["chain", "pool_address", "tx_hash", "block_time", "trader", "side", "amount_token", "amount_quote",
          "amount_usd", "usd_method", "quote_mint", "trader_status", "amount_token_raw", "amount_quote_raw",
          "pool_owner", "source", "collected_at", "raw_ref"]


@dataclass(frozen=True)
class DecodeResult:
    """Kết quả giải mã một giao dịch: `row` là None khi bị bỏ, `reason` nói vì sao ("ok" nếu giữ)."""
    row: dict[str, Any] | None
    reason: str


def account_keys(tx: dict[str, Any]) -> list[str]:
    """Danh sách địa chỉ theo thứ tự accountIndex (gồm địa chỉ nạp từ lookup table)."""
    keys = tx["transaction"]["message"]["accountKeys"]
    out = [k["pubkey"] if isinstance(k, dict) else k for k in keys]
    loaded = tx["meta"].get("loadedAddresses") or {}
    return out + list(loaded.get("writable", [])) + list(loaded.get("readonly", []))


def signers(tx: dict[str, Any]) -> list[str]:
    """Các ví ký giao dịch; phần tử đầu là ví trả phí. Chỉ có khi encoding jsonParsed."""
    keys = tx["transaction"]["message"]["accountKeys"]
    return [k["pubkey"] for k in keys if isinstance(k, dict) and k.get("signer")]


def _rows(tx: dict[str, Any], mint: str, kind: str) -> dict[int, tuple[str, int, int]]:
    """Theo accountIndex: (owner, amount raw, decimals) của mint, từ `preTokenBalances` hoặc `postTokenBalances`."""
    out: dict[int, tuple[str, int, int]] = {}
    for row in tx["meta"].get(kind) or []:
        if row["mint"] == mint:
            out[row["accountIndex"]] = (row.get("owner") or "", int(row["uiTokenAmount"]["amount"]),
                                        int(row["uiTokenAmount"]["decimals"]))
    return out


def token_deltas(tx: dict[str, Any], mint: str) -> tuple[dict[str, int], dict[str, int], int]:
    """(thay đổi ròng theo owner, số dư trước+sau theo owner, decimals). Tài khoản mở rồi đóng ngay không tính."""
    before, after = _rows(tx, mint, "preTokenBalances"), _rows(tx, mint, "postTokenBalances")
    delta: dict[str, int] = defaultdict(int)
    held: dict[str, int] = defaultdict(int)
    decimals = 0
    for idx in set(before) | set(after):
        owner, _, dec = after.get(idx) or before[idx]
        decimals = dec
        pre, post = before.get(idx, ("", 0, 0))[1], after.get(idx, ("", 0, 0))[1]
        delta[owner] += post - pre
        held[owner] += pre + post
    return dict(delta), dict(held), decimals


def ui(raw: int, decimals: int) -> str:
    """Đổi số nguyên raw sang chuỗi thập phân, không qua float."""
    return format(Decimal(raw).scaleb(-decimals).normalize(), "f") if raw else "0"


def decode_swap(tx: dict[str, Any], pool_address: str, token_mint: str,
                quote_mints: tuple[str, ...] = DEFAULT_QUOTES, *, source: str = "helius",
                collected_at: str = "", raw_ref: str = "") -> DecodeResult:
    """Suy ra một dòng swap của `pool_address` từ chênh lệch số dư; không ném lỗi với dữ liệu lạ."""
    if tx["meta"].get("err") is not None:
        return DecodeResult(None, "execution_failed")
    if pool_address not in account_keys(tx):
        return DecodeResult(None, "pool_not_in_tx")
    meme_delta, meme_held, meme_dec = token_deltas(tx, token_mint)
    if not meme_held:
        return DecodeResult(None, "no_token_balance")

    # PumpSwap: kho nằm dưới owner = địa chỉ pool. Raydium: owner là authority chung -> lấy ví giữ nhiều nhất.
    pool_owner = pool_address if pool_address in meme_delta else max(meme_held, key=lambda o: meme_held[o])
    # Quy tắc 6: chỉ các kho của pool_owner nằm trong lệnh có pool_address (None = không xác định được).
    vaults = _scoped_vaults(tx, pool_address, pool_owner, token_mint)
    pool_meme = meme_delta.get(pool_owner, 0) if vaults is None else _indices_delta(tx, token_mint, vaults)
    if pool_meme == 0:
        return DecodeResult(None, "pool_meme_unchanged")

    quote_mint, pool_quote, quote_dec = "", 0, 0
    for candidate in quote_mints:
        q_delta, _, dec = token_deltas(tx, candidate)
        change = q_delta.get(pool_owner, 0) if vaults is None else _indices_delta(tx, candidate, vaults)
        if change:
            quote_mint, pool_quote, quote_dec = candidate, change, dec
            break
    if not quote_mint and pool_owner == pool_address:
        quote_mint, pool_quote, quote_dec = _other_pool_mint(tx, pool_owner, token_mint, quote_mints)
    if not quote_mint:
        return DecodeResult(None, "no_quote_leg")
    if (pool_meme > 0) == (pool_quote > 0):
        # Kho nhận cả hai hoặc mất cả hai: thêm/rút thanh khoản, không phải swap.
        return DecodeResult(None, "not_simple_swap")

    side = "buy" if pool_meme < 0 else "sell"
    trader, status = _find_trader(tx, meme_delta, pool_owner, pool_meme)
    row = {"chain": "solana", "pool_address": pool_address, "tx_hash": tx["transaction"]["signatures"][0],
           "block_time": tx.get("blockTime"), "trader": trader, "side": side,
           "amount_token": ui(abs(pool_meme), meme_dec), "amount_quote": ui(abs(pool_quote), quote_dec),
           "amount_usd": "", "usd_method": "not_computed", "quote_mint": quote_mint, "trader_status": status,
           "amount_token_raw": str(abs(pool_meme)), "amount_quote_raw": str(abs(pool_quote)),
           "pool_owner": pool_owner, "source": source, "collected_at": collected_at, "raw_ref": raw_ref}
    return DecodeResult(row, "ok")


def _other_pool_mint(tx: dict[str, Any], pool_owner: str, token_mint: str,
                     known: tuple[str, ...]) -> tuple[str, int, int]:
    """Quote không phải WSOL/USDC: mint DUY NHẤT (khác meme) có số dư dưới `pool_owner` thay đổi.
    Không có hoặc có nhiều hơn một thì trả rỗng (không đoán)."""
    mints = {row["mint"] for kind in ("preTokenBalances", "postTokenBalances")
             for row in tx["meta"].get(kind) or [] if row.get("owner") == pool_owner}
    found = []
    for mint in sorted(mints - {token_mint, *known}):
        delta, _, dec = token_deltas(tx, mint)
        if delta.get(pool_owner, 0):
            found.append((mint, delta[pool_owner], dec))
    return found[0] if len(found) == 1 else ("", 0, 0)


def _find_trader(tx: dict[str, Any], meme_delta: dict[str, int], pool_owner: str, pool_meme: int) -> tuple[str, str]:
    """Trader theo thứ tự tin cậy giảm dần; xem docstring module. Không có bằng chứng thì nói rõ."""
    exact = [o for o, d in meme_delta.items() if o != pool_owner and d == -pool_meme]
    signed = set(signers(tx))
    exact_signed = [o for o in exact if o in signed]
    if len(exact_signed) == 1:
        return exact_signed[0], "exact_signer"
    # Quy tắc 7: PDA không thể ký nên không phải người giao dịch (authority/kho của pool khác trên đường đi).
    exact_wallets = [o for o in exact if is_on_curve(o)]
    payer = signers(tx)[:1]
    if len(exact_wallets) == 1:
        return exact_wallets[0], "exact_not_signer"
    if exact and not exact_wallets and payer:
        return payer[0], "route_signer_assumed"
    if payer:
        # Aggregator/ví trung gian: meme đi qua nhiều ví nên không có ví khớp tuyệt đối.
        return payer[0], "fee_payer_assumed"
    return "", "unclear"


def _instruction_accounts(tx: dict[str, Any]) -> list[list[str]]:
    """Danh sách tài khoản của mọi lệnh CHƯA parse (lệnh ngoài + lệnh trong). Lệnh đã parse (spl-token,
    system) không có trường `accounts` nên bị bỏ qua."""
    out: list[list[str]] = []
    instructions = list(tx["transaction"]["message"]["instructions"])
    for inner in tx["meta"].get("innerInstructions") or []:
        instructions.extend(inner["instructions"])
    for ins in instructions:
        accounts = ins.get("accounts")
        if isinstance(accounts, list):
            out.append([a["pubkey"] if isinstance(a, dict) else a for a in accounts])
    return out


def _scoped_vaults(tx: dict[str, Any], pool_address: str, pool_owner: str, token_mint: str) -> set[int] | None:
    """accountIndex các kho của `pool_owner` nằm trong lệnh có ít tài khoản nhất chứa `pool_address`.
    Trả None nếu không có lệnh nào như vậy hoặc lệnh đó không chứa kho meme (giữ cách cũ, không đoán)."""
    candidates = [acc for acc in _instruction_accounts(tx) if pool_address in acc]
    if not candidates:
        return None
    scope = set(min(candidates, key=len))
    keys = account_keys(tx)
    vaults, has_meme = set(), False
    for kind in ("preTokenBalances", "postTokenBalances"):
        for row in tx["meta"].get(kind) or []:
            idx = row["accountIndex"]
            if row.get("owner") == pool_owner and idx < len(keys) and keys[idx] in scope:
                vaults.add(idx)
                has_meme = has_meme or row["mint"] == token_mint
    return vaults if has_meme else None


def _indices_delta(tx: dict[str, Any], mint: str, indices: set[int]) -> int:
    """Tổng thay đổi raw của `mint` trên các tài khoản `indices`."""
    before, after = _rows(tx, mint, "preTokenBalances"), _rows(tx, mint, "postTokenBalances")
    return sum(after.get(i, ("", 0, 0))[1] - before.get(i, ("", 0, 0))[1] for i in indices & (set(before) | set(after)))


_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_P = 2 ** 255 - 19
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_SQRT_M1 = pow(2, (_P - 1) // 4, _P)


def _b58decode(text: str) -> bytes:
    """Giải mã base58 (bảng chữ của Bitcoin/Solana)."""
    n = 0
    for ch in text:
        n = n * 58 + _B58.index(ch)
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\x00" * (len(text) - len(text.lstrip("1"))) + body


def is_on_curve(address: str) -> bool:
    """Địa chỉ có phải điểm trên đường cong ed25519 không (ví thường: có; PDA do chương trình quản lý: không).
    Cùng phép kiểm với `Pubkey::is_on_curve` của Solana: giải nén điểm Edwards từ 32 byte."""
    try:
        raw = _b58decode(address)
    except ValueError:
        return False
    if len(raw) != 32:
        return False
    y = int.from_bytes(raw, "little") & ((1 << 255) - 1)
    if y >= _P:
        return False
    u, v = (y * y - 1) % _P, (_D * y * y + 1) % _P
    x2 = u * pow(v, _P - 2, _P) % _P
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P == 0:
        return True
    return (x * _SQRT_M1 * x * _SQRT_M1 - x2) % _P == 0


def pool_vault_flows(tx: dict[str, Any], pool_owner: str, token_mint: str, quote_mint: str) -> tuple[int, int]:
    """Nguồn độc lập với số dư: tổng lượng chuyển ròng VÀO kho pool tính từ lệnh SPL `transfer`/`transferChecked`
    (lệnh ngoài + lệnh trong), trả (meme, quote) raw. Âm = kho mất token. Bỏ qua lệnh không parse được."""
    keys = account_keys(tx)
    vault_mint: dict[str, str] = {}
    for kind in ("preTokenBalances", "postTokenBalances"):
        for row in tx["meta"].get(kind) or []:
            if row.get("owner") == pool_owner and row["mint"] in (token_mint, quote_mint):
                vault_mint[keys[row["accountIndex"]]] = row["mint"]
    instructions = list(tx["transaction"]["message"]["instructions"])
    for inner in tx["meta"].get("innerInstructions") or []:
        instructions.extend(inner["instructions"])
    flows = {token_mint: 0, quote_mint: 0}
    for ins in instructions:
        parsed = ins.get("parsed")
        if not isinstance(parsed, dict) or parsed.get("type") not in {"transfer", "transferChecked"}:
            continue
        if ins.get("program") not in {"spl-token", "spl-token-2022"}:
            continue   # system `transfer` chuyển lamports, không phải token
        info = parsed["info"]
        amount = int(info["amount"]) if "amount" in info else int(info["tokenAmount"]["amount"])
        if info.get("destination") in vault_mint:
            flows[vault_mint[info["destination"]]] += amount
        if info.get("source") in vault_mint:
            flows[vault_mint[info["source"]]] -= amount
    return flows[token_mint], flows[quote_mint]


def verify_row(tx: dict[str, Any], row: dict[str, Any], token_mint: str) -> dict[str, Any]:
    """Đối chiếu một dòng đã giải mã với tổng lệnh chuyển token vào/ra kho (nguồn độc lập về mặt cơ chế)."""
    meme_in, quote_in = pool_vault_flows(tx, row["pool_owner"], token_mint, row["quote_mint"])
    sign = -1 if row["side"] == "buy" else 1          # buy: kho mất meme, nhận quote
    expect_meme, expect_quote = sign * int(row["amount_token_raw"]), -sign * int(row["amount_quote_raw"])
    return {"transfer_meme_raw": meme_in, "transfer_quote_raw": quote_in,
            "meme_match": meme_in == expect_meme, "quote_match": quote_in == expect_quote}
