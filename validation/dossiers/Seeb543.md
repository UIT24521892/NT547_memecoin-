# Hồ sơ Seeb543

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `5UUH9RTDiSpq6HKS6bp4NdU9PNJpXRXuiw6ShBTBhgH2`
- Pool: `4w2cysotX6czaUGmmWg13hDpY4QEMG2CzeKYEQyK9Ama`
- Cutoff của token: 2026-07-03 (hết ngày UTC); ngày/khung cần xem: 2026-07-03 (cửa sổ 2026-06-27 .. trước 2026-07-04)
- Dữ kiện ban đầu: Cutoff 2026-07-03; cửa sổ của ca 2026-06-27 đến 2026-07-03; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -20.1%; swap đã thu trong cửa sổ: 28310 log (28310 giao dịch duy nhất), 3644 ví duy nhất, tỷ lệ log mua 0.52

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-24 | 0.06101 | 0.06161 | 0.05016 | 0.05414 | -11.3% | 1,293,675 | -23.3% |  |
| 2026-06-25 | 0.05414 | 0.05522 | 0.04918 | 0.05269 | -2.7% | 1,051,888 | -18.7% |  |
| 2026-06-26 | 0.05269 | 0.05828 | 0.05071 | 0.05564 | +5.6% | 688,986 | -34.5% |  |
| 2026-06-27 | 0.05564 | 0.05734 | 0.05403 | 0.0544 | -2.2% | 416,003 | -39.6% |  |
| 2026-06-28 | 0.0544 | 0.05467 | 0.04867 | 0.05086 | -6.5% | 1,192,347 | +186.6% |  |
| 2026-06-29 | 0.05086 | 0.05838 | 0.0465 | 0.05432 | +6.8% | 1,547,744 | +29.8% |  |
| 2026-06-30 | 0.05432 | 0.05676 | 0.04915 | 0.05288 | -2.7% | 1,348,188 | -12.9% |  |
| 2026-07-01 | 0.05288 | 0.06255 | 0.05241 | 0.06205 | +17.3% | 1,652,855 | +22.6% |  |
| 2026-07-02 | 0.06205 | 0.07213 | 0.06004 | 0.06485 | +4.5% | 1,462,597 | -11.5% |  |
| 2026-07-03 | 0.06485 | 0.07382 | 0.06037 | 0.0673 | +3.8% | 1,756,957 | +20.1% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-27 đến hết 2026-07-03 (UTC). Swap đã thu của pool phủ 2026-06-27 00:02 .. 2026-07-03 23:59 UTC (28,310 swap).

- Số log swap: 28310 (28310 giao dịch duy nhất; mua 14688, bán 13622; tỷ lệ log mua 0.52); số ví duy nhất: 3644. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 6.22e+04 / bán 6.155e+04 SOL (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 7% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-06-27 | 1494 | 1494 | 481 | 0.58 | 5781 |
| 2026-06-28 | 3910 | 3910 | 801 | 0.59 | 1.679e+04 |
| 2026-06-29 | 4593 | 4593 | 980 | 0.53 | 2.105e+04 |
| 2026-06-30 | 3882 | 3882 | 917 | 0.50 | 1.839e+04 |
| 2026-07-01 | 4826 | 4826 | 982 | 0.46 | 2.169e+04 |
| 2026-07-02 | 4448 | 4448 | 1044 | 0.52 | 1.827e+04 |
| 2026-07-03 | 5157 | 5157 | 910 | 0.50 | 2.177e+04 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`GCvHhE…PzvM`](https://solscan.io/account/GCvHhEUYQwTJ8jyf8Lc4bv8jBXyZU4LMMsZCobwEPzvM) | 4 | 362 | 90.6 | 3508 | -3417 | 0.03 | 2.9% |
| [`gasTzr…RpnB`](https://solscan.io/account/gasTzr94Pmp4Gf8vknQnqxeYxdgwFjbgdJa4msYRpnB) | 127 | 78 | 1625 | 1209 | 415.3 | 0.74 | 2.3% |
| [`HBFg89…kG9M`](https://solscan.io/account/HBFg89p3WUsMV6LhAiigchwXZkWTkKdUPNhKKWjYkG9M) | 26 | 14 | 1685 | 1016 | 668.9 | 0.60 | 2.2% |
| [`7ebCZ3…d32F`](https://solscan.io/account/7ebCZ3KJqJKvUfAz3PSn5xkcJ4bSnLuEJgkSHuAYd32F) | 157 | 90 | 1355 | 1201 | 154.8 | 0.89 | 2.1% |
| [`9PHm2c…Veaq`](https://solscan.io/account/9PHm2cYU8DhwBrbRsqqAjhW9uXVrNR1RaLsvo9oGVeaq) | 981 | 1064 | 1426 | 1065 | 361 | 0.75 | 2.0% |
| [`AgmLJB…zN51`](https://solscan.io/account/AgmLJBMDCqWynYnQiPCuj9ewsNNsBJXyzoUhD9LJzN51) | 99 | 86 | 947.6 | 849.3 | 98.24 | 0.90 | 1.5% |
| [`YpnnUu…vNs9`](https://solscan.io/account/YpnnUu1ZPHpAzy4xggEd5pBTbu1aDayXuARsYsavNs9) | 177 | 230 | 882.3 | 833.8 | 48.5 | 0.95 | 1.4% |
| [`Fgej4S…qMdS`](https://solscan.io/account/Fgej4SPuW282TdrQRfizRHAeRasNqCtAWZizL3jDqMdS) | 23 | 31 | 676.2 | 781.7 | -105.5 | 0.87 | 1.2% |
| [`5kcFfs…jVZs`](https://solscan.io/account/5kcFfsLoRkHtPKGfL9ZYjymr9hw4Q8mAx5ZLTei1jVZs) | 16 | 10 | 873.7 | 581.6 | 292.1 | 0.67 | 1.2% |
| [`8AAaga…zHZJ`](https://solscan.io/account/8AAaganFesk1XgRuKHHxUp2HraJ6NGZyst4oehAPzHZJ) | 1 | 0 | 1210 | 0 | 1210 | 0.00 | 1.0% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-03, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa xác định creator của token này.

## Link explorer

- Token: https://solscan.io/token/5UUH9RTDiSpq6HKS6bp4NdU9PNJpXRXuiw6ShBTBhgH2
- Pool: https://solscan.io/account/4w2cysotX6czaUGmmWg13hDpY4QEMG2CzeKYEQyK9Ama
- Ví lớn nhất #1: https://solscan.io/account/GCvHhEUYQwTJ8jyf8Lc4bv8jBXyZU4LMMsZCobwEPzvM
- Ví lớn nhất #2: https://solscan.io/account/gasTzr94Pmp4Gf8vknQnqxeYxdgwFjbgdJa4msYRpnB
- Ví lớn nhất #3: https://solscan.io/account/HBFg89p3WUsMV6LhAiigchwXZkWTkKdUPNhKKWjYkG9M
- Ví lớn nhất #4: https://solscan.io/account/7ebCZ3KJqJKvUfAz3PSn5xkcJ4bSnLuEJgkSHuAYd32F
- Ví lớn nhất #5: https://solscan.io/account/9PHm2cYU8DhwBrbRsqqAjhW9uXVrNR1RaLsvo9oGVeaq
- Giao dịch minh hoạ #1: https://solscan.io/tx/124NZXvnT8gD3kNvHzMcox4cH6JwRvpM59PjL3jr9tiza6M4zkqvpfHkvjStmXvKFaboo1nqDXi6ccJcjemjFtBA
- Giao dịch minh hoạ #2: https://solscan.io/tx/3UZa7jokTYFovaP7gVLBSTHbzWh3XHQFbM4RRsbQLztVshBT5qm2wYWtrr75R4XMQevGtrQiqus1adjAJnni4tNq
- Giao dịch minh hoạ #3: https://solscan.io/tx/32aum8SmNpiV4p4Q4gLeJCTUG2zSWLeqFh5mRAdnThef15pTj5LuNtptfKxBLxgvJm5Y3nS6chm9jJX8Yc5ZKa9B
- Giao dịch minh hoạ #4: https://solscan.io/tx/38d3VGwqkbViE7zHZfMdSePaWmZZ1BX9Z7yigTe1DXoiP9YKeNjRma1ju2rswGvArBXVC6DmBqqmbtFuKpKciFBp
- Giao dịch minh hoạ #5: https://solscan.io/tx/styrm2wRYePzgHzcvtPkdWM37L1369QNcSvADvJmwNQzZHoy6FVSEw3YXy1EBNCy49ZcuLDi5Nnqnv1i8Fe1YwZ

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot (chưa dựng cho token này)
- creator Solana

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
