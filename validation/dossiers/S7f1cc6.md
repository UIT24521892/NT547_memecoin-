# Hồ sơ S7f1cc6

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `CmFLTZfo9u7eCrD1Z7rcpPrShDq7XeAhA7EPmBgVpump`
- Pool: `EoFEaHTjkmeHqfE8aBjozsYa3crJFjhN4TbkyqRbaDnL`
- Cutoff của token: 2026-06-21 (hết ngày UTC); ngày/khung cần xem: 2026-06-21 (cửa sổ 2026-06-15 .. trước 2026-06-22)
- Dữ kiện ban đầu: Cutoff 2026-06-21; cửa sổ của ca 2026-06-15 đến 2026-06-21; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +645.1%; swap đã thu trong cửa sổ: 10577 log (10577 giao dịch duy nhất), 1577 ví duy nhất, tỷ lệ log mua 0.54

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-14 | 2.815e-05 | 7.064e-05 | 6.728e-06 | 1.122e-05 | n/a | 303,736 | n/a |  |
| 2026-06-15 | 1.122e-05 | 1.949e-05 | 3.424e-06 | 4.026e-06 | -64.1% | 52,997 | -82.6% |  |
| 2026-06-16 | 4.026e-06 | 3.987e-05 | 3.411e-06 | 3.072e-05 | +663.1% | 95,802 | +80.8% |  |
| 2026-06-17 | 3.072e-05 | 5.924e-05 | 2.245e-05 | 3.623e-05 | +17.9% | 105,594 | +10.2% |  |
| 2026-06-18 | 3.623e-05 | 5.979e-05 | 1.928e-05 | 2.023e-05 | -44.2% | 55,233 | -47.7% |  |
| 2026-06-19 | 2.023e-05 | 3.231e-05 | 1.305e-05 | 2.111e-05 | +4.4% | 27,334 | -50.5% |  |
| 2026-06-20 | 2.111e-05 | 2.487e-05 | 1.174e-05 | 1.625e-05 | -23.0% | 31,198 | +14.1% |  |
| 2026-06-21 | 1.625e-05 | 3.006e-05 | 1.306e-05 | 3e-05 | +84.6% | 35,659 | +14.3% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-15 đến hết 2026-06-21 (UTC). Swap đã thu của pool phủ 2026-06-15 00:00 .. 2026-06-21 23:59 UTC (10,577 swap).

- Số log swap: 10577 (10577 giao dịch duy nhất; mua 5739, bán 4838; tỷ lệ log mua 0.54); số ví duy nhất: 1577. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 2821 / bán 2785 SOL (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 10% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-06-15 | 2383 | 2383 | 561 | 0.54 | 739.8 |
| 2026-06-16 | 2229 | 2229 | 527 | 0.57 | 1296 |
| 2026-06-17 | 2102 | 2102 | 493 | 0.54 | 1459 |
| 2026-06-18 | 1367 | 1367 | 375 | 0.55 | 785 |
| 2026-06-19 | 846 | 846 | 251 | 0.52 | 400.6 |
| 2026-06-20 | 789 | 789 | 222 | 0.54 | 438.6 |
| 2026-06-21 | 861 | 861 | 222 | 0.52 | 486.1 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`TeftEc…CxGq`](https://solscan.io/account/TeftEcGLpejE6aLU7YqMopbMqseYvQABNRwyFYTCxGq) | 39 | 42 | 113.7 | 121 | -7.232 | 0.94 | 4.2% |
| [`2tgUbS…JUvY`](https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY) | 709 | 709 | 81.97 | 85.38 | -3.417 | 0.96 | 3.0% |
| [`4YAXTi…H6dX`](https://solscan.io/account/4YAXTiuaVhzUFDasQabjGxWPKZiFRKoLUpnAwEagH6dX) | 40 | 27 | 73.88 | 71.8 | 2.089 | 0.97 | 2.6% |
| [`7T3hQd…PHJU`](https://solscan.io/account/7T3hQdqWPZwNpYoJiFy6qac3kATZLRbVvr2FfXkgPHJU) | 51 | 31 | 50.37 | 45.93 | 4.44 | 0.91 | 1.7% |
| [`UavZ3t…4eCV`](https://solscan.io/account/UavZ3tMfNhBWpGPPiRvfHFw64wzqyJAiiaqtrfU4eCV) | 6 | 6 | 35.19 | 29.78 | 5.418 | 0.85 | 1.2% |
| [`5jVhe5…uSxx`](https://solscan.io/account/5jVhe5N3PGc5Bbw7FQL9d58rJbZN9x4ZGfZF9gStuSxx) | 10 | 4 | 36.48 | 22.02 | 14.45 | 0.60 | 1.0% |
| [`8zkgFG…sNsZ`](https://solscan.io/account/8zkgFGVZrDLieViwqiXFCydSX6WL5hsxmUu55yBdsNsZ) | 18 | 18 | 27.02 | 29.42 | -2.397 | 0.92 | 1.0% |
| [`8nWfr5…QojN`](https://solscan.io/account/8nWfr5iompBCKLXeQWEX6sm769NQe64xjZoS2mBJQojN) | 12 | 6 | 30.53 | 23.19 | 7.338 | 0.76 | 1.0% |
| [`psJnDv…BpMk`](https://solscan.io/account/psJnDv2m6cTibYVfTeNVgrj42CNXLmbDe64uK5xBpMk) | 26 | 21 | 25.91 | 27.55 | -1.645 | 0.94 | 1.0% |
| [`HLWmwz…CtH6`](https://solscan.io/account/HLWmwz5XrXtHaRUrnRVzWuPmsZj3efKDyanExB6eCtH6) | 12 | 8 | 29.48 | 23.6 | 5.885 | 0.80 | 0.9% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-21, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`reject`, lý do: history_gap;supply_mismatch;holder_balance_mismatch). Xem tab Holders của token trên explorer.

## Creator

- Creator (ví ký giao dịch tạo mint): [`ALJ4P5…jczb`](https://solscan.io/account/ALJ4P5QNyHeLEjpKGmA1eUfJHSEGQMjY8HLnDkSgjczb); thời điểm tạo 2026-06-14 19:08 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/5LG9PcT1Ct4h8kM9cS4Ywv5qj9gZ3V6pBQ3gpaLPBGoWJFzuREbYvZxEWJFUi2vwMh3avpxtwWarUF1RYz6LmV65)

## Link explorer

- Token: https://solscan.io/token/CmFLTZfo9u7eCrD1Z7rcpPrShDq7XeAhA7EPmBgVpump
- Pool: https://solscan.io/account/EoFEaHTjkmeHqfE8aBjozsYa3crJFjhN4TbkyqRbaDnL
- Ví lớn nhất #1: https://solscan.io/account/TeftEcGLpejE6aLU7YqMopbMqseYvQABNRwyFYTCxGq
- Ví lớn nhất #2: https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY
- Ví lớn nhất #3: https://solscan.io/account/4YAXTiuaVhzUFDasQabjGxWPKZiFRKoLUpnAwEagH6dX
- Ví lớn nhất #4: https://solscan.io/account/7T3hQdqWPZwNpYoJiFy6qac3kATZLRbVvr2FfXkgPHJU
- Ví lớn nhất #5: https://solscan.io/account/UavZ3tMfNhBWpGPPiRvfHFw64wzqyJAiiaqtrfU4eCV
- Giao dịch minh hoạ #1: https://solscan.io/tx/2PDnVr6qVWc97qJTYSg2ydb61DV25tBB1WGpxN1Becb5nzppvQF7a4XpzCncm6rhc4Uh4SpmCPxrNJw8dRhaopPp
- Giao dịch minh hoạ #2: https://solscan.io/tx/4Q6kaPtmzuJF6m3A3W4ggP1Xszo7cZX4GBsJ8GYDXidey5F6W2Z5qCsKQ1VLSRCL37WvvujdZRBBebw1HvzUESgH
- Giao dịch minh hoạ #3: https://solscan.io/tx/4LoYM2HG2fhL7F6QhpUHKZcDi7aL1d5UZrv2Pu8qyCbEaAiS9oCyoYJV9mpMQU7mTHhZirNw5C8iz7d1jjeEJCG4
- Giao dịch minh hoạ #4: https://solscan.io/tx/31WEUkaNFGJSmvsNRoR22sGJvCJuttpnJFa5qJCw1tqo1HaVhoNS2azpFSQR9F9cvocaCQx4pASV4iHbASB6UdsV
- Giao dịch minh hoạ #5: https://solscan.io/tx/5gVuru5JzFMjgnT1onPBtamHBcvwgD4nWnFKPnpsQiYbcnneUCEPYj7DdjLKpqUsv3iPKMtFNHAvem5FgV5szMYh

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot không dùng được (history_gap;supply_mismatch;holder_balance_mismatch)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
