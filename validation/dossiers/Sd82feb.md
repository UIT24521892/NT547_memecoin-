# Hồ sơ Sd82feb

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v2 (v2)
- Token: `0x07f2ea62cf15456ad9ae7038bc6be56cc5eb31db`
- Pool: `0x3da00f07d2516b1fc21502765dec2c87d3460e7e`
- Cutoff của token: 2026-06-26 (hết ngày UTC); ngày/khung cần xem: 2026-06-26 (cửa sổ 2026-06-20 .. trước 2026-06-27)
- Dữ kiện ban đầu: Cutoff 2026-06-26; cửa sổ của ca 2026-06-20 đến 2026-06-26; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -99.6%; swap đã thu trong cửa sổ: 7939 log (7939 giao dịch duy nhất), 3217 ví duy nhất, tỷ lệ log mua 0.61

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-18 | 1.779e-06 | 0.0005162 | 1.779e-06 | 0.0005021 | n/a | 358,961 | n/a |  |
| 2026-06-19 | 0.0005021 | 0.001439 | 0.000209 | 0.0007522 | +49.8% | 1,376,344 | +283.4% |  |
| 2026-06-20 | 0.0007522 | 0.001108 | 0.0003436 | 0.0004272 | -43.2% | 1,399,987 | +1.7% |  |
| 2026-06-21 | 0.0004272 | 0.001022 | 0.0002129 | 0.0003717 | -13.0% | 1,449,777 | +3.6% |  |
| 2026-06-22 | 0.0003717 | 0.0005879 | 3.537e-06 | 3.79e-06 | -99.0% | 610,614 | -57.9% |  |
| 2026-06-23 | 3.79e-06 | 3.801e-06 | 3.599e-06 | 3.614e-06 | -4.6% | 15 | -100.0% |  |
| 2026-06-24 | 3.614e-06 | 3.665e-06 | 3.614e-06 | 3.665e-06 | +1.4% | 5 | -67.1% |  |
| 2026-06-26 | 3.665e-06 | 3.665e-06 | 3.345e-06 | 3.345e-06 | -8.7% | 2,899 | +58241.8% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-20 đến hết 2026-06-26 (UTC). Swap đã thu của pool phủ 2026-06-20 00:00 .. 2026-06-26 03:42 UTC (7,939 swap).

- Số log swap: 7939 (7939 giao dịch duy nhất; mua 4856, bán 3083; tỷ lệ log mua 0.61); số ví duy nhất: 3217. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 991.4 / bán 1014 WETH (tỷ lệ volume mua 0.49); 3 ví lớn nhất chiếm 0% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-06-20 | 3064 | 3064 | 1985 | 0.61 | 812.5 |
| 2026-06-21 | 3489 | 3489 | 1819 | 0.61 | 839.8 |
| 2026-06-22 | 1379 | 1379 | 800 | 0.63 | 351 |
| 2026-06-23 | 5 | 5 | 3 | 0.20 | 0.00904 |
| 2026-06-24 | 1 | 1 | 1 | 1.00 | 0.002961 |
| 2026-06-26 | 1 | 1 | 1 | 0.00 | 1.89 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0x95be…5781`](https://etherscan.io/address/0x95bebc8625c119fb2e2b86e0488d6cdd68ea5781) | 3 | 1 | 0.302 | 3.068 | -2.766 | 0.10 | 0.2% |
| [`0x0861…41fd`](https://etherscan.io/address/0x08611e1060b2a83c31dd930f93d2fe99dcc841fd) | 3 | 1 | 1.435 | 1.69 | -0.2558 | 0.85 | 0.2% |
| [`0xe102…d8c6`](https://etherscan.io/address/0xe102cb813fe379bfee6cf460b71d3ebe72afd8c6) | 5 | 1 | 1.414 | 1.454 | -0.03973 | 0.97 | 0.1% |
| [`0x8755…17ec`](https://etherscan.io/address/0x8755aca1bc1c48c5f2a91b727f83bbc8550e17ec) | 2 | 2 | 1.377 | 1.349 | 0.02808 | 0.98 | 0.1% |
| [`0x5268…ccef`](https://etherscan.io/address/0x52680085104775447fadc03bc23bd0dd0018ccef) | 3 | 2 | 1.309 | 1.414 | -0.1045 | 0.93 | 0.1% |
| [`0x4369…99ad`](https://etherscan.io/address/0x43699427c8443df741aa01f7cf6e437cb02799ad) | 2 | 1 | 1.012 | 1.621 | -0.6089 | 0.62 | 0.1% |
| [`0x1fae…2ca5`](https://etherscan.io/address/0x1fae2fb1491ec5e677ade6dace43bda487da2ca5) | 4 | 1 | 1.036 | 1.571 | -0.5346 | 0.66 | 0.1% |
| [`0xc52a…5db2`](https://etherscan.io/address/0xc52a8c3308e1f5b44d63a89d2bcc90fdea445db2) | 3 | 1 | 1.096 | 1.437 | -0.3417 | 0.76 | 0.1% |
| [`0x1528…152a`](https://etherscan.io/address/0x1528508e00c915d5708a34fed1c0f059f729152a) | 2 | 1 | 0.3917 | 2.055 | -1.663 | 0.19 | 0.1% |
| [`0xbe23…5ab2`](https://etherscan.io/address/0xbe23b8d4813b98d3235a9ca2e4bc2aebf62c5ab2) | 5 | 1 | 0.9366 | 1.332 | -0.3954 | 0.70 | 0.1% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-26, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 3, burn 0; LP đã burn / đã mint = 0%; phần LP của creator 0%, của địa chỉ burn 99.96%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 2 (mint 2, burn 0); khoảng phủ 2026-06-18 14:40 .. 2026-06-18 14:40 UTC; hiển thị đủ 2 sự kiện. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-06-18 14:40 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 1000000000000000000 | 1000000000000000000 | [tx](https://etherscan.io/tx/0xc3b12a1730dcb021d2640fa4044a5efdf8e3bad276a05860984273f772eda592) |
| 2026-06-18 14:40 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 2668461229761 | 49850575436489 | [tx](https://etherscan.io/tx/0x854af6517b27eff48ea3dae7fa753b5d17a60fa448c87bc568f0ea600ab2a28c) |

## Holder tại cutoff

Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`reject`, lý do: holder_balance_mismatch). Xem tab Holders của token trên explorer.

## Creator

- Creator: [`0x77e7…7d43`](https://etherscan.io/address/0x77e7760af436d632b908ccdc48d67e6d21ba7d43); deploy lúc 2026-06-18 14:34 UTC; giao dịch tạo [tx](https://etherscan.io/tx/0xb4409962c7c6b0f946838875936015a9c71c19a956bc85648c7687f02d2fcd85)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://etherscan.io/token/0x07f2ea62cf15456ad9ae7038bc6be56cc5eb31db
- Pool: https://etherscan.io/address/0x3da00f07d2516b1fc21502765dec2c87d3460e7e
- Ví lớn nhất #1: https://etherscan.io/address/0x95bebc8625c119fb2e2b86e0488d6cdd68ea5781
- Ví lớn nhất #2: https://etherscan.io/address/0x08611e1060b2a83c31dd930f93d2fe99dcc841fd
- Ví lớn nhất #3: https://etherscan.io/address/0xe102cb813fe379bfee6cf460b71d3ebe72afd8c6
- Ví lớn nhất #4: https://etherscan.io/address/0x8755aca1bc1c48c5f2a91b727f83bbc8550e17ec
- Ví lớn nhất #5: https://etherscan.io/address/0x52680085104775447fadc03bc23bd0dd0018ccef
- Giao dịch minh hoạ #1: https://etherscan.io/tx/0x247a22e53359099e08921c0820e4060fa5bc5db4b1aaafbe63db974cbaa5f60a
- Giao dịch minh hoạ #2: https://etherscan.io/tx/0xb96eaecc772fc3ea3bfdbd2c6dc9850997d5586fe4b78012b8b5ed92e5974db7
- Giao dịch minh hoạ #3: https://etherscan.io/tx/0x518c0fc3f30a95bd6ea4ca209dac881cabb2b1d013e68f4254ce1a652b1221bc
- Giao dịch minh hoạ #4: https://etherscan.io/tx/0x80a2b28ccc9c1e8c8d31ddf4db0bc238f73a39030af0989df4f64f6b38b52e53
- Giao dịch minh hoạ #5: https://etherscan.io/tx/0x70be602128e043bfa428d395b1302bd826fa497608ac24ed147880deb3f37a21

## Dữ liệu không có / hạn chế

- holder snapshot không dùng được (holder_balance_mismatch)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
