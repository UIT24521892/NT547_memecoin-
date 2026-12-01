"""Test bộ đọc swap Solana bằng so số dư. Dữ liệu giả lập, chỉ dùng trong tests/."""
from __future__ import annotations

from memecoin.collect.solana_swaps import (USDC, WSOL, decode_swap, verify_row)

MEME, POOL, USER, VAULT_M, VAULT_Q, USER_M, USER_Q = "MEME", "POOL", "USER", "VM", "VQ", "UM", "UQ"
KEYS = [USER, POOL, VAULT_M, VAULT_Q, USER_M, USER_Q]


def bal(idx: int, owner: str, mint: str, amount: int, dec: int = 6) -> dict:
    return {"accountIndex": idx, "owner": owner, "mint": mint,
            "uiTokenAmount": {"amount": str(amount), "decimals": dec}}


def transfer(src: str, dst: str, amount: int) -> dict:
    return {"program": "spl-token", "parsed": {"type": "transfer",
            "info": {"source": src, "destination": dst, "amount": str(amount)}}}


def make_tx(pre: list, post: list, instructions: list | None = None, err=None, keys=KEYS) -> dict:
    return {"blockTime": 1_790_000_000, "meta": {"err": err, "preTokenBalances": pre, "postTokenBalances": post,
            "innerInstructions": [{"instructions": instructions or []}]},
            "transaction": {"signatures": ["SIG1"], "message": {
                "accountKeys": [{"pubkey": k, "signer": k == USER} for k in keys], "instructions": []}}}


def buy_tx(quote: str = WSOL) -> dict:
    """User trả 2 quote (6 số lẻ), nhận 100 meme; kho mất 100 meme, nhận 2 quote."""
    pre = [bal(2, POOL, MEME, 1_000_000_000), bal(3, POOL, quote, 10_000_000),
           bal(4, USER, MEME, 0), bal(5, USER, quote, 5_000_000)]
    post = [bal(2, POOL, MEME, 900_000_000), bal(3, POOL, quote, 12_000_000),
            bal(4, USER, MEME, 100_000_000), bal(5, USER, quote, 3_000_000)]
    return make_tx(pre, post, [transfer(VAULT_M, USER_M, 100_000_000), transfer(USER_Q, VAULT_Q, 2_000_000)])


def test_buy_dương_tính() -> None:
    res = decode_swap(buy_tx(), POOL, MEME)
    assert res.reason == "ok" and res.row
    assert (res.row["side"], res.row["amount_token"], res.row["amount_quote"]) == ("buy", "100", "2")
    assert res.row["trader"] == USER and res.row["trader_status"] == "exact_signer"
    assert res.row["amount_usd"] == "" and res.row["usd_method"] == "not_computed"
    check = verify_row(buy_tx(), res.row, MEME)
    assert check["meme_match"] and check["quote_match"]


def test_sell_dương_tính_và_quote_usdc() -> None:
    tx = make_tx(
        [bal(2, POOL, MEME, 900_000_000), bal(3, POOL, USDC, 12_000_000), bal(4, USER, MEME, 100_000_000)],
        [bal(2, POOL, MEME, 1_000_000_000), bal(3, POOL, USDC, 10_000_000), bal(4, USER, MEME, 0)],
        [transfer(USER_M, VAULT_M, 100_000_000), transfer(VAULT_Q, USER_Q, 2_000_000)])
    res = decode_swap(tx, POOL, MEME)
    assert res.row and res.row["side"] == "sell" and res.row["quote_mint"] == USDC
    assert res.row["amount_token"] == "100" and res.row["amount_quote"] == "2"
    assert verify_row(tx, res.row, MEME) == {"transfer_meme_raw": 100_000_000, "transfer_quote_raw": -2_000_000,
                                             "meme_match": True, "quote_match": True}


def test_aggregator_không_có_ví_khớp_tuyệt_đối_dùng_ví_trả_phí() -> None:
    """Meme đi qua ví trung gian: không ví nào có delta đúng bằng kho -> trader chỉ là giả định."""
    tx = buy_tx()
    tx["meta"]["postTokenBalances"][2] = bal(4, USER, MEME, 60_000_000)
    tx["meta"]["postTokenBalances"].append(bal(1, "ROUTER", MEME, 40_000_000))
    res = decode_swap(tx, POOL, MEME)
    assert res.row and res.row["trader_status"] == "fee_payer_assumed" and res.row["trader"] == USER


def test_giao_dịch_thất_bại_bị_bỏ() -> None:
    assert decode_swap(buy_tx() | {"meta": {**buy_tx()["meta"], "err": {"x": 1}}}, POOL, MEME).reason == "execution_failed"


def test_pool_khác_bị_bỏ() -> None:
    assert decode_swap(buy_tx(), "OTHERPOOL", MEME).reason == "pool_not_in_tx"


def test_không_có_meme_trong_giao_dịch() -> None:
    assert decode_swap(buy_tx(), POOL, "OTHERMEME").reason == "no_token_balance"


def test_tx_tham_chiếu_pool_nhưng_không_đổi_số_dư() -> None:
    tx = buy_tx()
    tx["meta"]["postTokenBalances"] = list(tx["meta"]["preTokenBalances"])
    assert decode_swap(tx, POOL, MEME).reason == "pool_meme_unchanged"


def test_thêm_thanh_khoản_không_phải_swap() -> None:
    tx = make_tx([bal(2, POOL, MEME, 1_000), bal(3, POOL, WSOL, 1_000)],
                 [bal(2, POOL, MEME, 2_000), bal(3, POOL, WSOL, 2_000)])
    assert decode_swap(tx, POOL, MEME).reason == "not_simple_swap"


def test_không_có_chân_quote() -> None:
    tx = make_tx([bal(2, POOL, MEME, 1_000)], [bal(2, POOL, MEME, 900)])
    assert decode_swap(tx, POOL, MEME).reason == "no_quote_leg"


def test_đối_chiếu_lệnh_chuyển_phát_hiện_lệch() -> None:
    tx = buy_tx()
    tx["meta"]["innerInstructions"] = [{"instructions": [transfer(VAULT_M, USER_M, 99_000_000)]}]
    res = decode_swap(tx, POOL, MEME)
    assert res.row and not verify_row(tx, res.row, MEME)["meme_match"]


def test_quote_lạ_khi_kho_thuộc_chính_pool() -> None:
    """Pool ghép meme với token khác WSOL/USDC (kho dưới owner = pool): vẫn đọc được, ghi đúng mint quote."""
    tx = buy_tx(quote="STOCKX")
    res = decode_swap(tx, POOL, MEME)
    assert res.row and res.row["quote_mint"] == "STOCKX"
    assert (res.row["side"], res.row["amount_token"], res.row["amount_quote"]) == ("buy", "100", "2")
    check = verify_row(tx, res.row, MEME)
    assert check["meme_match"] and check["quote_match"]


def test_quote_lạ_không_đoán_khi_có_hai_mint_lạ() -> None:
    """Hai mint lạ cùng đổi số dư dưới pool: không biết cái nào là quote -> bỏ, không đoán."""
    tx = buy_tx(quote="STOCKX")
    tx["meta"]["preTokenBalances"].append(bal(1, POOL, "OTHERY", 5))
    tx["meta"]["postTokenBalances"].append(bal(1, POOL, "OTHERY", 9))
    assert decode_swap(tx, POOL, MEME).reason == "no_quote_leg"


def test_quote_lạ_không_suy_cho_kho_dùng_authority_chung() -> None:
    """Kho thuộc authority chung (kiểu Raydium): quote lạ có thể là của pool khác -> giữ `no_quote_leg`."""
    pre = [bal(2, "AUTH", MEME, 1_000_000_000), bal(3, "AUTH", "STOCKX", 10_000_000), bal(4, USER, MEME, 0)]
    post = [bal(2, "AUTH", MEME, 900_000_000), bal(3, "AUTH", "STOCKX", 12_000_000), bal(4, USER, MEME, 100_000_000)]
    assert decode_swap(make_tx(pre, post), POOL, MEME).reason == "no_quote_leg"
