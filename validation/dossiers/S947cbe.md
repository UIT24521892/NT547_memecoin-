# Hồ sơ S947cbe

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `F8Up1SDQUwnNsaTbrokHYzZ8yFwEtbkqwdVcTtwepump`
- Pool: `8XJg9sd9mF7RjwYhnjvAwB1Lv2iyHFL7j6j4UGB7yzR3`
- Cutoff của token: 2026-06-19 (hết ngày UTC); ngày/khung cần xem: 2026-06-19 (cửa sổ 2026-06-13 .. trước 2026-06-20)
- Dữ kiện ban đầu: Cutoff 2026-06-19; cửa sổ của ca 2026-06-13 đến 2026-06-19; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -36.5%; swap đã thu trong cửa sổ: 1804 log (1804 giao dịch duy nhất), 105 ví duy nhất, tỷ lệ log mua 0.08

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-12 | 2.802e-05 | 4.631e-05 | 2.509e-05 | 4.403e-05 | n/a | 3,259 | n/a |  |
| 2026-06-13 | 4.403e-05 | 5.002e-05 | 1.414e-05 | 2.912e-05 | -33.9% | 8,703 | +167.0% |  |
| 2026-06-14 | 2.912e-05 | 3.328e-05 | 2.912e-05 | 3.328e-05 | +14.3% | 370 | -95.7% |  |
| 2026-06-15 | 3.328e-05 | 3.776e-05 | 3.328e-05 | 3.776e-05 | +13.4% | 513 | +38.5% |  |
| 2026-06-16 | 3.776e-05 | 3.9e-05 | 3.056e-05 | 3.163e-05 | -16.2% | 1,255 | +144.9% |  |
| 2026-06-17 | 3.163e-05 | 3.184e-05 | 2.851e-05 | 2.851e-05 | -9.8% | 447 | -64.4% |  |
| 2026-06-18 | 2.851e-05 | 2.851e-05 | 1.634e-05 | 1.887e-05 | -33.8% | 4,914 | +999.9% |  |
| 2026-06-19 | 1.887e-05 | 2.136e-05 | 1.682e-05 | 1.85e-05 | -2.0% | 1,120 | -77.2% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-13 đến hết 2026-06-19 (UTC). Swap đã thu của pool phủ 2026-06-13 00:54 .. 2026-06-19 18:24 UTC (1,804 swap).

- Số log swap: 1804 (1804 giao dịch duy nhất; mua 143, bán 1661; tỷ lệ log mua 0.08); số ví duy nhất: 105. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 104.9 / bán 144.6 SOL (tỷ lệ volume mua 0.42); 3 ví lớn nhất chiếm 44% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-06-13 | 73 | 73 | 25 | 0.47 | 128.9 |
| 2026-06-14 | 14 | 14 | 10 | 0.79 | 5.399 |
| 2026-06-15 | 9 | 9 | 7 | 0.78 | 6.922 |
| 2026-06-16 | 30 | 30 | 10 | 0.43 | 17.05 |
| 2026-06-17 | 1597 | 1597 | 40 | 0.02 | 6.242 |
| 2026-06-18 | 52 | 52 | 24 | 0.50 | 68.69 |
| 2026-06-19 | 29 | 29 | 12 | 0.55 | 16.34 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`8AEVnK…YjJn`](https://solscan.io/account/8AEVnKkYXgjvFTZhsKiDAcByaEQxoUaT7zKYtMtfYjJn) | 5 | 1 | 44.39 | 29.05 | 15.34 | 0.65 | 29.4% |
| [`CtcPXK…qjbY`](https://solscan.io/account/CtcPXKUYqvQVN6G3TqHzWGXpVKAZ4trpqjaEwb7UqjbY) | 4 | 2 | 9.839 | 10.45 | -0.61 | 0.94 | 8.1% |
| [`ExCP4u…d7gG`](https://solscan.io/account/ExCP4uE7y2aWMdKzfnWXgBtPPfNDTXfEphhTxEqBd7gG) | 3 | 1 | 3.791 | 12.31 | -8.517 | 0.31 | 6.5% |
| [`FMpQEY…Wbpe`](https://solscan.io/account/FMpQEYjN8JniSWx49aZsbPDos4HmXYA13sYwLzmiWbpe) | 2 | 7 | 3.57 | 8.665 | -5.095 | 0.41 | 4.9% |
| [`AmcTPX…BxQQ`](https://solscan.io/account/AmcTPXZZw5EGfPw7LPetPtSP3wSPyuASK2kSv8xNBxQQ) | 1 | 4 | 1.98 | 10.19 | -8.209 | 0.19 | 4.9% |
| [`53mhTv…QmTf`](https://solscan.io/account/53mhTv6RU7GWsHCyEn5hqAitTCHAPwu5CsJ3qakcQmTf) | 2 | 3 | 2.079 | 9.448 | -7.369 | 0.22 | 4.6% |
| [`EPRCE5…djmJ`](https://solscan.io/account/EPRCE5k1fbcCU7Lawnv8mX7B8HNShfJRr7f3njLkdjmJ) | 1 | 1 | 4.344 | 5.335 | -0.9911 | 0.81 | 3.9% |
| [`3AALd9…Juk8`](https://solscan.io/account/3AALd9Q4SEB6QL4mnQAfHyQKPqXXcPxwrS8XfSeKJuk8) | 2 | 1 | 0.8016 | 8.09 | -7.289 | 0.10 | 3.6% |
| [`2tgUbS…JUvY`](https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY) | 36 | 37 | 3.616 | 3.702 | -0.08622 | 0.98 | 2.9% |
| [`B4AoZc…63z2`](https://solscan.io/account/B4AoZc5rPVdT5EgqjxVB8EB9aBU19tv5FDqovdxo63z2) | 0 | 1 | 0 | 4.684 | -4.684 | 0.00 | 1.9% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-19, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Snapshot tại 2026-06-19 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 106 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 52.0% tổng số dư đã dựng; top-1 21.0% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`8XJg9s…yzR3`](https://solscan.io/account/8XJg9sd9mF7RjwYhnjvAwB1Lv2iyHFL7j6j4UGB7yzR3) | 25.70% | pool |
| [`GhkqqK…qntC`](https://solscan.io/account/GhkqqKKciAH8AW4u62LuoH2UFTYiXauSPL5wFJdsqntC) | 20.98% | - |
| [`8AEVnK…YjJn`](https://solscan.io/account/8AEVnKkYXgjvFTZhsKiDAcByaEQxoUaT7zKYtMtfYjJn) | 12.55% | - |
| [`ECauHF…B3gx`](https://solscan.io/account/ECauHFE4RM9J4VnhQ4acXCSHF8oCQ76XqU2jiLxnB3gx) | 5.41% | - |
| [`H5q4iK…aTG3`](https://solscan.io/account/H5q4iKeB5HSwhYmGKok8Bacxb1f1TCrehfYufgbSaTG3) | 3.35% | - |
| [`2Xaqgy…Bjvo`](https://solscan.io/account/2XaqgyfVDQSJNbaz1zfT1hNPjBjFaFTZPgDjWBf6Bjvo) | 2.83% | - |
| [`2nWjit…EnCy`](https://solscan.io/account/2nWjitqF6mpmqTJUcEHATC2YXwFJKgtNz1shhCWeEnCy) | 1.60% | - |
| [`9b3B98…sQkS`](https://solscan.io/account/9b3B98og5Zm8w4UWsqpJHpTmo8Kb5iydUxC9APtesQkS) | 1.37% | - |

## Creator

- Creator (ví ký giao dịch tạo mint): [`56fg7i…yaXJ`](https://solscan.io/account/56fg7iqbvPfzvdGSjLjTa6DGvNSjpAq9e5NMAj6CyaXJ); thời điểm tạo 2026-05-24 10:11 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/3wk8X4ywnDYfaGxfhEGzbGCUg48kWXXGqNpwAuFigS8uKvbrWKCL1mwMtoyRWd9rhssd8eveDh2hVThaZvieRHSh)

## Link explorer

- Token: https://solscan.io/token/F8Up1SDQUwnNsaTbrokHYzZ8yFwEtbkqwdVcTtwepump
- Pool: https://solscan.io/account/8XJg9sd9mF7RjwYhnjvAwB1Lv2iyHFL7j6j4UGB7yzR3
- Ví lớn nhất #1: https://solscan.io/account/8AEVnKkYXgjvFTZhsKiDAcByaEQxoUaT7zKYtMtfYjJn
- Ví lớn nhất #2: https://solscan.io/account/CtcPXKUYqvQVN6G3TqHzWGXpVKAZ4trpqjaEwb7UqjbY
- Ví lớn nhất #3: https://solscan.io/account/ExCP4uE7y2aWMdKzfnWXgBtPPfNDTXfEphhTxEqBd7gG
- Ví lớn nhất #4: https://solscan.io/account/FMpQEYjN8JniSWx49aZsbPDos4HmXYA13sYwLzmiWbpe
- Ví lớn nhất #5: https://solscan.io/account/AmcTPXZZw5EGfPw7LPetPtSP3wSPyuASK2kSv8xNBxQQ
- Giao dịch minh hoạ #1: https://solscan.io/tx/3SGqb9EctA4n384bThQLDpoyW1bYrrpnGLG7tkWKUhZx1xDXtdJA39XCD8BD9nQweNj9f5dkVEHu94y5Lo7kZ7Wq
- Giao dịch minh hoạ #2: https://solscan.io/tx/3HgnmqGvx3Xys8TRdUSjegbNm1xGHSsN2u63XhaeUvXPxNGCdSQshCthpyhgadxNAUoAn9j44QkJJkPZ1Lc4ABQu
- Giao dịch minh hoạ #3: https://solscan.io/tx/5vQdK5cHdsqVREomHUQ5h2Yuba5vX31oW1tYD53GPeeQKV7fgn258tVUzR1bmrodAHEMR2VU1gJvYKRo6LkyK4vq
- Giao dịch minh hoạ #4: https://solscan.io/tx/4BizuyLy243cU2KUicxjtxq3y7f5cjrMgdTTsZfTVSnrPPzgqhPStNAvgD68C1Uyi424FAZR94qpUVDxhspKKpCW
- Giao dịch minh hoạ #5: https://solscan.io/tx/49jJfWhdN5nmq17Z1JxMAUThLjx8cFaFbAVd5NDWU1stH6jcQPyhbtnGkf6BivydsykFEfZDKwzbRwjUyoK83dim

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
