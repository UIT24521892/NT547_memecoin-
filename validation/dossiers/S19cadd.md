# Hồ sơ S19cadd

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v2 (v2)
- Token: `0x66666a77dbaa61d18112edf6ecdbc0010f6d43d3`
- Pool: `0x206fc64a3bd82802f055792a09d302e8a0bcf208`
- Cutoff của token: 2026-06-25 (hết ngày UTC); ngày/khung cần xem: 2026-06-25 (cửa sổ 2026-06-19 .. trước 2026-06-26)
- Dữ kiện ban đầu: Cutoff 2026-06-25; cửa sổ của ca 2026-06-19 đến 2026-06-25; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +12.3%; swap đã thu trong cửa sổ: 119 log (119 giao dịch duy nhất), 71 ví duy nhất, tỷ lệ log mua 0.51

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-18 | 1.685e-06 | 1.43e-05 | 1.685e-06 | 3.518e-06 | n/a | 13,265 | n/a |  |
| 2026-06-19 | 3.518e-06 | 6.219e-06 | 3.043e-06 | 3.587e-06 | +2.0% | 3,330 | -74.9% |  |
| 2026-06-20 | 3.587e-06 | 3.587e-06 | 2.505e-06 | 3.286e-06 | -8.4% | 797 | -76.1% |  |
| 2026-06-21 | 3.286e-06 | 3.286e-06 | 2.897e-06 | 3.117e-06 | -5.2% | 399 | -49.9% |  |
| 2026-06-22 | 3.117e-06 | 6.901e-06 | 3.117e-06 | 5.401e-06 | +73.3% | 2,458 | +515.7% |  |
| 2026-06-23 | 5.401e-06 | 5.401e-06 | 4.53e-06 | 5.097e-06 | -5.6% | 255 | -89.6% |  |
| 2026-06-24 | 5.097e-06 | 5.097e-06 | 3.735e-06 | 3.735e-06 | -26.7% | 335 | +31.5% |  |
| 2026-06-25 | 3.735e-06 | 6.162e-06 | 3.735e-06 | 4.027e-06 | +7.8% | 969 | +189.4% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-19 đến hết 2026-06-25 (UTC). Swap đã thu của pool phủ 2026-06-19 00:47 .. 2026-06-25 21:14 UTC (119 swap).

- Số log swap: 119 (119 giao dịch duy nhất; mua 61, bán 58; tỷ lệ log mua 0.51); số ví duy nhất: 71. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 2.57 / bán 2.454 WETH (tỷ lệ volume mua 0.51); 3 ví lớn nhất chiếm 17% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-06-19 | 51 | 51 | 35 | 0.49 | 1.964 |
| 2026-06-20 | 19 | 19 | 15 | 0.42 | 0.4637 |
| 2026-06-21 | 8 | 8 | 5 | 0.62 | 0.2311 |
| 2026-06-22 | 20 | 20 | 15 | 0.65 | 1.407 |
| 2026-06-23 | 5 | 5 | 5 | 0.40 | 0.1534 |
| 2026-06-24 | 4 | 4 | 4 | 0.25 | 0.2017 |
| 2026-06-25 | 12 | 12 | 10 | 0.58 | 0.6032 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0x8dca…a335`](https://etherscan.io/address/0x8dcaa7132d513963adcc2aadb30180de7f09a335) | 2 | 2 | 0.1292 | 0.1964 | -0.06715 | 0.66 | 6.5% |
| [`0xe004…64c1`](https://etherscan.io/address/0xe00456d3af6e9b8715a9c29c88c1932983e064c1) | 1 | 1 | 0.1176 | 0.1635 | -0.04586 | 0.72 | 5.6% |
| [`0x1e4f…9489`](https://etherscan.io/address/0x1e4f320852122d550f51226ffd95dc1b3dbb9489) | 1 | 1 | 0.1485 | 0.118 | 0.03053 | 0.79 | 5.3% |
| [`0x316a…0291`](https://etherscan.io/address/0x316abd8be8b899559d0ed921f8d42f15ef070291) | 1 | 1 | 0.1382 | 0.09564 | 0.04261 | 0.69 | 4.7% |
| [`0x5aa5…edc1`](https://etherscan.io/address/0x5aa5233cff0d9a034803cecf70b5a41e8b65edc1) | 3 | 3 | 0.1089 | 0.1083 | 0.0006284 | 0.99 | 4.3% |
| [`0x892f…ba22`](https://etherscan.io/address/0x892fd5b6bc4f0d1aed7603ff80bd8806677fba22) | 1 | 0 | 0.2 | 0 | 0.2 | 0.00 | 4.0% |
| [`0xf2e9…9c11`](https://etherscan.io/address/0xf2e9415ffbba0144744a7354dbb4262998719c11) | 1 | 1 | 0.0891 | 0.1028 | -0.01368 | 0.87 | 3.8% |
| [`0x25fb…dd41`](https://etherscan.io/address/0x25fba623fc8cb02b5494c454231e4e28239edd41) | 3 | 2 | 0.08156 | 0.1089 | -0.02739 | 0.75 | 3.8% |
| [`0x56a0…34df`](https://etherscan.io/address/0x56a0795c935e882580497850fbcfd549f12d34df) | 1 | 1 | 0.08415 | 0.1032 | -0.01907 | 0.82 | 3.7% |
| [`0x7006…3793`](https://etherscan.io/address/0x70068539fdf79e3bae695b319a0a1e631a5d3793) | 2 | 2 | 0.08 | 0.07834 | 0.001655 | 0.98 | 3.2% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-25, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 1, burn 0; LP đã burn / đã mint = 0%; phần LP của creator 0%, của địa chỉ burn 100.00%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 1 (mint 1, burn 0); khoảng phủ 2026-06-18 14:18 .. 2026-06-18 14:18 UTC; hiển thị đủ 1 sự kiện. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-06-18 14:18 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 697000000000000000 | 660000000000000000 | [tx](https://etherscan.io/tx/0x1535e626b319a9921dc5867503d0bdbeb9727f6cf0033a600919ecad26582ded) |

## Holder tại cutoff

Snapshot tại 2026-06-25 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 57 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 32.8% tổng số dư đã dựng; top-1 7.5% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0x206f…f208`](https://etherscan.io/address/0x206fc64a3bd82802f055792a09d302e8a0bcf208) | 43.10% | pool,contract |
| [`0x892f…ba22`](https://etherscan.io/address/0x892fd5b6bc4f0d1aed7603ff80bd8806677fba22) | 7.50% | - |
| [`0x8bd9…c146`](https://etherscan.io/address/0x8bd90b5ab62ee85cbd6f88ba74dc3a970ad7c146) | 4.54% | - |
| [`0x42d6…4ea0`](https://etherscan.io/address/0x42d61af2e0fc44da586c8ce7744766a67a104ea0) | 3.09% | - |
| [`0xc5ce…ad0a`](https://etherscan.io/address/0xc5ce0a8cc92a23600f3b9951d11f0aaef043ad0a) | 3.08% | - |
| [`0x1e24…b20f`](https://etherscan.io/address/0x1e24c3fb13e1b5c348c76bda4ac0d9c6df28b20f) | 3.00% | - |
| [`0x763c…f4a0`](https://etherscan.io/address/0x763ccacd0ecd63a902c07b7ddbd828c4d6f5f4a0) | 2.94% | - |
| [`0x0d42…7438`](https://etherscan.io/address/0x0d42ef1d088d412b1945bc36e1f7961a280d7438) | 2.33% | - |

## Creator

- Creator: [`0x99d3…8f55`](https://etherscan.io/address/0x99d35cb5f89e783396b94af16c16dbaf39078f55); deploy lúc 2026-06-18 14:14 UTC; giao dịch tạo [tx](https://etherscan.io/tx/0x6fe2b984304123ead6ebf8a86e0862a5f7181bf719ed6860304ff4899b11d7c6)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://etherscan.io/token/0x66666a77dbaa61d18112edf6ecdbc0010f6d43d3
- Pool: https://etherscan.io/address/0x206fc64a3bd82802f055792a09d302e8a0bcf208
- Ví lớn nhất #1: https://etherscan.io/address/0x8dcaa7132d513963adcc2aadb30180de7f09a335
- Ví lớn nhất #2: https://etherscan.io/address/0xe00456d3af6e9b8715a9c29c88c1932983e064c1
- Ví lớn nhất #3: https://etherscan.io/address/0x1e4f320852122d550f51226ffd95dc1b3dbb9489
- Ví lớn nhất #4: https://etherscan.io/address/0x316abd8be8b899559d0ed921f8d42f15ef070291
- Ví lớn nhất #5: https://etherscan.io/address/0x5aa5233cff0d9a034803cecf70b5a41e8b65edc1
- Giao dịch minh hoạ #1: https://etherscan.io/tx/0x94dce7723589a255311974a9028957bea9a00c4dbda2e5a87de7dd9a9279ea90
- Giao dịch minh hoạ #2: https://etherscan.io/tx/0x66020ec2ae5813383f89007d4ef54828e96a61eb05efd62b55d9597286c69805
- Giao dịch minh hoạ #3: https://etherscan.io/tx/0xc729e1c54dcff833010d93ad048b5f8f2818a0df1c78a1cd57b366d2b12cd873
- Giao dịch minh hoạ #4: https://etherscan.io/tx/0xd6fb82126e3552b9bb0730234cb9b26d3689a9753b6f56ad89e4c82efdca84e1
- Giao dịch minh hoạ #5: https://etherscan.io/tx/0x91facdc7606fa64b537f0cb5bc07bb6fefabc92d6d6793479817ee1e47397549

## Dữ liệu không có / hạn chế

- (không có mục nào thiếu)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
