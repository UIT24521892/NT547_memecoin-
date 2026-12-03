# Hồ sơ S6ab56e

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `G6E1GoffSHQU2GGuZXcojs1RRYx6MmtgJVeB69s3eYKQ`
- Pool: `9poRikutVaZj1YnRpzf24mJDBNrTkk89r9rhUzeUTZCo`
- Cutoff của token: 2026-06-09 (hết ngày UTC); ngày/khung cần xem: 2026-06-09 (cửa sổ 2026-06-03 .. trước 2026-06-10)
- Dữ kiện ban đầu: Cutoff 2026-06-09; cửa sổ của ca 2026-06-03 đến 2026-06-09; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -78.5%; swap đã thu trong cửa sổ: 5219 log (5219 giao dịch duy nhất), 985 ví duy nhất, tỷ lệ log mua 0.57

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-02 | 3.145e-05 | 3.145e-05 | 7.944e-06 | 1.697e-05 | n/a | 47,587 | n/a |  |
| 2026-06-03 | 1.697e-05 | 6.159e-05 | 1.524e-05 | 4.457e-05 | +162.7% | 66,451 | +39.6% |  |
| 2026-06-04 | 4.457e-05 | 4.963e-05 | 1.64e-05 | 2.331e-05 | -47.7% | 52,978 | -20.3% |  |
| 2026-06-05 | 2.331e-05 | 2.958e-05 | 1.584e-05 | 1.847e-05 | -20.8% | 15,900 | -70.0% |  |
| 2026-06-06 | 1.847e-05 | 2.115e-05 | 1.57e-05 | 2.003e-05 | +8.5% | 7,410 | -53.4% |  |
| 2026-06-07 | 2.003e-05 | 3.032e-05 | 1.846e-05 | 2.861e-05 | +42.8% | 9,500 | +28.2% |  |
| 2026-06-08 | 2.861e-05 | 2.99e-05 | 1.89e-05 | 2.022e-05 | -29.3% | 6,696 | -29.5% |  |
| 2026-06-09 | 2.022e-05 | 2.109e-05 | 9.497e-06 | 9.572e-06 | -52.7% | 10,114 | +51.0% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-03 đến hết 2026-06-09 (UTC). Swap đã thu của pool phủ 2026-06-03 00:00 .. 2026-06-09 23:58 UTC (5,219 swap).

- Số log swap: 5219 (5219 giao dịch duy nhất; mua 2956, bán 2263; tỷ lệ log mua 0.57); số ví duy nhất: 985. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 1211 / bán 1223 SOL (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 7% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-06-03 | 1609 | 1609 | 434 | 0.59 | 900.4 |
| 2026-06-04 | 1737 | 1737 | 495 | 0.61 | 766.9 |
| 2026-06-05 | 517 | 517 | 220 | 0.47 | 241.1 |
| 2026-06-06 | 380 | 380 | 163 | 0.60 | 119.3 |
| 2026-06-07 | 326 | 326 | 144 | 0.44 | 147.4 |
| 2026-06-08 | 257 | 257 | 121 | 0.51 | 101.3 |
| 2026-06-09 | 393 | 393 | 179 | 0.53 | 157.1 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`2tgUbS…JUvY`](https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY) | 318 | 320 | 39.12 | 41.32 | -2.193 | 0.95 | 3.3% |
| [`EB6cnJ…ieic`](https://solscan.io/account/EB6cnJkWnFJYsfSo5G3oCdwvha7bsKJupn8t9oKsieic) | 3 | 1 | 25.36 | 17.14 | 8.218 | 0.68 | 1.7% |
| [`EQjhrp…1Nij`](https://solscan.io/account/EQjhrpZwGpgcKZ6dSfc463W8RAKTDbDYgZxDRuEg1Nij) | 4 | 3 | 21.83 | 20.46 | 1.363 | 0.94 | 1.7% |
| [`Et2Q2H…VjzF`](https://solscan.io/account/Et2Q2HFRSGCMEL5TcjtRNbZ9bFSNzutkA399tNh1VjzF) | 0 | 9 | 0 | 39.44 | -39.44 | 0.00 | 1.6% |
| [`E115pE…pGKV`](https://solscan.io/account/E115pEwMakaKXTNso5cY3EP4uj9772nXyrC4MJdDpGKV) | 9 | 9 | 15.16 | 15.89 | -0.7259 | 0.95 | 1.3% |
| [`9sqN1j…6Hoe`](https://solscan.io/account/9sqN1jtMFrhGiKEEhRy2kxHi8f6Ehk2MJ2uXNF3o6Hoe) | 5 | 3 | 14.92 | 15.16 | -0.2367 | 0.98 | 1.2% |
| [`GNrMRe…ptHt`](https://solscan.io/account/GNrMRejKh6J6PKhFJzCTSNVWdjNWYsGHo5UVnfYaptHt) | 3 | 0 | 27.43 | 0 | 27.43 | 0.00 | 1.1% |
| [`H1bYsD…qXfm`](https://solscan.io/account/H1bYsDSTbanWnudfzJFot371L4a1uSD9uBXAukfEqXfm) | 1 | 3 | 7.931 | 15.97 | -8.041 | 0.50 | 1.0% |
| [`2Zhd5x…tSB1`](https://solscan.io/account/2Zhd5xxv6mnLwkThX8EdRrWTSL5BSJumBrT97xUytSB1) | 13 | 13 | 11.21 | 12.53 | -1.311 | 0.90 | 1.0% |
| [`3G51Xt…V2Zp`](https://solscan.io/account/3G51XtwUgJhBKGPXPSvM2PhoGgSHwBmYYBXwR21XV2Zp) | 11 | 6 | 11.86 | 11.58 | 0.2813 | 0.98 | 1.0% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-09, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`reject`, lý do: holder_balance_mismatch). Xem tab Holders của token trên explorer.

## Creator

- Creator (ví ký giao dịch tạo mint): [`uibriG…uETB`](https://solscan.io/account/uibriGiXRPGNNKQwHw5m6xDQMnr67hvz7oGfFKEuETB); thời điểm tạo 2026-06-02 19:16 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/4uhDvNnXw67zZCR6dUkZiR9xdGKSuQyCKBKj3F2pDWBBdezj3xCFwM5uLQJKjHCacnukZBr7BcyBDsW4YPW2eaG4)

## Link explorer

- Token: https://solscan.io/token/G6E1GoffSHQU2GGuZXcojs1RRYx6MmtgJVeB69s3eYKQ
- Pool: https://solscan.io/account/9poRikutVaZj1YnRpzf24mJDBNrTkk89r9rhUzeUTZCo
- Ví lớn nhất #1: https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY
- Ví lớn nhất #2: https://solscan.io/account/EB6cnJkWnFJYsfSo5G3oCdwvha7bsKJupn8t9oKsieic
- Ví lớn nhất #3: https://solscan.io/account/EQjhrpZwGpgcKZ6dSfc463W8RAKTDbDYgZxDRuEg1Nij
- Ví lớn nhất #4: https://solscan.io/account/Et2Q2HFRSGCMEL5TcjtRNbZ9bFSNzutkA399tNh1VjzF
- Ví lớn nhất #5: https://solscan.io/account/E115pEwMakaKXTNso5cY3EP4uj9772nXyrC4MJdDpGKV
- Giao dịch minh hoạ #1: https://solscan.io/tx/3TKzFZgVQFHcWVLZGyLLqcZwWDrFwSjavsogLnmjsxxgRgCpJQYSjFeisgnJGk8PgxrN9z8epnZhfRXTru7xTGvp
- Giao dịch minh hoạ #2: https://solscan.io/tx/52B7tDqvRTva96aP716NBsjqraWw4RmwDqmuEQTYfGradB3pYUb9oMzkBxcj32WQiLNX1zycE8wMm6BFtzjfkwQb
- Giao dịch minh hoạ #3: https://solscan.io/tx/3uGX4NnXnb4qQcBFFiFKTjJDvBqZhcjBm7RTSddFJ834P7k4nWv1EY1q8PiiorDEASqJjbCJ6XShivLtjaAyTpP4
- Giao dịch minh hoạ #4: https://solscan.io/tx/61cx5hh3a9cAxiWQCeiH7cdmqMFGqLWmceeTAQXakkSjjEWbheCHGNCEnunB626xoT6t8RbkCZCprKLZT3S8bvWe
- Giao dịch minh hoạ #5: https://solscan.io/tx/5uRyShEqTyd6LKGbf9qMdbXPUfs8LijN5L9VVz9QYUSLQBAN1d6iBGQBm91GE9toBRVqMpPtoUJ1EjZ6CaPsWKFi

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot không dùng được (holder_balance_mismatch)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
