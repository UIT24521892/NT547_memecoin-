# Hồ sơ S7f1d4a

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v2 (v2)
- Token: `0xb2894d9316f04adeee6e9ea73a8c09ceca2bfda8`
- Pool: `0x64be1010616b30878995e635699fbf21be255328`
- Cutoff của token: 2026-08-24 (hết ngày UTC); ngày/khung cần xem: 2026-08-24 (cửa sổ 2026-08-18 .. trước 2026-08-25)
- Dữ kiện ban đầu: Cutoff 2026-08-24; cửa sổ của ca 2026-08-18 đến 2026-08-24; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +337.2%; swap đã thu trong cửa sổ: 176 log (172 giao dịch duy nhất), 65 ví duy nhất, tỷ lệ log mua 0.54

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-08-17 | 1.482e-09 | 3.804e-09 | 1.482e-09 | 2.608e-09 | n/a | 1,822 | n/a |  |
| 2026-08-18 | 2.608e-09 | 2.608e-09 | 8.994e-10 | 1.23e-09 | -52.9% | 834 | -54.2% |  |
| 2026-08-19 | 1.23e-09 | 1.951e-09 | 1.195e-09 | 1.195e-09 | -2.8% | 567 | -32.0% |  |
| 2026-08-20 | 1.195e-09 | 8.588e-09 | 1.195e-09 | 4.296e-09 | +259.7% | 5,956 | +950.2% |  |
| 2026-08-21 | 4.296e-09 | 7.57e-09 | 4.296e-09 | 4.891e-09 | +13.8% | 2,190 | -63.2% |  |
| 2026-08-22 | 4.891e-09 | 4.891e-09 | 4.079e-09 | 4.8e-09 | -1.9% | 441 | -79.9% |  |
| 2026-08-23 | 4.8e-09 | 6.94e-09 | 4.254e-09 | 5.673e-09 | +18.2% | 986 | +123.7% |  |
| 2026-08-24 | 5.673e-09 | 5.673e-09 | 5.375e-09 | 5.375e-09 | -5.2% | 37 | -96.3% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-08-18 đến hết 2026-08-24 (UTC). Swap đã thu của pool phủ 2026-08-18 01:35 .. 2026-08-24 21:24 UTC (176 swap).

- Số log swap: 176 (172 giao dịch duy nhất; mua 95, bán 81; tỷ lệ log mua 0.54); số ví duy nhất: 65. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 2.556 / bán 2.36 WETH (tỷ lệ volume mua 0.52); 3 ví lớn nhất chiếm 30% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-08-18 | 16 | 12 | 12 | 0.31 | 0.4398 |
| 2026-08-19 | 22 | 22 | 9 | 0.64 | 0.2946 |
| 2026-08-20 | 84 | 84 | 38 | 0.61 | 2.65 |
| 2026-08-21 | 30 | 30 | 13 | 0.57 | 0.9262 |
| 2026-08-22 | 6 | 6 | 6 | 0.17 | 0.1823 |
| 2026-08-23 | 17 | 17 | 14 | 0.41 | 0.4081 |
| 2026-08-24 | 1 | 1 | 1 | 0.00 | 0.01476 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0xf341…15c4`](https://etherscan.io/address/0xf341010d202ff7d04f7d0f1ab4079f56c30315c4) | 4 | 5 | 0.2883 | 0.4293 | -0.141 | 0.67 | 14.6% |
| [`0x3250…0fd8`](https://etherscan.io/address/0x3250b6b68dd132c81c40068307e76f59959f0fd8) | 4 | 4 | 0.2189 | 0.1732 | 0.04565 | 0.79 | 8.0% |
| [`0xa4d0…2276`](https://etherscan.io/address/0xa4d06587e0e9edbff5a1d2b59d40608038bc2276) | 3 | 3 | 0.2193 | 0.1665 | 0.05283 | 0.76 | 7.8% |
| [`0xf051…25be`](https://etherscan.io/address/0xf0514556da55d07da9227ba8d2d27d71238e25be) | 10 | 9 | 0.09203 | 0.1626 | -0.07055 | 0.57 | 5.2% |
| [`0x0e72…563a`](https://etherscan.io/address/0x0e724d66a9417be196bf97973e7bd7b079a4563a) | 1 | 1 | 0.099 | 0.09847 | 0.0005333 | 0.99 | 4.0% |
| [`0xe0f9…e836`](https://etherscan.io/address/0xe0f962570f31d2897e3595f74cf31975b544e836) | 2 | 2 | 0.06965 | 0.1118 | -0.04214 | 0.62 | 3.7% |
| [`0x31db…999a`](https://etherscan.io/address/0x31db69c439bdd0e615c6cbfe1caabf888bca999a) | 1 | 1 | 0.099 | 0.07987 | 0.01913 | 0.81 | 3.6% |
| [`0x7679…2d25`](https://etherscan.io/address/0x767905d4df775fda54d7ccea6ac8dca5fde42d25) | 0 | 1 | 0 | 0.1681 | -0.1681 | 0.00 | 3.4% |
| [`0x191b…f718`](https://etherscan.io/address/0x191b5cdf791a0f6d770c479fbba393a8be61f718) | 2 | 3 | 0.04455 | 0.08366 | -0.03911 | 0.53 | 2.6% |
| [`0x1111…3911`](https://etherscan.io/address/0x11111215b72e894c60f24e91ac2c8ccb1d373911) | 6 | 6 | 0.0515 | 0.05614 | -0.004641 | 0.92 | 2.2% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-24, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 1, burn 0; LP đã burn / đã mint = 0%; phần LP của creator 0%, của địa chỉ burn 100.00%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 1 (mint 1, burn 0); khoảng phủ 2026-08-17 07:26 .. 2026-08-17 07:26 UTC; hiển thị đủ 1 sự kiện. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-08-17 07:26 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 664200000000000000000 | 500000000000000000 | [tx](https://etherscan.io/tx/0x8247871e76b80baba8eab8b00919ba962872bd11ed8d644aa0d7a48121995eea) |

## Holder tại cutoff

Snapshot tại 2026-08-24 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 31 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 40.6% tổng số dư đã dựng; top-1 5.2% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0x64be…5328`](https://etherscan.io/address/0x64be1010616b30878995e635699fbf21be255328) | 39.88% | pool,contract |
| [`0xb5ef…4b79`](https://etherscan.io/address/0xb5ef51c522ac90ed48ed3bda5af40ae1ca824b79) | 5.24% | - |
| [`0x9d5c…7426`](https://etherscan.io/address/0x9d5c2c8e4a9d91f1a4e4272333e8c26dfa5e7426) | 4.38% | - |
| [`0x8f77…93c6`](https://etherscan.io/address/0x8f7732249607d3d9de7bb4f4072bed50fa8f93c6) | 4.36% | - |
| [`0x5bd8…9d93`](https://etherscan.io/address/0x5bd8e834459259c529817cd4b0fb2fcc53c79d93) | 4.29% | - |
| [`0x7f83…f284`](https://etherscan.io/address/0x7f833b81de266628b76be6dbc844230c54d1f284) | 4.19% | - |
| [`0x8f58…83ca`](https://etherscan.io/address/0x8f58efd6d87aeab892332e7ddbd25a588b8a83ca) | 4.19% | - |
| [`0x9507…e00e`](https://etherscan.io/address/0x9507bbf8c8a4d950811f867c651c1765eb1ae00e) | 4.00% | - |

## Creator

- Creator: [`0x7679…2d25`](https://etherscan.io/address/0x767905d4df775fda54d7ccea6ac8dca5fde42d25); deploy lúc 2026-08-17 06:44 UTC; giao dịch tạo [tx](https://etherscan.io/tx/0xd540140cf49ebafc71a78c024ac62c78f83c5cf54b523198ae4bd4890baecf1d)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://etherscan.io/token/0xb2894d9316f04adeee6e9ea73a8c09ceca2bfda8
- Pool: https://etherscan.io/address/0x64be1010616b30878995e635699fbf21be255328
- Ví lớn nhất #1: https://etherscan.io/address/0xf341010d202ff7d04f7d0f1ab4079f56c30315c4
- Ví lớn nhất #2: https://etherscan.io/address/0x3250b6b68dd132c81c40068307e76f59959f0fd8
- Ví lớn nhất #3: https://etherscan.io/address/0xa4d06587e0e9edbff5a1d2b59d40608038bc2276
- Ví lớn nhất #4: https://etherscan.io/address/0xf0514556da55d07da9227ba8d2d27d71238e25be
- Ví lớn nhất #5: https://etherscan.io/address/0x0e724d66a9417be196bf97973e7bd7b079a4563a
- Giao dịch minh hoạ #1: https://etherscan.io/tx/0xd0d937a51a6c538320f79c42572772ab98cfa47b9e6c2eaf782325f8a517cfb8
- Giao dịch minh hoạ #2: https://etherscan.io/tx/0x40189c1cf9770cb36742daba52afb854aa86a0fa14538da010344e21444c1d31
- Giao dịch minh hoạ #3: https://etherscan.io/tx/0x0862b30541d8c9698c9295b998993c61f67290eb47fd0f9eaf1d2a8387aafe64
- Giao dịch minh hoạ #4: https://etherscan.io/tx/0x27a8a90aff29c27ad7ba72ccf606c34aec7fb81dbaab37b36de9662ab7c0a129
- Giao dịch minh hoạ #5: https://etherscan.io/tx/0xc208fa72a7004b8f33db3299a4e25439b4c60130b592b533d9e2eafc283dadd3

## Dữ liệu không có / hạn chế

- (không có mục nào thiếu)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
