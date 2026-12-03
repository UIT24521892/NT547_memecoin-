# Hồ sơ Sfc7c75

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `BJb7vDusXmgMGLSYgLmhQNPNuHwVTBKxDcoYodk9pump`
- Pool: `52E4d6nGGgh3j5hVHhaGmxWVTUCvZ3Anooqp4FXkfGR3`
- Cutoff của token: 2026-07-04 (hết ngày UTC); ngày/khung cần xem: 2026-07-04 (cửa sổ 2026-07-04 .. trước 2026-07-05)
- Dữ kiện ban đầu: Cutoff 2026-07-04; cửa sổ của ca 2026-07-04 đến 2026-07-04; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -98.4%; swap đã thu trong cửa sổ: 17 log (17 giao dịch duy nhất), 6 ví duy nhất, tỷ lệ log mua 0.53

## Câu hỏi cần trả lời

Trong ngày của ca, vài ví có mua và bán lượng gần bằng nhau (mục "Top ví theo volume", cột cân bằng mua/bán) không? Các ví đó lặp lại ở nhiều ngày, hay là ví lâu đời giao dịch nhiều token (market maker/bot)? Có cùng nguồn cấp vốn không (explorer, trang ví)? Loại trừ giải thích hợp lệ ở codebook Mục 4.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-30 | 0.001162 | 0.001268 | 4.094e-05 | 4.094e-05 | -96.5% | 365,392 | -63.1% |  |
| 2026-07-01 | 4.094e-05 | 4.258e-05 | 2.335e-05 | 2.393e-05 | -41.6% | 2,707 | -99.3% |  |
| 2026-07-02 | 2.393e-05 | 2.424e-05 | 2.276e-05 | 2.276e-05 | -4.9% | 343 | -87.3% |  |
| 2026-07-03 | 2.276e-05 | 2.276e-05 | 2.252e-05 | 2.252e-05 | -1.0% | 42 | -87.7% |  |
| 2026-07-04 | 2.252e-05 | 2.433e-05 | 2.252e-05 | 2.373e-05 | +5.4% | 254 | +505.6% | cutoff, cửa sổ ca |
| 2026-07-05 | 2.373e-05 | 2.373e-05 | 2.307e-05 | 2.337e-05 | -1.5% | 39 | -84.8% |  |
| 2026-07-06 | 2.337e-05 | 2.398e-05 | 2.337e-05 | 2.366e-05 | +1.2% | 60 | +54.2% |  |
| 2026-07-07 | 2.366e-05 | 2.366e-05 | 2.18e-05 | 2.196e-05 | -7.2% | 340 | +470.4% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-07-04 đến hết 2026-07-04 (UTC). Swap đã thu của pool phủ 2026-06-28 00:00 .. 2026-07-04 20:18 UTC (38,078 swap).

- Số log swap: 17 (17 giao dịch duy nhất; mua 9, bán 8; tỷ lệ log mua 0.53); số ví duy nhất: 6. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 2.539 / bán 0.5716 SOL (tỷ lệ volume mua 0.82); 3 ví lớn nhất chiếm 96% volume

### Top 6 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`2w5HZR…5AR5`](https://solscan.io/account/2w5HZRNzJHKa4eRGw3EypSUxU6KXLoA9Aqm3j6dH5AR5) | 1 | 0 | 1.778 | 0 | 1.778 | 0.00 | 57.2% |
| [`2tgUbS…JUvY`](https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY) | 5 | 5 | 0.5032 | 0.503 | 0.0002278 | 1.00 | 32.3% |
| [`H4ZCS2…21mv`](https://solscan.io/account/H4ZCS2JPL24cDshjaijLiSAox3JsBLfQN8eSK6fB21mv) | 1 | 0 | 0.2163 | 0 | 0.2163 | 0.00 | 7.0% |
| [`8M3QAW…iFwg`](https://solscan.io/account/8M3QAWHi99NDMekY28zjdjjFChG7ebb3L9EoCZRiFwg) | 1 | 1 | 0.03951 | 0.0395 | 1.795e-05 | 1.00 | 2.5% |
| [`GvMdrN…3RZm`](https://solscan.io/account/GvMdrNhuZMm4Hz8m4dzxRnvTyt2t6EWK6fEDD1NG3RZm) | 0 | 1 | 0 | 0.02688 | -0.02688 | 0.00 | 0.9% |
| [`eJLPuR…jHEB`](https://solscan.io/account/eJLPuRWht4aMEwXJgwqve2PQAEvvPvpWnDMW4UajHEB) | 1 | 1 | 0.002182 | 0.002211 | -2.855e-05 | 0.99 | 0.1% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-04, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`reject`, lý do: history_gap;supply_mismatch;holder_balance_mismatch). Xem tab Holders của token trên explorer.

## Creator

- Creator (ví ký giao dịch tạo mint): [`CDFWNG…JKJq`](https://solscan.io/account/CDFWNGxteCxyCmPnmts9U6ZLXHM66YZbBB8HXyeYJKJq); thời điểm tạo 2026-06-27 20:18 UTC; số người ký 5; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/3xZrpwFATxT7xhNX94ZvrQuHW25U3wmJYPANdFJzYqNR33h1RHizfMzStqviQhcGVbXAWZjAaWPuRdZjFCCPCBNi)

## Link explorer

- Token: https://solscan.io/token/BJb7vDusXmgMGLSYgLmhQNPNuHwVTBKxDcoYodk9pump
- Pool: https://solscan.io/account/52E4d6nGGgh3j5hVHhaGmxWVTUCvZ3Anooqp4FXkfGR3
- Ví lớn nhất #1: https://solscan.io/account/2w5HZRNzJHKa4eRGw3EypSUxU6KXLoA9Aqm3j6dH5AR5
- Ví lớn nhất #2: https://solscan.io/account/2tgUbS9UMoQD6GkDZBiqKYCURnGrSb6ocYwRABrSJUvY
- Ví lớn nhất #3: https://solscan.io/account/H4ZCS2JPL24cDshjaijLiSAox3JsBLfQN8eSK6fB21mv
- Ví lớn nhất #4: https://solscan.io/account/8M3QAWHi99NDMekY28zjdjjFChG7ebb3L9EoCZRiFwg
- Ví lớn nhất #5: https://solscan.io/account/GvMdrNhuZMm4Hz8m4dzxRnvTyt2t6EWK6fEDD1NG3RZm
- Giao dịch minh hoạ #1: https://solscan.io/tx/5NPmxsfVH4utA3qmc1n9M8JuM3S943r3zbzGgX4ChUjx5rxZK714K2toqp15upobH22fzs6a2jxagxNccSYLxp7i
- Giao dịch minh hoạ #2: https://solscan.io/tx/53dG9b7minta3Q4UYst3ftNY98NEx49DBeUGwWSPYmAxx2vU51ZgySLxkfBy1TaC77GP5RUXpbrWUTNW8w7mNwHG
- Giao dịch minh hoạ #3: https://solscan.io/tx/4ophCuDGHRv6LdEvwo8bNS2T8QELJUMQWQYX1kB5vogDyZ7xiRMCGYPvz5bRSAdFjMvqES2W6tHvs7Vq4QWogLgi
- Giao dịch minh hoạ #4: https://solscan.io/tx/2XbvZg9ynZP36udkFK7QxodeWWcBqDjQuECHWufFtpLWAWVFPNLQi15aCwhffa8FKn1fsSXaiKf6VuUNf6rH29uU
- Giao dịch minh hoạ #5: https://solscan.io/tx/5essVqB3fKVC5cNj1KFDEhKL984McwnBwpT2PNFb9En5LZg7FKCvEsvE1Gx2HMUoiixoay3aTiRRgtE19FwZ6Nzg

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot không dùng được (history_gap;supply_mismatch;holder_balance_mismatch)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
