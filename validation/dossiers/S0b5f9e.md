# Hồ sơ S0b5f9e

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap_v2 (v2)
- Token: `0x3e33f3284295d071cd715a7a844880f7e4c0af79`
- Pool: `0x0797953d1c19e15eacdf569607e15c02682774e4`
- Cutoff của token: 2026-07-04 (hết ngày UTC); ngày/khung cần xem: 2026-06-27 (cửa sổ 2026-06-27 .. trước 2026-06-28)
- Dữ kiện ban đầu: Cutoff 2026-07-04; cửa sổ của ca 2026-06-27 đến 2026-06-27; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: ≤ -99,99% (gần như mất hết giá); swap đã thu trong cửa sổ: 0

## Câu hỏi cần trả lời

Trong ngày của ca, vài ví có mua và bán lượng gần bằng nhau (mục "Top ví theo volume", cột cân bằng mua/bán) không? Các ví đó lặp lại ở nhiều ngày, hay là ví lâu đời giao dịch nhiều token (market maker/bot)? Có cùng nguồn cấp vốn không (explorer, trang ví)? Loại trừ giải thích hợp lệ ở codebook Mục 4.

**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-23 | 0.0007742 | 0.0008689 | 0.0007742 | 0.0008335 | n/a | 34,823 | n/a |  |
| 2026-06-24 | 0.0008335 | 0.001059 | 0.0008335 | 0.001004 | +20.5% | 178,340 | +412.1% |  |
| 2026-06-25 | 0.001004 | 0.001064 | 0.00094 | 0.001056 | +5.1% | 11,270 | -93.7% |  |
| 2026-06-26 | 0.001056 | 0.001146 | 0.001031 | 0.001146 | +8.5% | 7,197 | -36.1% |  |
| 2026-06-27 | 0.001146 | 0.00122 | 0.001088 | 0.00109 | -4.9% | 120,305 | +1571.7% | cửa sổ ca |
| 2026-06-28 | 0.00109 | 0.001123 | 0.001083 | 0.001103 | +1.3% | 74,842 | -37.8% |  |
| 2026-06-29 | 0.001103 | 0.001117 | 5.433e-08 | 5.443e-08 | -100.0% | 14,960 | -80.0% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-27 đến hết 2026-06-27 (UTC). Swap đã thu của pool phủ 2026-06-28 00:01 .. 2026-07-04 08:00 UTC (1,464 swap).

Dữ liệu không có: không có swap đã thu nào trong cửa sổ này (swap đã thu nằm ngoài khoảng đó). Chỉ có thể xem trang token/pool trên explorer.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-04, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 146, burn 41; LP đã burn / đã mint = 99.65%; phần LP của creator 0%, của địa chỉ burn 0%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 113 (mint 72, burn 41); khoảng phủ 2026-06-23 20:51 .. 2026-06-29 11:21 UTC; hiển thị 14/113 sự kiện gần ngày bắt đầu cửa sổ của ca nhất. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-06-26 08:38 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 138039499591208204762 | 100000000000000 | [tx](https://basescan.org/tx/0x30b1efc6a500ace323d0759f767d865f5feb180e672c7111a8f19504dad3c276) |
| 2026-06-27 09:42 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 222292910045047584 | 156254370996 | [tx](https://basescan.org/tx/0xfee4d33ef396d96c060e8dcb72947ce421c28cfb78d14287492468d37fb02d66) |
| 2026-06-27 11:45 | burn | [`0x36c8…6185`](https://basescan.org/address/0x36c8a082aaff94c1c5ab387a41084eeeeba96185) | 6162821775115456087580819 | 4286020643149565071 | [tx](https://basescan.org/tx/0x49a5ffc70d001560181d2b131add173634e7bbd6d679e811e57393c28bfad76b) |
| 2026-06-27 12:24 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 142820855165609874508 | 100000000000000 | [tx](https://basescan.org/tx/0x4ccba3bbe785948f3c12a12577d57610b9da45473f5782bfb4af7df779b9c8f4) |
| 2026-06-27 13:14 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 138144431814536214629 | 97600011083143 | [tx](https://basescan.org/tx/0x8103073ec2e12c4ec9861d30aa9877754c73fce28f85c02be2b660a505d2119f) |
| 2026-06-27 13:54 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 171036233270582208 | 120337491243 | [tx](https://basescan.org/tx/0xbac97d2c0e051f103eb4793c4e9af3b69c52965cc21730a8708d3ed069927b07) |
| 2026-06-27 13:54 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 150574054251115343 | 105940733074 | [tx](https://basescan.org/tx/0x86aaae94cfa91c10aa4709f8fcc328bec30cf1692521f6bd2ae804f4cd070ff7) |
| 2026-06-27 14:31 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 329886252118910743 | 229210612177 | [tx](https://basescan.org/tx/0x4878548bc14c6b2f3e47726b4917efe1b00b3f33b020240a33e0f84f4302889e) |
| 2026-06-27 14:31 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 334274877534386218 | 232259904203 | [tx](https://basescan.org/tx/0xb433b72c772a576afe9ed6adf498bf5d7291f6a003a291c9a53257c59f0a8eb5) |
| 2026-06-27 15:11 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 124021530713966181 | 88776796775 | [tx](https://basescan.org/tx/0x18d10c2ff235dd2cde4a31ddd459dba27c64a6cd7f0f5596a8dfabc220b30f5a) |
| 2026-06-27 15:12 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 139700389311820550654 | 100000000000000 | [tx](https://basescan.org/tx/0x0f5411d111dd6637808774297a3e0a718086ebd10947099fb49a062db2b174fe) |
| 2026-06-27 15:56 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 405054719244672453 | 287157365717 | [tx](https://basescan.org/tx/0x58a2159c0d89ae2aa55076458ebf8734aa31498b1a139000ece0f86269063da2) |
| 2026-06-27 15:56 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 141056705347655885680 | 100000000000000 | [tx](https://basescan.org/tx/0x5fb545f9e04b300a7ac8c3db237ee1e0babf1146633b0345738f45d343350343) |
| 2026-06-27 16:20 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 734242411709170986 | 522094009248 | [tx](https://basescan.org/tx/0xef6131bdaa13fec31319efd7f6ec4dde64f7cae943a7236ca96f4c9e4efecb3d) |

## Holder tại cutoff

Snapshot tại 2026-07-04 (chất lượng dựng: `approx`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 122 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 99.8% tổng số dư đã dựng; top-1 99.7% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0xefc6…a6db`](https://basescan.org/address/0xefc63467e013b88ff056dee5e7c984985b0aa6db) | 99.70% | contract |
| [`0x0797…74e4`](https://basescan.org/address/0x0797953d1c19e15eacdf569607e15c02682774e4) | 0.15% | pool,contract |
| [`0x639f…8bc1`](https://basescan.org/address/0x639fa26d6b7132d65ed20ee033313eab59e18bc1) | 0.15% | contract |
| [`0x8fea…e180`](https://basescan.org/address/0x8fea700609f66b61924d6109db91075b416ae180) | 0.00% | contract |
| [`0x774c…b8d0`](https://basescan.org/address/0x774c505b982b8d138e7b20c10876dab0675eb8d0) | 0.00% | - |
| [`0x1177…a2ae`](https://basescan.org/address/0x1177d21450c5087b001f4f88a03843e06579a2ae) | 0.00% | - |
| [`0x8f41…a492`](https://basescan.org/address/0x8f414796e3d2b080a2a3f700ad94095fadd4a492) | 0.00% | - |
| [`0xb69f…3b29`](https://basescan.org/address/0xb69f14f906558589cfecbbc0ae8153cafd5d3b29) | 0.00% | - |

## Creator

- Creator: [`0xfb6f…074c`](https://basescan.org/address/0xfb6fc3582d0cb87dc1f1b8910a4967a61472074c); deploy lúc 2026-06-23 20:50 UTC; giao dịch tạo [tx](https://basescan.org/tx/0x97765d1f6371a6f9cdd6fffc54f7736385c1a8a900452cb44f31cae6d836c43f)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://basescan.org/token/0x3e33f3284295d071cd715a7a844880f7e4c0af79
- Pool: https://basescan.org/address/0x0797953d1c19e15eacdf569607e15c02682774e4
- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.

## Dữ liệu không có / hạn chế

- swap trong cửa sổ của ca (dữ liệu swap không phủ cửa sổ)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
