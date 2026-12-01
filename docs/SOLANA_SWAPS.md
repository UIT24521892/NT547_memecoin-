# Đọc swap Solana bằng so số dư (chuẩn bị cổng 22/11)

Viết 2026-11-19 [claude]. Module: `src/memecoin/collect/solana_swaps.py`; test: `tests/test_solana_swaps.py`.

- **Cách đọc:** kho của pool đổi bao nhiêu meme/quote giữa `preTokenBalances` và `postTokenBalances` thì đó là lượng swap; kho mất meme = mua. Quote nhận WSOL hoặc USDC. Trader = ví ký có delta meme khớp tuyệt đối; nếu không có (aggregator) thì ví trả phí và ghi `trader_status=fee_payer_assumed` (giả định, không phải bằng chứng). `amount_usd` để trống (`usd_method=not_computed`).
- **Lý do bỏ tx:** `execution_failed`, `pool_not_in_tx`, `no_token_balance`, `pool_meme_unchanged`, `not_simple_swap` (thêm/rút thanh khoản), `no_quote_leg`.
- **Nguồn đối chiếu độc lập** (`scripts/solana_swap_gate_2211.py` -> `validation/solana_swap_gate_2211.csv`): (1) tổng lệnh SPL transfer vào/ra kho trong cùng tx; (2) endpoint trades GeckoTerminal (chỉ giao dịch gần đây); (3) bộ đọc Raydium riêng cho 8 tx HEGE. Cột `manual_check`, `annotator`, `note` để trống cho sinh viên.
- **Thu swap mẫu:** `scripts/collect_solana_swaps.py` (cửa sổ 7 ngày lịch gồm ngày cutoff, trần 10.000 tx/token, lấy phần ĐẦU cửa sổ khi vượt trần). Đầu ra `data/interim/solana_swaps/<pool>.csv` + `manifest.csv`; chạy lại dùng cache.
- **Hạn chế đã thấy:** (a) ~24% tx tham chiếu pool nhưng không đổi số dư kho (`pool_meme_unchanged`, nhiều tx kiểu bot) nên số tx trần 10.000 không bằng số swap; (b) pool Raydium dùng authority chung nên kho chọn theo "ví giữ nhiều meme nhất", có thể sai nếu một tx đi qua 2 pool cùng mint; (c) PumpSwap có phí quote tách khỏi kho nên `amount_quote` là lượng qua kho, không gồm phí; (d) chỉ có mẫu PumpSwap + Raydium, chưa thử Meteora/Orca.
