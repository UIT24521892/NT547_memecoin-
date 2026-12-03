"""Dự trữ phía quote cho V3/V4 (dự trữ ảo) và PumpSwap (số dư kho): ví dụ tính tay, dữ liệu giả."""
from __future__ import annotations

import math

import pytest

from memecoin.features.reserves import (Q96, concentrated_quote_reserve, concentrated_spot_price,
                                        decode_swap_state, find_log, find_transaction, quote_is_token1,
                                        vault_balance, virtual_quote_from_tx)


def word(value: int) -> str:
    return format(value % 2**256, "064x")


def test_dự_trữ_ảo_trùng_dự_trữ_thật_của_pool_v2() -> None:
    """Pool x·y = k với x = 1.000.000 token0 và y = 0,04 token1 (cùng 18 chữ số): L = √(xy), √P = √(y/x)."""
    x, y = 1_000_000 * 10**18, 4 * 10**16
    liquidity = math.isqrt(x * y)
    sqrt_price = math.isqrt(y * Q96 * Q96 // x)
    assert concentrated_quote_reserve(sqrt_price, liquidity, quote_token1=True, quote_decimals=18) == pytest.approx(0.04, rel=1e-9)
    assert concentrated_quote_reserve(sqrt_price, liquidity, quote_token1=False, quote_decimals=18) == pytest.approx(1_000_000, rel=1e-9)
    # giá token0 theo token1 = y/x = 4e-8
    assert concentrated_spot_price(sqrt_price, quote_token1=True, token_decimals=18, quote_decimals=18) == pytest.approx(4e-8, rel=1e-9)


def test_giá_khi_khác_số_chữ_số_thập_phân() -> None:
    """1 token (18 chữ số) = 2 USDC (6 chữ số); USDC là token0 nên giá raw token1/token0 = 1e18 / 2e6."""
    ratio = 10**18 / (2 * 10**6)
    sqrt_price = int(math.sqrt(ratio) * Q96)
    assert concentrated_spot_price(sqrt_price, quote_token1=False, token_decimals=18, quote_decimals=6) == pytest.approx(2.0, rel=1e-9)


def test_thứ_tự_token0_token1() -> None:
    assert quote_is_token1("0x1000", "0xc02a")                     # WETH có địa chỉ lớn hơn
    assert not quote_is_token1("0x6982", "0x0000000000000000000000000000000000000000")   # ETH gốc của V4 luôn là token0


def test_giải_mã_log_swap_v3_và_v4() -> None:
    v3 = "0x" + word(-5 * 10**18) + word(10**16) + word(123 * Q96) + word(777) + word(-200)
    assert decode_swap_state(v3) == (123 * Q96, 777)
    v4 = v3 + word(3000)                                           # V4 thêm trường phí
    assert decode_swap_state(v4) == (123 * Q96, 777)
    with pytest.raises(ValueError):
        decode_swap_state("0x" + word(1) * 3)


def test_tìm_log_và_giao_dịch_trong_raw() -> None:
    raw = {"result": [{"transactionHash": "0xAB", "logIndex": "0x5", "data": "0x"}]}
    assert find_log(raw, "0xab", 5)["logIndex"] == "0x5"
    with pytest.raises(KeyError):
        find_log(raw, "0xab", 6)
    tx = {"transaction": {"signatures": ["sig1"]}, "meta": {"postTokenBalances": [
        {"owner": "POOL", "mint": "MEME", "uiTokenAmount": {"amount": "2500000", "decimals": 6}},
        {"owner": "POOL", "mint": "So11111111111111111111111111111111111111112", "uiTokenAmount": {"amount": "3000000000", "decimals": 9}},
        {"owner": "TRADER", "mint": "MEME", "uiTokenAmount": {"amount": "1", "decimals": 6}}]}}
    found = find_transaction({"result": {"data": [tx]}}, "sig1")
    assert vault_balance(found, "POOL", "So11111111111111111111111111111111111111112") == pytest.approx(3.0)
    assert vault_balance(found, "POOL", "MEME") == pytest.approx(2.5)
    assert vault_balance(found, "OTHER", "MEME") is None


def pump_tx(q0: float, q1: float, b0: float, b1: float) -> dict:
    def rows(q: float, b: float) -> list[dict]:
        return [{"owner": "POOL", "mint": "SOL", "uiTokenAmount": {"amount": str(round(q * 10**9)), "decimals": 9}},
                {"owner": "POOL", "mint": "MEME", "uiTokenAmount": {"amount": str(round(b * 10**6)), "decimals": 6}}]
    return {"transaction": {"signatures": ["s"]}, "meta": {"preTokenBalances": rows(q0, b0), "postTokenBalances": rows(q1, b1)}}


def test_ước_lượng_dự_trữ_quote_ảo_pumpswap() -> None:
    """Pool có V = 20 SOL ảo, kho thật 10 SOL và 1.000.000 token; bán 200.000 token theo x·y = k với Q + V."""
    v, q0, b0 = 20.0, 10.0, 1_000_000.0
    b1 = b0 + 200_000
    q1 = (q0 + v) * b0 / b1 - v                                    # 5,0 SOL
    assert virtual_quote_from_tx(pump_tx(q0, q1, b0, b1), "POOL", "SOL", "MEME") == pytest.approx(v, rel=1e-6)
    # Pool chuẩn (V = 0): mua thêm 100.000 token
    b2 = b0 - 100_000
    q2 = q0 * b0 / b2
    assert virtual_quote_from_tx(pump_tx(q0, q2, b0, b2), "POOL", "SOL", "MEME") == pytest.approx(0.0, abs=1e-6)
    assert virtual_quote_from_tx(pump_tx(q0, q0, b0, b0), "POOL", "SOL", "MEME") is None   # kho base không đổi
