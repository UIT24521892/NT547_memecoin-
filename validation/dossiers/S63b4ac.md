# Hồ sơ S63b4ac

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v2 (v2)
- Token: `0xde521cc0d995187e6eb2abae41efd6b070d0f757`
- Pool: `0x64135d4b0c51f1f8ae75175de0bc1e3ca6bc48b5`
- Cutoff của token: 2026-07-06 (hết ngày UTC); ngày/khung cần xem: 2026-07-08 (cửa sổ 2026-07-08 .. trước 2026-07-09)
- Dữ kiện ban đầu: Cutoff 2026-07-06; cửa sổ của ca 2026-07-08 đến 2026-07-08; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +9,426.4%; swap đã thu trong cửa sổ: 0

## Câu hỏi cần trả lời

Creator hoặc ví gắn với creator có rút thanh khoản (Burn/remove liquidity) hoặc bán gần hết token ngay trước/trong ngày sập không? Token cùng chuỗi cùng thời điểm có sập tương tự không (thị trường chung)?

**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-07-04 | 1.043e-05 | 0.0001363 | 1.043e-05 | 0.0001363 | +1206.5% | 22,841 | -79.0% |  |
| 2026-07-05 | 0.0001363 | 0.003701 | 0.0001207 | 0.001013 | +643.6% | 1,733,209 | +7488.3% |  |
| 2026-07-06 | 0.001013 | 0.004022 | 0.0001535 | 0.0002035 | -79.9% | 1,214,322 | -29.9% | cutoff |
| 2026-07-07 | 0.0002035 | 0.0006806 | 5.286e-05 | 0.0005561 | +173.2% | 512,250 | -57.8% |  |
| 2026-07-08 | 0.0005561 | 0.0006026 | 3.488e-06 | 3.501e-06 | -99.4% | 99,192 | -80.6% | cửa sổ ca |
| 2026-07-09 | 3.501e-06 | 3.553e-06 | 3.464e-06 | 3.529e-06 | +0.8% | 24 | -100.0% |  |
| 2026-07-10 | 3.529e-06 | 4.646e-06 | 3.529e-06 | 4.646e-06 | +31.7% | 321 | +1235.1% |  |
| 2026-07-11 | 4.646e-06 | 4.744e-06 | 4.646e-06 | 4.744e-06 | +2.1% | 1 | -99.6% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-07-08 đến hết 2026-07-08 (UTC). Swap đã thu của pool phủ 2026-06-30 03:50 .. 2026-07-06 23:58 UTC (7,530 swap).

Dữ liệu không có: không có swap đã thu nào trong cửa sổ này (swap đã thu nằm ngoài khoảng đó). Chỉ có thể xem trang token/pool trên explorer.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-06, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff. Cửa sổ của ca nằm (một phần) sau cutoff nên bảng dưới KHÔNG cho biết có rút thanh khoản trong cửa sổ hay không: xem lịch sử pool trên explorer.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 1, burn 0; LP đã burn / đã mint = 0%; phần LP của creator 0%, của địa chỉ burn 100.00%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 1 (mint 1, burn 0); khoảng phủ 2026-06-28 16:54 .. 2026-06-28 16:54 UTC; hiển thị đủ 1 sự kiện. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-06-28 16:54 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 500000000000000000 | 1000000000000000000 | [tx](https://etherscan.io/tx/0xef6cd9953454270a79a59a1cd6269f1e3141aac56bfea0b0ddd09e530c1b8be4) |

## Holder tại cutoff

Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`reject`, lý do: holder_balance_mismatch). Xem tab Holders của token trên explorer.

## Creator

- Creator: [`0xae59…fb3c`](https://etherscan.io/address/0xae59bb127551076d8c386ea3795cb9faf93ffb3c); deploy lúc 2026-06-28 16:54 UTC; giao dịch tạo [tx](https://etherscan.io/tx/0xa4d1b8296953f5ca431a0b25aa2d95a7db923f24654aff6178ef4ded7962077f)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://etherscan.io/token/0xde521cc0d995187e6eb2abae41efd6b070d0f757
- Pool: https://etherscan.io/address/0x64135d4b0c51f1f8ae75175de0bc1e3ca6bc48b5
- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.

## Dữ liệu không có / hạn chế

- swap trong cửa sổ của ca (dữ liệu swap không phủ cửa sổ)
- không có sự kiện thanh khoản sau cutoff trong dữ liệu đã thu
- holder snapshot không dùng được (holder_balance_mismatch)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
