# Hồ sơ S51bc1f

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `4bNued3vTLi2NXdCxQERireYVvfABNJFKz3D3fTxpump`
- Pool: `6g4cZp2WhE9i9FQSywv2Xtu1Ro761i1s3cNpR3ueatjR`
- Cutoff của token: 2026-07-05 (hết ngày UTC); ngày/khung cần xem: 2026-07-05 (cửa sổ 2026-06-29 .. trước 2026-07-06)
- Dữ kiện ban đầu: Cutoff 2026-07-05; cửa sổ của ca 2026-06-29 đến 2026-07-05; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +89.7%; swap đã thu trong cửa sổ: 4784 log (4784 giao dịch duy nhất), 734 ví duy nhất, tỷ lệ log mua 0.54

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-28 | 2.948e-05 | 2.981e-05 | 5.9e-06 | 9.571e-06 | n/a | 32,522 | n/a |  |
| 2026-06-29 | 9.571e-06 | 1.361e-05 | 5.809e-06 | 6.799e-06 | -29.0% | 33,281 | +2.3% |  |
| 2026-06-30 | 6.799e-06 | 1.091e-05 | 5.252e-06 | 9.468e-06 | +39.3% | 21,914 | -34.2% |  |
| 2026-07-01 | 9.468e-06 | 1.63e-05 | 6.173e-06 | 8.557e-06 | -9.6% | 21,543 | -1.7% |  |
| 2026-07-02 | 8.557e-06 | 2.337e-05 | 8.029e-06 | 1.261e-05 | +47.3% | 20,455 | -5.1% |  |
| 2026-07-03 | 1.261e-05 | 1.587e-05 | 1.012e-05 | 1.559e-05 | +23.7% | 19,069 | -6.8% |  |
| 2026-07-04 | 1.559e-05 | 2.482e-05 | 9.284e-06 | 1.661e-05 | +6.5% | 15,699 | -17.7% |  |
| 2026-07-05 | 1.661e-05 | 1.661e-05 | 1.094e-05 | 1.289e-05 | -22.4% | 12,611 | -19.7% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-29 đến hết 2026-07-05 (UTC). Swap đã thu của pool phủ 2026-06-29 00:04 .. 2026-07-05 23:59 UTC (4,784 swap).

- Số log swap: 4784 (4784 giao dịch duy nhất; mua 2601, bán 2183; tỷ lệ log mua 0.54); số ví duy nhất: 734. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 952.3 / bán 947.6 SOL (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 10% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-06-29 | 1525 | 1525 | 278 | 0.53 | 467.6 |
| 2026-06-30 | 734 | 734 | 171 | 0.56 | 299.4 |
| 2026-07-01 | 687 | 687 | 183 | 0.52 | 287.3 |
| 2026-07-02 | 498 | 498 | 149 | 0.52 | 256.6 |
| 2026-07-03 | 524 | 524 | 142 | 0.58 | 239.7 |
| 2026-07-04 | 431 | 431 | 146 | 0.56 | 192.6 |
| 2026-07-05 | 385 | 385 | 127 | 0.55 | 156.6 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`96dTED…9379`](https://solscan.io/account/96dTEDvj7K42iKCJ4tHZF2FLXhtaj9bDTzLsYeaY9379) | 40 | 21 | 31.74 | 41.52 | -9.776 | 0.76 | 3.9% |
| [`2tgUbS…JUvY`](https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY) | 312 | 312 | 33.21 | 34.26 | -1.046 | 0.97 | 3.6% |
| [`2wAP21…vjAX`](https://solscan.io/account/2wAP21ZWRB2QZL67hq6MBLQKDLKKGmygTtmdiDThvjAX) | 28 | 12 | 17.98 | 26.58 | -8.6 | 0.68 | 2.3% |
| [`5qpG4n…EYtj`](https://solscan.io/account/5qpG4nHVLnWMYRGxmQG1vLYX59afqdVLvnkTN1vTEYtj) | 18 | 11 | 18.12 | 21.32 | -3.195 | 0.85 | 2.1% |
| [`D4DdxF…RFpq`](https://solscan.io/account/D4DdxF98ENJFtqMbXwNJ9WuxTYqds34myGivWVGqRFpq) | 18 | 9 | 18.28 | 20.35 | -2.076 | 0.90 | 2.0% |
| [`9vB6ta…7WAo`](https://solscan.io/account/9vB6taBTqSHXipT4NNf2DuDDBzg1M4JcYVb8bErZ7WAo) | 16 | 15 | 16.86 | 19.24 | -2.381 | 0.88 | 1.9% |
| [`3gubYn…y13t`](https://solscan.io/account/3gubYnreSffR5qRqmkoCTketmCXj3jMQu4UdiqRGy13t) | 76 | 76 | 17.1 | 17.66 | -0.557 | 0.97 | 1.8% |
| [`7znfbs…R6P7`](https://solscan.io/account/7znfbsNi7aVwatjv4kriXW1yWS3XFERUDoVJVkfFR6P7) | 17 | 8 | 16.12 | 16.83 | -0.7057 | 0.96 | 1.7% |
| [`Ey5SEX…vodR`](https://solscan.io/account/Ey5SEXX9kquwqNSDabFfC58csaJ3k9ExYBfm9wKwvodR) | 15 | 24 | 8.576 | 20.72 | -12.14 | 0.41 | 1.5% |
| [`6ASzpA…9zyF`](https://solscan.io/account/6ASzpAo2AmQNNza1MgRZAgb2TS3GYYT9kJNF7CyS9zyF) | 46 | 19 | 14.12 | 11.77 | 2.354 | 0.83 | 1.4% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-05, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Snapshot tại 2026-07-05 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 152 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 28.9% tổng số dư đã dựng; top-1 3.9% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`6g4cZp…atjR`](https://solscan.io/account/6g4cZp2WhE9i9FQSywv2Xtu1Ro761i1s3cNpR3ueatjR) | 33.30% | pool |
| [`5qx7yV…FvnV`](https://solscan.io/account/5qx7yV4Cwg67iEDSuszwMHYrQDJRnSCDF5DS6ZPAFvnV) | 3.93% | - |
| [`9dpmx1…6uQB`](https://solscan.io/account/9dpmx1ZSUaUbUshd2BZbMLtumonYCP91EdsuWESw6uQB) | 3.72% | - |
| [`HRzfjV…zoyh`](https://solscan.io/account/HRzfjV38yAtFGj3cQNZrSXE4urWg8fcfnLRikEmnzoyh) | 3.63% | - |
| [`DiBiwF…hfft`](https://solscan.io/account/DiBiwF5kwvhFc5EGkXE6Pje3XoqMmWjvE9MVtXjZhfft) | 3.47% | - |
| [`2JUwee…Yi9i`](https://solscan.io/account/2JUweehv1yiGLDzgEX8TQ68TPvNNoMGK9173feXnYi9i) | 3.26% | - |
| [`AYJ8wu…HDH1`](https://solscan.io/account/AYJ8wuWNcRP7ZrK8T6QBQTkuCSbhVwaWHSMwnskFHDH1) | 2.35% | - |
| [`89twtb…943v`](https://solscan.io/account/89twtbctt2U3Z3S6CZHxVMmZ8sU8mDBZfArowo72943v) | 2.24% | - |

## Creator

- Creator (ví ký giao dịch tạo mint): [`5T6WqG…Ufeb`](https://solscan.io/account/5T6WqGumYouBfMy34s1jdG3XprHAvxh84ZjsDc9qUfeb); thời điểm tạo 2026-06-28 02:13 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/5b9xBUteu9uNszmBzSzgWA6NnR7TxemZrhQtEzT7TNNtXeH9R6bfWQa3PM77wvoJERNukvUvna5wtde5P3ek43Xe)

## Link explorer

- Token: https://solscan.io/token/4bNued3vTLi2NXdCxQERireYVvfABNJFKz3D3fTxpump
- Pool: https://solscan.io/account/6g4cZp2WhE9i9FQSywv2Xtu1Ro761i1s3cNpR3ueatjR
- Ví lớn nhất #1: https://solscan.io/account/96dTEDvj7K42iKCJ4tHZF2FLXhtaj9bDTzLsYeaY9379
- Ví lớn nhất #2: https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY
- Ví lớn nhất #3: https://solscan.io/account/2wAP21ZWRB2QZL67hq6MBLQKDLKKGmygTtmdiDThvjAX
- Ví lớn nhất #4: https://solscan.io/account/5qpG4nHVLnWMYRGxmQG1vLYX59afqdVLvnkTN1vTEYtj
- Ví lớn nhất #5: https://solscan.io/account/D4DdxF98ENJFtqMbXwNJ9WuxTYqds34myGivWVGqRFpq
- Giao dịch minh hoạ #1: https://solscan.io/tx/3eVA2PZK4xgL3J5UUzzxpEULEkSkkVJKv8f36MnhgaiHH1RrrXkKZ85Ue7LEXN6AxRjJj6NhcDgP59V7B7EUBg8S
- Giao dịch minh hoạ #2: https://solscan.io/tx/irr58v3craMvVErARt5SDY6N3vdefitoxUCqxBoBje2u74sx25Cvzos4PG9wpN4ffojE1zn62PfVn7vFGH3oTQZ
- Giao dịch minh hoạ #3: https://solscan.io/tx/rqFzi63rzXxbecB6HausSmTyspyn3qjX3yKk8q94XGpJ8UWjsVaoAAvYy1GVDet1GpRyGRFR8pVrT5zq11u3dFy
- Giao dịch minh hoạ #4: https://solscan.io/tx/4hyRfx4etYCxZCKmrYqdrnUNHcWnkQfjMoxopjG2rkcq7ve5WGE774zdfWRLMcSJAqypXVDxwNEHtsRMRPrZwCuX
- Giao dịch minh hoạ #5: https://solscan.io/tx/kkxTdFGn15Pb5BhHaLmdkP3oD9RB6sCSKYAZk7sdfnnCShByJhP6eb2zEVFADKdqjKw1ZoPz82fbJiwXmwVZr3n

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
