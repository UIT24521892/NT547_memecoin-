"""Dự trữ phía quote của pool tại một thời điểm, cho 3 loại pool: V2, V3/V4 (thanh khoản tập trung), PumpSwap.

Module làm gì: đổi dữ liệu đã thu (log `Sync` của V2, log `Swap` của V3/V4, giao dịch Solana) thành một con
số chung là "dự trữ phía quote" (đơn vị quote nguyên, ví dụ 3,2 WETH). Vì sao cần: feature thanh khoản
(độ sâu USD, price impact lệnh 100 USD, mức đổi dự trữ) chỉ cần con số này; trước 01/12 chỉ pool V2 có.

- V2: dự trữ thật trong log `Sync`.
- V3/V4: dự trữ ảo trong khoảng giá hiện tại, x = L/√P (token0) và y = L·√P (token1), với √P = sqrtPriceX96 / 2^96
  và L = `liquidity`, đọc từ log `Swap` (trạng thái SAU swap). Với pool V2, L·√P đúng bằng dự trữ thật, nên
  hai cách so được với nhau. Chỉ đúng cho lệnh không vượt khỏi khoảng giá hiện tại.
- PumpSwap: AMM tích hằng số. Theo pump-public-docs `PUMP_SWAP_README.md` (đọc 2026-12-01), dự trữ base = số dư
  kho base, dự trữ quote hiệu dụng = số dư kho quote + `virtual_quote_reserves`; tài liệu ghi trường này "is 0 on
  all pools today". Dữ liệu 06–08/2026 cho thấy có pool KHÁC 0 (ví dụ một pool: tích hai kho giảm 15–25% sau mỗi
  lệnh bán, giải ngược 3 giao dịch đều ra cùng ≈ 17,58 SOL). Vì vậy `virtual_quote_from_tx` ước lượng phần ảo từ
  số dư trước/sau của từng swap: (Q1 + V)·B1 = (Q0 + V)·B0 ⇒ V = (Q1·B1 − Q0·B0) / (B0 − B1).
"""
from __future__ import annotations

from typing import Any

import pandas as pd

Q96 = 2**96


def v2_quote_reserves(events: pd.DataFrame, token_address: str, quote_decimals: int) -> pd.DataFrame:
    """Chuỗi dự trữ quote theo log `Sync` của pool V2: cột `block_ts`, `seq`, `reserve_quote`."""
    sync = events[events["type"] == "sync"]
    if sync.empty:
        return pd.DataFrame(columns=["block_ts", "seq", "reserve_quote"])
    token_is_token0 = str(sync["token0_address"].iloc[0]).lower() == token_address.lower()
    column = "reserve1_raw" if token_is_token0 else "reserve0_raw"
    return pd.DataFrame({"block_ts": pd.to_numeric(sync["block_ts"]).to_numpy(),
                         "seq": pd.to_numeric(sync["event_index"]).to_numpy(),
                         "reserve_quote": [int(v) / 10**quote_decimals for v in sync[column]]})


def quote_is_token1(token_address: str, quote_address: str) -> bool:
    """Uniswap V3/V4 xếp token0 < token1 theo địa chỉ (ETH gốc của V4 là địa chỉ 0 nên luôn là token0)."""
    return int(quote_address, 16) > int(token_address, 16)


def decode_swap_state(data_hex: str) -> tuple[int, int]:
    """(sqrtPriceX96, liquidity) từ phần `data` của log `Swap` V3 hoặc V4 (từ thứ 3 và thứ 4, mỗi từ 32 byte)."""
    data = data_hex[2:] if data_hex.startswith("0x") else data_hex
    words = [data[i:i + 64] for i in range(0, len(data), 64)]
    if len(words) < 5:
        raise ValueError("log Swap không đủ trường")
    return int(words[2], 16), int(words[3], 16)


def concentrated_quote_reserve(sqrt_price_x96: int, liquidity: int, *, quote_token1: bool, quote_decimals: int) -> float:
    """Dự trữ ảo phía quote (đơn vị nguyên): L·√P nếu quote là token1, L/√P nếu quote là token0."""
    if sqrt_price_x96 <= 0:
        raise ValueError("sqrtPriceX96 phải > 0")
    raw = liquidity * sqrt_price_x96 / Q96 if quote_token1 else liquidity * Q96 / sqrt_price_x96
    return raw / 10**quote_decimals


def concentrated_spot_price(sqrt_price_x96: int, *, quote_token1: bool, token_decimals: int, quote_decimals: int) -> float:
    """Giá tức thời (quote trên 1 token, đơn vị nguyên) từ sqrtPriceX96; dùng để tự kiểm hướng token0/token1."""
    ratio = (sqrt_price_x96 / Q96) ** 2  # token1 raw trên 1 token0 raw
    raw_price = ratio if quote_token1 else 1 / ratio
    return raw_price * 10 ** (token_decimals - quote_decimals)


def find_log(raw: Any, tx_hash: str, event_index: int) -> dict[str, Any]:
    """Tìm log theo (tx, logIndex) trong một phản hồi `getLogs` đã lưu."""
    logs = raw.get("result", raw) if isinstance(raw, dict) else raw
    for log in logs:
        if log.get("transactionHash", "").lower() == tx_hash.lower() and int(str(log.get("logIndex")), 0) == int(event_index):
            return log
    raise KeyError(f"không thấy log {tx_hash}#{event_index} trong raw")


def find_transaction(raw: Any, signature: str) -> dict[str, Any]:
    """Tìm giao dịch theo chữ ký trong một phản hồi `getTransactionsForAddress` đã lưu."""
    result = raw.get("result", raw)
    for tx in result.get("data", []) if isinstance(result, dict) else result:
        if tx["transaction"]["signatures"][0] == signature:
            return tx
    raise KeyError(f"không thấy giao dịch {signature} trong raw")


def vault_balance(tx: dict[str, Any], pool_owner: str, mint: str, kind: str = "postTokenBalances") -> float | None:
    """Số dư (đơn vị nguyên) của kho thuộc `pool_owner` giữ `mint`, SAU (mặc định) hoặc TRƯỚC giao dịch
    (`kind="preTokenBalances"`); không có thì None."""
    for row in tx["meta"].get(kind) or []:
        if row.get("owner") == pool_owner and row.get("mint") == mint:
            amount = row["uiTokenAmount"]
            return int(amount["amount"]) / 10 ** int(amount["decimals"])
    return None


def virtual_quote_from_tx(tx: dict[str, Any], pool_owner: str, quote_mint: str, base_mint: str) -> float | None:
    """Ước lượng dự trữ quote ảo V của pool PumpSwap từ số dư hai kho trước/sau MỘT swap (giả định x·y = k).

    Bỏ qua phí (20–25 bps theo docs) nên mỗi ước lượng lệch cỡ vài phần nghìn dự trữ; nơi gọi lấy trung vị trên
    nhiều swap. Trả None khi kho base không đổi (không suy được).
    """
    q0, q1 = (vault_balance(tx, pool_owner, quote_mint, kind) for kind in ("preTokenBalances", "postTokenBalances"))
    b0, b1 = (vault_balance(tx, pool_owner, base_mint, kind) for kind in ("preTokenBalances", "postTokenBalances"))
    if None in (q0, q1, b0, b1) or b0 == b1:
        return None
    return (q1 * b1 - q0 * b0) / (b0 - b1)
