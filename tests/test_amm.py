"""Test công thức AMM tích hằng số."""
import pytest

from memecoin.amm import constant_product as cp


def test_paper_example_buy_50_of_100_meme_gives_plus_300_percent():
    # Paper §5.3: pool 0,01 ETH / 100 MEME, mua 50 MEME, bỏ qua phí.
    assert cp.quote_in_for_token_out(0.01, 100, 50) == pytest.approx(0.01)
    assert cp.price_change_for_token_out(0.01, 100, 50) == pytest.approx(3.0)


def test_buy_by_quote_matches_token_out_path():
    assert cp.token_out_for_quote_in(0.01, 100, 0.01) == pytest.approx(50)
    assert cp.price_change_for_quote_in(0.01, 100, 0.01) == pytest.approx(3.0)
    assert cp.price_after_buy(0.01, 100, 0.01) == pytest.approx(0.0004)


def test_tiny_buy_in_deep_pool_has_near_zero_impact():
    assert cp.price_change_for_quote_in(1e6, 1e9, 100) < 1e-3
    assert cp.execution_price_impact(1e6, 1e9, 100) < 1e-3


def test_fee_reduces_output_and_price_move():
    no_fee = cp.token_out_for_quote_in(10, 1000, 5)
    fee = cp.token_out_for_quote_in(10, 1000, 5, fee=0.003)
    assert fee < no_fee
    assert cp.price_change_for_quote_in(10, 1000, 5, 0.003) < cp.price_change_for_quote_in(10, 1000, 5)


def test_constant_product_kept_without_fee():
    out = cp.token_out_for_quote_in(7, 300, 3)
    assert (7 + 3) * (300 - out) == pytest.approx(7 * 300)


def test_spot_price():
    assert cp.spot_price(0.01, 100) == pytest.approx(0.0001)


@pytest.mark.parametrize("args", [(0, 100, 1), (1, -5, 1), (1, 100, 0), (1, 100, -1)])
def test_invalid_inputs_raise(args):
    with pytest.raises(ValueError):
        cp.token_out_for_quote_in(*args)


def test_cannot_buy_whole_reserve_and_bad_fee():
    with pytest.raises(ValueError):
        cp.quote_in_for_token_out(1, 100, 100)
    with pytest.raises(ValueError):
        cp.token_out_for_quote_in(1, 100, 1, fee=1.0)


def test_fee_exact_values_uniswap_v2_style():
    # Reserve 1000/1000, bỏ vào 10 quote, phí 0,3% đánh trên đầu vào: out = 1000·9,97/(1000+9,97)
    out = cp.token_out_for_quote_in(1000, 1000, 10, fee=0.003)
    assert out == pytest.approx(9.871580343970614, rel=1e-12)
    # reserve mới gồm cả phần phí: quote = 1010, token = 1000 - out
    new_price = cp.price_after_buy(1000, 1000, 10, fee=0.003)
    assert new_price == pytest.approx(1010 / (1000 - out), rel=1e-12)
    assert new_price == pytest.approx(1.0200697, rel=1e-6)
    # tích reserve tăng nhờ phí
    assert 1010 * (1000 - out) > 1000 * 1000
    # đường ngược: cần đúng 10 quote để nhận `out` token
    assert cp.quote_in_for_token_out(1000, 1000, out, fee=0.003) == pytest.approx(10.0, rel=1e-12)
