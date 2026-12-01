"""Công thức AMM tích hằng số (constant product, x·y = k) kiểu Uniswap V2.

Quy ước: pool có `reserve_quote` (x, đồng định giá như ETH/SOL/USD) và
`reserve_token` (y, token meme). Giá tức thời = x / y (quote cho mỗi token).
Chỉ đúng cho pool kiểu V2 (thanh khoản phủ mọi mức giá); pool V3/V4 có thanh
khoản tập trung nên các công thức này không áp dụng trực tiếp.
"""
from __future__ import annotations


def _check_pool(reserve_quote: float, reserve_token: float, fee: float = 0.0) -> None:
    """Kiểm tra đầu vào hợp lệ; ném ValueError nếu sai."""
    if reserve_quote <= 0 or reserve_token <= 0:
        raise ValueError("reserve phải > 0")
    if not 0.0 <= fee < 1.0:
        raise ValueError("fee phải nằm trong [0, 1)")


def spot_price(reserve_quote: float, reserve_token: float) -> float:
    """Giá tức thời của 1 token tính bằng quote: x / y."""
    _check_pool(reserve_quote, reserve_token)
    return reserve_quote / reserve_token


def quote_in_for_token_out(reserve_quote: float, reserve_token: float,
                           token_out: float, fee: float = 0.0) -> float:
    """Lượng quote phải bỏ vào để nhận đúng `token_out` token (phải < reserve_token)."""
    _check_pool(reserve_quote, reserve_token, fee)
    if token_out <= 0:
        raise ValueError("token_out phải > 0")
    if token_out >= reserve_token:
        raise ValueError("token_out phải nhỏ hơn reserve_token")
    return reserve_quote * token_out / ((reserve_token - token_out) * (1.0 - fee))


def token_out_for_quote_in(reserve_quote: float, reserve_token: float,
                           quote_in: float, fee: float = 0.0) -> float:
    """Lượng token nhận được khi bỏ `quote_in` quote vào (phí tính trên đầu vào)."""
    _check_pool(reserve_quote, reserve_token, fee)
    if quote_in <= 0:
        raise ValueError("quote_in phải > 0")
    effective = quote_in * (1.0 - fee)
    return reserve_token * effective / (reserve_quote + effective)


def price_after_buy(reserve_quote: float, reserve_token: float,
                    quote_in: float, fee: float = 0.0) -> float:
    """Giá tức thời sau khi mua bằng `quote_in` (reserve mới gồm cả phần phí)."""
    out = token_out_for_quote_in(reserve_quote, reserve_token, quote_in, fee)
    return (reserve_quote + quote_in) / (reserve_token - out)


def price_change_for_quote_in(reserve_quote: float, reserve_token: float,
                              quote_in: float, fee: float = 0.0) -> float:
    """Tỷ lệ tăng giá tức thời sau lệnh mua (0,5 = +50%); đây là price impact kiểu paper."""
    before = spot_price(reserve_quote, reserve_token)
    return price_after_buy(reserve_quote, reserve_token, quote_in, fee) / before - 1.0


def price_change_for_token_out(reserve_quote: float, reserve_token: float,
                               token_out: float, fee: float = 0.0) -> float:
    """Như trên nhưng đầu vào là lượng token muốn mua (ví dụ paper: mua 50/100 MEME)."""
    dx = quote_in_for_token_out(reserve_quote, reserve_token, token_out, fee)
    return price_change_for_quote_in(reserve_quote, reserve_token, dx, fee)


def execution_price_impact(reserve_quote: float, reserve_token: float,
                           quote_in: float, fee: float = 0.0) -> float:
    """Trượt giá thực hiện: giá trung bình mua được so với giá tức thời trước lệnh, trừ 1."""
    out = token_out_for_quote_in(reserve_quote, reserve_token, quote_in, fee)
    return (quote_in / out) / spot_price(reserve_quote, reserve_token) - 1.0
