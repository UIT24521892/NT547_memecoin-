# Hồ sơ Sad08f9

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: raydium
- Token: `CzLSujWBLFsSjncfkh59rUFqvafWcY5tzedWJSuypump`
- Pool: `9Tb2ohu5P16BpBarqd3N27WnkF51Ukfs8Z1GzzLDxVZW`
- Cutoff của token: 2026-06-21 (hết ngày UTC); ngày/khung cần xem: 2026-06-21 (cửa sổ 2026-06-15 .. trước 2026-06-22)
- Dữ kiện ban đầu: Cutoff 2026-06-21; cửa sổ của ca 2026-06-15 đến 2026-06-21; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -18.3%; swap đã thu trong cửa sổ: 4261 log (4261 giao dịch duy nhất), 642 ví duy nhất, tỷ lệ log mua 0.51

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-12 | 0.0133 | 0.01357 | 0.01302 | 0.01324 | -0.4% | 75,254 | +0.4% |  |
| 2026-06-13 | 0.01324 | 0.01397 | 0.01314 | 0.01372 | +3.6% | 84,303 | +12.0% |  |
| 2026-06-14 | 0.01372 | 0.01405 | 0.01324 | 0.01398 | +1.9% | 46,493 | -44.9% |  |
| 2026-06-15 | 0.01398 | 0.01484 | 0.01394 | 0.01429 | +2.2% | 127,970 | +175.2% |  |
| 2026-06-16 | 0.01429 | 0.01438 | 0.01374 | 0.014 | -2.0% | 58,349 | -54.4% |  |
| 2026-06-17 | 0.014 | 0.01431 | 0.01359 | 0.01382 | -1.3% | 52,743 | -9.6% |  |
| 2026-06-18 | 0.01382 | 0.01398 | 0.01295 | 0.01341 | -2.9% | 66,614 | +26.3% |  |
| 2026-06-19 | 0.01341 | 0.0135 | 0.01307 | 0.01317 | -1.8% | 29,635 | -55.5% |  |
| 2026-06-20 | 0.01317 | 0.01359 | 0.013 | 0.01351 | +2.5% | 47,623 | +60.7% |  |
| 2026-06-21 | 0.01351 | 0.01429 | 0.01343 | 0.01362 | +0.8% | 96,023 | +101.6% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-15 đến hết 2026-06-21 (UTC). Swap đã thu của pool phủ 2026-06-15 00:00 .. 2026-06-21 23:36 UTC (4,261 swap).

- Số log swap: 4261 (4261 giao dịch duy nhất; mua 2167, bán 2094; tỷ lệ log mua 0.51); số ví duy nhất: 642. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 3243 / bán 3436 SOL (tỷ lệ volume mua 0.49); 3 ví lớn nhất chiếm 75% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-06-15 | 1003 | 1003 | 167 | 0.43 | 1761 |
| 2026-06-16 | 513 | 513 | 141 | 0.56 | 792.3 |
| 2026-06-17 | 527 | 527 | 239 | 0.65 | 736.6 |
| 2026-06-18 | 480 | 480 | 116 | 0.36 | 959.6 |
| 2026-06-19 | 565 | 565 | 120 | 0.67 | 437.5 |
| 2026-06-20 | 507 | 507 | 107 | 0.49 | 673.9 |
| 2026-06-21 | 666 | 666 | 109 | 0.46 | 1318 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`CreQJ2…bNft`](https://solscan.io/account/CreQJ2t94QK5dsxUZGXfPJ8Nx7wA9LHr5chxjSMkbNft) | 278 | 252 | 2110 | 1880 | 230 | 0.89 | 59.7% |
| [`4GQeEy…zVqS`](https://solscan.io/account/4GQeEya6ZTwvXre4Br6ZfDyfe2WQMkcDz2QbkJZazVqS) | 131 | 117 | 310.3 | 282.1 | 28.17 | 0.91 | 8.9% |
| [`FJx61b…Rm6G`](https://solscan.io/account/FJx61bqznoVfVDFoujYGgJoJsJq4DxDQ8K3YG5kgRm6G) | 85 | 334 | 88.87 | 332.2 | -243.3 | 0.27 | 6.3% |
| [`8StkTM…uyGD`](https://solscan.io/account/8StkTM9BXnsWwWcbihCL8pUn9xBePvjQfXHqTkNjuyGD) | 25 | 14 | 149.2 | 88.01 | 61.19 | 0.59 | 3.6% |
| [`EXp6PK…cPTq`](https://solscan.io/account/EXp6PKDFLdF2cgXo45PV4urwbu1cXv9rV48JhoxWcPTq) | 0 | 1 | 0 | 160.1 | -160.1 | 0.00 | 2.4% |
| [`FG8LEP…Q75j`](https://solscan.io/account/FG8LEP14GKw6ADNcqNHhVLNLuyMiJJFjzLrbiUEVQ75j) | 7 | 12 | 18.55 | 84.53 | -65.98 | 0.22 | 1.5% |
| [`FrhLfj…5oMN`](https://solscan.io/account/FrhLfj81LRpMR3EwSSCGPzHmxsnoq8h628ne68vK5oMN) | 16 | 21 | 43.25 | 54.55 | -11.3 | 0.79 | 1.5% |
| [`6xUxvr…CXWU`](https://solscan.io/account/6xUxvr8BFfaao9Soirpyg3S1sXdxngoDVXuUJZLUCXWU) | 6 | 3 | 58.75 | 28.62 | 30.13 | 0.49 | 1.3% |
| [`GJvewf…T4YA`](https://solscan.io/account/GJvewfRjqTUPtx6WsBSUnaFbdgXwgXnWfpDyLm65T4YA) | 9 | 2 | 50.85 | 11.69 | 39.16 | 0.23 | 0.9% |
| [`gasBid…Qst6`](https://solscan.io/account/gasBidSWW5zmwXs3gn8TG2ijzKkrwpyM7ucwjgDQst6) | 2 | 122 | 1.176 | 54.97 | -53.79 | 0.02 | 0.8% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-21, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa xác định creator của token này.

## Link explorer

- Token: https://solscan.io/token/CzLSujWBLFsSjncfkh59rUFqvafWcY5tzedWJSuypump
- Pool: https://solscan.io/account/9Tb2ohu5P16BpBarqd3N27WnkF51Ukfs8Z1GzzLDxVZW
- Ví lớn nhất #1: https://solscan.io/account/CreQJ2t94QK5dsxUZGXfPJ8Nx7wA9LHr5chxjSMkbNft
- Ví lớn nhất #2: https://solscan.io/account/4GQeEya6ZTwvXre4Br6ZfDyfe2WQMkcDz2QbkJZazVqS
- Ví lớn nhất #3: https://solscan.io/account/FJx61bqznoVfVDFoujYGgJoJsJq4DxDQ8K3YG5kgRm6G
- Ví lớn nhất #4: https://solscan.io/account/8StkTM9BXnsWwWcbihCL8pUn9xBePvjQfXHqTkNjuyGD
- Ví lớn nhất #5: https://solscan.io/account/EXp6PKDFLdF2cgXo45PV4urwbu1cXv9rV48JhoxWcPTq
- Giao dịch minh hoạ #1: https://solscan.io/tx/LZiA5e368NHtR4DQAiD8JTSXxZryQsTHAJLjBWksuYNhvTtpDncHGA2JxdcuL93Rkq8rGWfpuhtF5DRZdVTns95
- Giao dịch minh hoạ #2: https://solscan.io/tx/2LoFmpnchJj6zoMsZcXVZvZeLWTKBRLj8pL3hxFKGZV4ySxjMfNNQmWjYkgDzMc8X5NBGvMNhWb9ER9yqJFm1VsC
- Giao dịch minh hoạ #3: https://solscan.io/tx/3BczjhqCaVM9ccQrUK3SnTWdej6o1BKCJzTsub7vDGni5RoRCPQGkAuUqFgMrf6MWZGDYzmnx8ExPRqh2jSEtiXP
- Giao dịch minh hoạ #4: https://solscan.io/tx/4WKK633reHQXiAhCyVJTz5yCCs9MTxZ7kbhv7L2xtRKzg11MgZU5CXs9feXWwuWUjDzQFaNHL5h3vVYzGwhjrhYK
- Giao dịch minh hoạ #5: https://solscan.io/tx/5XNt3cqHrzvNEq4vgLtwzgicQp2rvNFvfnha4yKTZ786n1q2AzQXKVy7c8KA2R1oFmcMd4FkQdua5gfyLch4Dpcq

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot (chưa dựng cho token này)
- creator Solana

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
