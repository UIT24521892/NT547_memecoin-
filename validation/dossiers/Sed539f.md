# Hồ sơ Sed539f

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `7KojAJ46d8mvToCD5gjdbWHLrjEkrKSPHQSkjNorpump`
- Pool: `FNRBDsuVQnYfXtw1MghtsmzVp5TQsFDKajBmsMt4pc1e`
- Cutoff của token: 2026-07-11 (hết ngày UTC); ngày/khung cần xem: 2026-07-09 (cửa sổ 2026-07-09 .. trước 2026-07-10)
- Dữ kiện ban đầu: Cutoff 2026-07-11; cửa sổ của ca 2026-07-09 đến 2026-07-09; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -50.9%; swap đã thu trong cửa sổ: 14 log (14 giao dịch duy nhất), 6 ví duy nhất, tỷ lệ log mua 0.64

## Câu hỏi cần trả lời

Trong ngày của ca, vài ví có mua và bán lượng gần bằng nhau (mục "Top ví theo volume", cột cân bằng mua/bán) không? Các ví đó lặp lại ở nhiều ngày, hay là ví lâu đời giao dịch nhiều token (market maker/bot)? Có cùng nguồn cấp vốn không (explorer, trang ví)? Loại trừ giải thích hợp lệ ở codebook Mục 4.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-07-05 | 2.931e-05 | 4.076e-05 | 2.579e-05 | 2.644e-05 | -9.8% | 8,250 | -97.4% |  |
| 2026-07-06 | 2.644e-05 | 2.84e-05 | 1.728e-05 | 1.961e-05 | -25.8% | 4,255 | -48.4% |  |
| 2026-07-07 | 1.961e-05 | 1.961e-05 | 1.432e-05 | 1.439e-05 | -26.6% | 683 | -83.9% |  |
| 2026-07-08 | 1.439e-05 | 1.439e-05 | 1.343e-05 | 1.352e-05 | -6.0% | 11 | -98.4% |  |
| 2026-07-09 | 1.352e-05 | 1.477e-05 | 1.352e-05 | 1.452e-05 | +7.4% | 307 | +2765.2% | cửa sổ ca |
| 2026-07-10 | 1.452e-05 | 1.467e-05 | 1.292e-05 | 1.292e-05 | -11.0% | 258 | -15.9% |  |
| 2026-07-11 | 1.292e-05 | 1.299e-05 | 1.276e-05 | 1.299e-05 | +0.6% | 8 | -97.1% | cutoff |
| 2026-07-12 | 1.299e-05 | 1.299e-05 | 1.292e-05 | 1.292e-05 | -0.6% | 10 | +31.7% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-07-09 đến hết 2026-07-09 (UTC). Swap đã thu của pool phủ 2026-07-05 00:09 .. 2026-07-11 13:08 UTC (378 swap).

- Số log swap: 14 (14 giao dịch duy nhất; mua 9, bán 5; tỷ lệ log mua 0.64); số ví duy nhất: 6. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 2.741 / bán 1.215 SOL (tỷ lệ volume mua 0.69); 3 ví lớn nhất chiếm 84% volume

### Top 6 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`H6KiqN…3n33`](https://solscan.io/account/H6KiqN3wwirFumem4ZqxbF3hhHNTjpyps3q7TTLX3n33) | 2 | 0 | 2.189 | 0 | 2.189 | 0.00 | 55.3% |
| [`9LqLpK…khNv`](https://solscan.io/account/9LqLpKo4u1JsB2rVYjVuK9c98cRb2PPGggSKM3NQkhNv) | 0 | 1 | 0 | 0.7453 | -0.7453 | 0.00 | 18.8% |
| [`2tgUbS…JUvY`](https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY) | 2 | 2 | 0.2007 | 0.2043 | -0.003609 | 0.98 | 10.2% |
| [`FRQhEJ…ZsYj`](https://solscan.io/account/FRQhEJibLhFEK1BCVCsJ2hUWvFEJrzT17xAndGbqZsYj) | 4 | 0 | 0.3457 | 0 | 0.3457 | 0.00 | 8.7% |
| [`BGAxes…u7i5`](https://solscan.io/account/BGAxesRvhVyxNtcimZmD9vQmrN9KxPvHiRJNUfpKu7i5) | 0 | 1 | 0 | 0.2604 | -0.2604 | 0.00 | 6.6% |
| [`EyoNxg…MAYo`](https://solscan.io/account/EyoNxgo2uZ9nwb5qyqQMrXtoeGP4p7VQ4AdEWNbgMAYo) | 1 | 1 | 0.004949 | 0.004947 | 1.981e-06 | 1.00 | 0.3% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-11, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Snapshot tại 2026-07-11 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 54 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 66.5% tổng số dư đã dựng; top-1 65.0% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`GV6UUm…dC52`](https://solscan.io/account/GV6UUmNxz2RpKxmNAPadYKb7uQpszwqQAu3qLJxVdC52) | 65.00% | - |
| [`FNRBDs…pc1e`](https://solscan.io/account/FNRBDsuVQnYfXtw1MghtsmzVp5TQsFDKajBmsMt4pc1e) | 33.34% | pool |
| [`E9ewBj…3ERU`](https://solscan.io/account/E9ewBjgvp7bXyhEiVyvCciCkpSnxXUoUA2Z51ojZ3ERU) | 0.65% | - |
| [`FRQhEJ…ZsYj`](https://solscan.io/account/FRQhEJibLhFEK1BCVCsJ2hUWvFEJrzT17xAndGbqZsYj) | 0.19% | - |
| [`5shMQZ…uXD6`](https://solscan.io/account/5shMQZebHJxrcHb3x8CpiQLaDRTTJyMVNoosTb5TuXD6) | 0.14% | - |
| [`6HKWiC…2xJ5`](https://solscan.io/account/6HKWiCJwpfHehyvY4svpegzQEEjP2Mx7JMxo5FaJ2xJ5) | 0.11% | - |
| [`mP4tnN…ayQP`](https://solscan.io/account/mP4tnNkwAtRLpSZG5CqcH3CVPJHgVw7XH3j6YRyayQP) | 0.10% | - |
| [`F3jk3J…FiGQ`](https://solscan.io/account/F3jk3J1h8NuaB7bsT5hZ1X3PTHtRnuwYuKg7dGuxFiGQ) | 0.08% | - |

## Creator

- Creator (ví ký giao dịch tạo mint): [`H6zpaY…Vgop`](https://solscan.io/account/H6zpaY14WgkEmB3MJTvC7Wb5PQJkBVLd4KwLD2ktVgop); thời điểm tạo 2026-07-04 13:30 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/2mAEX5yKbg2BURNC69oecoFHy7mBrZMtyqV73WvwSLQebQCXgb1N1xQjFSLaQLnBipQuwJ6diMq5eFuC1h2MFzc6)

## Link explorer

- Token: https://solscan.io/token/7KojAJ46d8mvToCD5gjdbWHLrjEkrKSPHQSkjNorpump
- Pool: https://solscan.io/account/FNRBDsuVQnYfXtw1MghtsmzVp5TQsFDKajBmsMt4pc1e
- Ví lớn nhất #1: https://solscan.io/account/H6KiqN3wwirFumem4ZqxbF3hhHNTjpyps3q7TTLX3n33
- Ví lớn nhất #2: https://solscan.io/account/9LqLpKo4u1JsB2rVYjVuK9c98cRb2PPGggSKM3NQkhNv
- Ví lớn nhất #3: https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY
- Ví lớn nhất #4: https://solscan.io/account/FRQhEJibLhFEK1BCVCsJ2hUWvFEJrzT17xAndGbqZsYj
- Ví lớn nhất #5: https://solscan.io/account/BGAxesRvhVyxNtcimZmD9vQmrN9KxPvHiRJNUfpKu7i5
- Giao dịch minh hoạ #1: https://solscan.io/tx/3UBPrnKSDrckh6XPewQ9s8JvR9y7XTHaE191uY2uFNYKTcLQtUFF11jkj7r8skm7AfKTXpLS81fjyUCAqQ9ah3S4
- Giao dịch minh hoạ #2: https://solscan.io/tx/cUhpUU3Ywgf4deGasF5udNpSNji865892W6zCfowSyWx9JiWopoRm5s9icCvz5BtG8FpvuZXJS8siNvCitzjm5j
- Giao dịch minh hoạ #3: https://solscan.io/tx/5S2BgRJZL9giS2STdmfiFXqWau4gtxreEVUCZXqa4yx5tcVHQFpqhRQT7zhmnsxYSSGqpqj6HzF2McAFr7P7fHfX
- Giao dịch minh hoạ #4: https://solscan.io/tx/44VVLydU4SpWuwdVbXSmeEWX2LmM5xRomor6k8TsacZSko6Np2KnGFKw1cNbJ7wzYTuamp11bdDWsgfcE6ard9kN
- Giao dịch minh hoạ #5: https://solscan.io/tx/Jy6CeiyrA5geom3AQHFrLFvmg1RV83t9pr3XpEXFHDqexQPnsz3ntXZxVwFKYXAwcitRNiLXN1y4mUoxJezP1KH

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
