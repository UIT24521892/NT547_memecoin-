# Hồ sơ Sc1e42f

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v3
- Token: `0xa35923162c49cf95e6bf26623385eb431ad920d3`
- Pool: `0x7baece5d47f1bc5e1953fbe0e9931d54dab6d810`
- Cutoff của token: 2026-08-27 (hết ngày UTC); ngày/khung cần xem: 2026-08-27 (cửa sổ 2026-08-21 .. trước 2026-08-28)
- Dữ kiện ban đầu: Cutoff 2026-08-27; cửa sổ của ca 2026-08-21 đến 2026-08-27; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -9.2%; swap đã thu trong cửa sổ: 438 log (437 giao dịch duy nhất), 166 ví duy nhất, tỷ lệ log mua 0.51

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-08-18 | 0.0007804 | 0.0007835 | 0.000747 | 0.0007558 | -3.1% | 1,316 | +167.6% |  |
| 2026-08-19 | 0.0007558 | 0.0008596 | 0.0007519 | 0.0008363 | +10.6% | 1,980 | +50.5% |  |
| 2026-08-20 | 0.0008363 | 0.0009551 | 0.0008277 | 0.0009336 | +11.6% | 2,388 | +20.6% |  |
| 2026-08-21 | 0.0009336 | 0.001134 | 0.0009277 | 0.001048 | +12.3% | 6,861 | +187.3% |  |
| 2026-08-22 | 0.001048 | 0.001187 | 0.0009503 | 0.0009503 | -9.3% | 7,287 | +6.2% |  |
| 2026-08-23 | 0.0009503 | 0.001069 | 0.0009009 | 0.001034 | +8.8% | 4,966 | -31.8% |  |
| 2026-08-24 | 0.001034 | 0.001129 | 0.0009855 | 0.001024 | -0.9% | 7,863 | +58.3% |  |
| 2026-08-25 | 0.001024 | 0.001073 | 0.0009825 | 0.0009825 | -4.0% | 2,198 | -72.0% |  |
| 2026-08-26 | 0.0009825 | 0.001029 | 0.0009581 | 0.001024 | +4.2% | 4,405 | +100.4% |  |
| 2026-08-27 | 0.001024 | 0.001058 | 0.000984 | 0.0009919 | -3.1% | 1,919 | -56.4% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-08-21 đến hết 2026-08-27 (UTC). Swap đã thu của pool phủ 2026-08-21 01:09 .. 2026-08-27 21:51 UTC (438 swap).

- Số log swap: 438 (437 giao dịch duy nhất; mua 225, bán 213; tỷ lệ log mua 0.51); số ví duy nhất: 166. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 7.262 / bán 7.185 WETH (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 31% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-08-21 | 93 | 92 | 50 | 0.55 | 2.848 |
| 2026-08-22 | 81 | 81 | 38 | 0.44 | 2.943 |
| 2026-08-23 | 79 | 79 | 32 | 0.70 | 2.038 |
| 2026-08-24 | 65 | 65 | 40 | 0.45 | 3.182 |
| 2026-08-25 | 43 | 43 | 20 | 0.44 | 0.8857 |
| 2026-08-26 | 46 | 46 | 24 | 0.48 | 1.789 |
| 2026-08-27 | 31 | 31 | 16 | 0.42 | 0.761 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0x5b43…efd1`](https://etherscan.io/address/0x5b43453fce04b92e190f391a83136bfbecedefd1) | 98 | 76 | 1.597 | 1.726 | -0.1288 | 0.93 | 23.0% |
| [`0x27de…4473`](https://etherscan.io/address/0x27dec8b5bb2b7533b73a32921d49454accd24473) | 4 | 0 | 0.6053 | 0 | 0.6053 | 0.00 | 4.2% |
| [`0x6fde…9f57`](https://etherscan.io/address/0x6fde9ac18af2555240c66aba8e30d26126789f57) | 1 | 0 | 0.5139 | 0 | 0.5139 | 0.00 | 3.6% |
| [`0xce94…1d1b`](https://etherscan.io/address/0xce94090458719c167af5477db61c9bc985961d1b) | 0 | 20 | 0 | 0.4661 | -0.4661 | 0.00 | 3.2% |
| [`0xbee7…b006`](https://etherscan.io/address/0xbee771bdfd802a8a6e3c040902aec1be1a11b006) | 0 | 2 | 0 | 0.4446 | -0.4446 | 0.00 | 3.1% |
| [`0xb678…1e51`](https://etherscan.io/address/0xb678190bd6f266bfae4a74c3bec94f13e7f31e51) | 0 | 3 | 0 | 0.3692 | -0.3692 | 0.00 | 2.6% |
| [`0x0591…beab`](https://etherscan.io/address/0x05917c2b4811e78deaa4f68f3900242acfb9beab) | 2 | 0 | 0.3636 | 0 | 0.3636 | 0.00 | 2.5% |
| [`0x4971…a452`](https://etherscan.io/address/0x49719d256a5ea16bfa579ea16e95bea9fa41a452) | 8 | 1 | 0.2887 | 0.03254 | 0.2561 | 0.11 | 2.2% |
| [`0x4794…6e3d`](https://etherscan.io/address/0x479436aa734b43531c0d720bf82e27cd0b876e3d) | 4 | 0 | 0.3003 | 0 | 0.3003 | 0.00 | 2.1% |
| [`0x3497…9235`](https://etherscan.io/address/0x349752be477c516f24fe68b1cc9bfc35984c9235) | 1 | 0 | 0.288 | 0 | 0.288 | 0.00 | 2.0% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-27, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Tóm tắt LP: dữ liệu không có cho token/pool này.

Sự kiện Mint/Burn/Sync: dữ liệu không có (pool V3/V4 hoặc chưa thu).

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa thu creator của token này.

## Link explorer

- Token: https://etherscan.io/token/0xa35923162c49cf95e6bf26623385eb431ad920d3
- Pool: https://etherscan.io/address/0x7baece5d47f1bc5e1953fbe0e9931d54dab6d810
- Ví lớn nhất #1: https://etherscan.io/address/0x5b43453fce04b92e190f391a83136bfbecedefd1
- Ví lớn nhất #2: https://etherscan.io/address/0x27dec8b5bb2b7533b73a32921d49454accd24473
- Ví lớn nhất #3: https://etherscan.io/address/0x6fde9ac18af2555240c66aba8e30d26126789f57
- Ví lớn nhất #4: https://etherscan.io/address/0xce94090458719c167af5477db61c9bc985961d1b
- Ví lớn nhất #5: https://etherscan.io/address/0xbee771bdfd802a8a6e3c040902aec1be1a11b006
- Giao dịch minh hoạ #1: https://etherscan.io/tx/0x0b05c310a43e5396970539952c65ec37f4742a719160353415a121660fac7011
- Giao dịch minh hoạ #2: https://etherscan.io/tx/0xe238a4652750688436fcaf05795735478d9e8cbf7cff9265c85839a9d92b1edd
- Giao dịch minh hoạ #3: https://etherscan.io/tx/0xf48410412febd0d9f166951fe8b7625a472076c846c3ddab29e40a3145345d02
- Giao dịch minh hoạ #4: https://etherscan.io/tx/0xf23413f91dcceccab4e1913bce8644ccebbbd574b1608f96d4796f30bfa24d46
- Giao dịch minh hoạ #5: https://etherscan.io/tx/0x49deeeaed5a4ac6b70b94c343acf76e538226ad64dacf03e33cf4ab082a7b761

## Dữ liệu không có / hạn chế

- tóm tắt LP (lp_summary)
- sự kiện Mint/Burn/Sync của pool
- holder snapshot (chưa dựng cho token này)
- creator EVM

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
