# Hồ sơ Scd06e0

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap_v2 (v2)
- Token: `0x27740c050e3764a2cee00317b7ac68a52d11ab5f`
- Pool: `0x40e5fe0e2983d33fb1cf72ad9014931d4e3dc68d`
- Cutoff của token: 2026-08-17 (hết ngày UTC); ngày/khung cần xem: 2026-08-21 (cửa sổ 2026-08-21 .. trước 2026-08-22)
- Dữ kiện ban đầu: Cutoff 2026-08-17; cửa sổ của ca 2026-08-21 đến 2026-08-21; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +765.9%; swap đã thu trong cửa sổ: 0

## Câu hỏi cần trả lời

Creator hoặc ví gắn với creator có rút thanh khoản (Burn/remove liquidity) hoặc bán gần hết token ngay trước/trong ngày sập không? Token cùng chuỗi cùng thời điểm có sập tương tự không (thị trường chung)?

**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-08-17 | 1.624e-06 | 2.11e-06 | 1.624e-06 | 2.101e-06 | +29.4% | 148,409 | +1.0% | cutoff |
| 2026-08-18 | 2.101e-06 | 2.544e-06 | 2.013e-06 | 2.474e-06 | +17.8% | 149,903 | +1.0% |  |
| 2026-08-19 | 2.474e-06 | 3.668e-06 | 2.441e-06 | 3.624e-06 | +46.5% | 156,395 | +4.3% |  |
| 2026-08-20 | 3.624e-06 | 4.489e-06 | 3.449e-06 | 4.374e-06 | +20.7% | 186,584 | +19.3% |  |
| 2026-08-21 | 4.374e-06 | 4.838e-06 | 4.55e-14 | 4.55e-14 | -100.0% | 341,800 | +83.2% | cửa sổ ca |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-08-21 đến hết 2026-08-21 (UTC). Swap đã thu của pool phủ 2026-08-11 00:01 .. 2026-08-17 23:54 UTC (1,397 swap).

Dữ liệu không có: không có swap đã thu nào trong cửa sổ này (swap đã thu nằm ngoài khoảng đó). Chỉ có thể xem trang token/pool trên explorer.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-17, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff. Cửa sổ của ca nằm (một phần) sau cutoff nên bảng dưới KHÔNG cho biết có rút thanh khoản trong cửa sổ hay không: xem lịch sử pool trên explorer.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 59, burn 0; LP đã burn / đã mint = 0%; phần LP của creator 99.56%, của địa chỉ burn 0%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 30 (mint 30, burn 0); khoảng phủ 2026-08-10 15:40 .. 2026-08-17 20:24 UTC; hiển thị 14/30 sự kiện gần ngày bắt đầu cửa sổ của ca nhất. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-08-14 15:22 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 94173168365 | 44865000044 | [tx](https://basescan.org/tx/0xc0040a8ba07750fa1482343f4aafb7d81096509ac92b19024d09a9d1bcb4d5a8) |
| 2026-08-14 20:38 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 94150340739 | 44865000044 | [tx](https://basescan.org/tx/0xe5628878eb1c001240da80c47621d52f811a6523fb7b7802eb64404af246ec09) |
| 2026-08-15 02:23 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 84649851470 | 44865000042 | [tx](https://basescan.org/tx/0x5be34e4ce0e9279e7fdb6af2a675dc9343d35a997471425ede4294a98e855941) |
| 2026-08-15 09:39 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 81022042882 | 44865000040 | [tx](https://basescan.org/tx/0x1f889b728b2f7b6cd5596518eee6e356bf6e890f5e1191e614588c6380c227e3) |
| 2026-08-15 15:11 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 73183255378 | 44865000039 | [tx](https://basescan.org/tx/0xc60ac840d6e87c3731a15e6d12573454ab1f94dc3679fc09ab6390ade8263cdc) |
| 2026-08-15 20:18 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 65108637173 | 44865000036 | [tx](https://basescan.org/tx/0x75bfcfa6db745a14f7990521acee7051871eaec5afbe4b33eea8ba37e6c04677) |
| 2026-08-16 02:49 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 62314571766 | 44865000035 | [tx](https://basescan.org/tx/0x841bbfeccfb2b6e4df9bcc4c20110e141465189d5490833bbefaeb56fc8b12e4) |
| 2026-08-16 08:58 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 56695936224 | 44865000033 | [tx](https://basescan.org/tx/0xa3669243bcbb12bbfb8aeeb8cf0cddf04c10bb4d3a8756594a2fd71ec7a9122e) |
| 2026-08-16 14:50 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 59474931543 | 44865000034 | [tx](https://basescan.org/tx/0x0ddef037353a72637fb593fbc56e216f5fda269caebeb39e5080391c6c5e089b) |
| 2026-08-16 19:59 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 50641318844 | 44865000032 | [tx](https://basescan.org/tx/0xbeb6feea5b839f145d9af2f51e9be706eb60ac6be5354ce89f66b20407fcca4d) |
| 2026-08-17 02:59 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 48308544792 | 44865000030 | [tx](https://basescan.org/tx/0x0c7d6dffef18feefb0eb16ed9fa51424ab5da301c508fa1d23f8b67c2050b404) |
| 2026-08-17 08:45 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 44893312952 | 44865000029 | [tx](https://basescan.org/tx/0x7a7d9d464f735f419e52c9cb8b835b2128912beb68fd7b84c29c5fc55ca67b98) |
| 2026-08-17 14:01 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 43187475519 | 44865000029 | [tx](https://basescan.org/tx/0x994ad77754ef709b1300171fa2b704837a8588f254f169cfc814acb99fabd1d4) |
| 2026-08-17 20:24 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 44305670985 | 44865000030 | [tx](https://basescan.org/tx/0xa4c29b28cc7fa95a564d3929adfbe52d81fe99df56c51527fd5e046d5a826c15) |

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

- Creator: [`0x4c46…86e3`](https://basescan.org/address/0x4c464e16e6de2634f051bac7fa516999379a86e3); deploy lúc 2026-08-10 15:39 UTC; giao dịch tạo [tx](https://basescan.org/tx/0x842325581d2e43446644449ff5b94de7bf4405aa95d71e8fbb741b9bcdb4c353)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://basescan.org/token/0x27740c050e3764a2cee00317b7ac68a52d11ab5f
- Pool: https://basescan.org/address/0x40e5fe0e2983d33fb1cf72ad9014931d4e3dc68d
- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.

## Dữ liệu không có / hạn chế

- swap trong cửa sổ của ca (dữ liệu swap không phủ cửa sổ)
- không có sự kiện thanh khoản sau cutoff trong dữ liệu đã thu
- holder snapshot (chưa dựng cho token này)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
