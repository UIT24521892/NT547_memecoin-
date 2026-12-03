# Hồ sơ Se9fd96

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap_v2 (v2)
- Token: `0x66989231bfc369674b87eeb27943f314ec282f67`
- Pool: `0x980fafc0d1f5d697e55eb82cf8feb40b41399c35`
- Cutoff của token: 2026-06-30 (hết ngày UTC); ngày/khung cần xem: 2026-07-09 (cửa sổ 2026-07-09 .. trước 2026-07-10)
- Dữ kiện ban đầu: Cutoff 2026-06-30; cửa sổ của ca 2026-07-09 đến 2026-07-09; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +9.4%; swap đã thu trong cửa sổ: 0

## Câu hỏi cần trả lời

Creator hoặc ví gắn với creator có rút thanh khoản (Burn/remove liquidity) hoặc bán gần hết token ngay trước/trong ngày sập không? Token cùng chuỗi cùng thời điểm có sập tương tự không (thị trường chung)?

**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-07-05 | 0.003144 | 0.003278 | 0.003047 | 0.003169 | +0.8% | 78,946 | -35.3% |  |
| 2026-07-06 | 0.003169 | 0.003433 | 0.002886 | 0.003195 | +0.8% | 172,080 | +118.0% |  |
| 2026-07-07 | 0.003195 | 0.003262 | 0.002958 | 0.0031 | -3.0% | 136,970 | -20.4% |  |
| 2026-07-08 | 0.0031 | 0.003284 | 0.003003 | 0.003068 | -1.0% | 75,520 | -44.9% |  |
| 2026-07-09 | 0.003068 | 0.003101 | 9.79e-07 | 9.79e-07 | -100.0% | 2,023 | -97.3% | cửa sổ ca |
| 2026-07-10 | 9.79e-07 | 9.79e-07 | 1.141e-15 | 1.141e-15 | -100.0% | 7 | -99.7% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-07-09 đến hết 2026-07-09 (UTC). Swap đã thu của pool phủ 2026-06-24 00:00 .. 2026-06-30 23:58 UTC (5,807 swap).

Dữ liệu không có: không có swap đã thu nào trong cửa sổ này (swap đã thu nằm ngoài khoảng đó). Chỉ có thể xem trang token/pool trên explorer.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-30, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff. Cửa sổ của ca nằm (một phần) sau cutoff nên bảng dưới KHÔNG cho biết có rút thanh khoản trong cửa sổ hay không: xem lịch sử pool trên explorer.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 193, burn 66; LP đã burn / đã mint = 22.71%; phần LP của creator 0%, của địa chỉ burn 0%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 153 (mint 87, burn 66); khoảng phủ 2026-06-23 21:02 .. 2026-06-30 20:48 UTC; hiển thị 14/153 sự kiện gần ngày bắt đầu cửa sổ của ca nhất. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-06-30 05:34 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 500027851654 | 275508886545772568 | [tx](https://basescan.org/tx/0x08eabf430d4a1ae71bf0123f53b7ed7f61f17dc8f360d45b1c02cd78a0441aa0) |
| 2026-06-30 06:47 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 99924328271597 | 54630491449947851773 | [tx](https://basescan.org/tx/0x498f754c1c05e78b37c30b0dd53376079fa9fb314bcc506c0af6402e1c313752) |
| 2026-06-30 08:24 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 100000000000000 | 54886634858411979344 | [tx](https://basescan.org/tx/0xe0da9d00191edec929e0eedb8bf3129c926a92bd4b864ef39a3ff3a04f1296d4) |
| 2026-06-30 08:24 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 154681604060 | 84899527213579587 | [tx](https://basescan.org/tx/0xa38beb91a4817e3314ba8663153caef035fd33afed8a05b0b6563c73087c740e) |
| 2026-06-30 09:38 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 277431881009 | 154220042512039562 | [tx](https://basescan.org/tx/0xd68378ffa868f86af5250d99f2470d235cbfe552b538c8f03e59c92f8d388889) |
| 2026-06-30 09:38 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 307796472391 | 171099243837476988 | [tx](https://basescan.org/tx/0x369d00c9a5d27abd349cbc773bca625499f602ad6e1cb7b417db56b96f999e91) |
| 2026-06-30 11:18 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 100000000000000 | 56327986536695762044 | [tx](https://basescan.org/tx/0x5b8feb019c07923189eb883b28eb9bff4b4d556814a45284f2e0abaef9f98ea0) |
| 2026-06-30 13:20 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 169028488253 | 97228829662132921 | [tx](https://basescan.org/tx/0xb94db591de398df74e78ae22918a0b946e5e20e37112f16e9a06a46590cf2d7b) |
| 2026-06-30 13:20 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 131560023990 | 75676161427870226 | [tx](https://basescan.org/tx/0xf84db9533fecd711491edec595d95c1da65a445f7f5a0d989f75af08bf4eb080) |
| 2026-06-30 14:43 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 50918171851 | 29106790711209140 | [tx](https://basescan.org/tx/0x91ed4740be6913fbba00335d7f9f9cc336d3c87d91afdf68b2dbd3a0c3b73573) |
| 2026-06-30 14:43 | mint | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 100000000000000 | 57163856541985991927 | [tx](https://basescan.org/tx/0x3eaba6c46b4fd3af874755124a830f972f5b21b8577a3c985ae30ef575a0f784) |
| 2026-06-30 17:19 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 95789675001 | 54492456477341168 | [tx](https://basescan.org/tx/0x34138676af4046a48b994aaefebbcc0db16590396794f1f5e25b7d6eed2ce440) |
| 2026-06-30 20:48 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 306229379595 | 174254205571158861 | [tx](https://basescan.org/tx/0x28e03c092fc89fdbe20aee757649b8f4f1fb252dcd221cbecd3cbf3021b55464) |
| 2026-06-30 20:48 | burn | [`0x4752…ad24`](https://basescan.org/address/0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24) | 162774923011 | 92624081117608326 | [tx](https://basescan.org/tx/0x03e50bedd560e5a6250063573c183e0ea91a3cb742e13468942ddeb40590819d) |

## Holder tại cutoff

Snapshot tại 2026-06-30 (chất lượng dựng: `approx`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 123 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 99.2% tổng số dư đã dựng; top-1 99.0% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0x8fea…e180`](https://basescan.org/address/0x8fea700609f66b61924d6109db91075b416ae180) | 99.00% | contract |
| [`0x980f…9c35`](https://basescan.org/address/0x980fafc0d1f5d697e55eb82cf8feb40b41399c35) | 0.65% | pool,contract |
| [`0x36c8…6185`](https://basescan.org/address/0x36c8a082aaff94c1c5ab387a41084eeeeba96185) | 0.18% | - |
| [`0x774c…b8d0`](https://basescan.org/address/0x774c505b982b8d138e7b20c10876dab0675eb8d0) | 0.02% | - |
| [`0xcd78…fbd5`](https://basescan.org/address/0xcd78adf90535c68d849a1e1765bf8ad0d365fbd5) | 0.01% | - |
| [`0x9b09…8886`](https://basescan.org/address/0x9b090da78c883d77124dd33dde0c30b3057f8886) | 0.01% | - |
| [`0xd89e…da1e`](https://basescan.org/address/0xd89e99efca9b8b8595498a47ff20b1a9b585da1e) | 0.01% | - |
| [`0x8165…bfcc`](https://basescan.org/address/0x8165d9b5a6776f09217483cd4a3aa5d9ed59bfcc) | 0.00% | - |

## Creator

- Creator: [`0x128d…de4e`](https://basescan.org/address/0x128d52eed2e7d5aacc90326c1fe5bc8b7bbede4e); deploy lúc 2026-06-23 21:01 UTC; giao dịch tạo [tx](https://basescan.org/tx/0x11c2b055ca9d5cef774bb240aff7c4ab36d665b1ce7ce07e782df31de74e68c7)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://basescan.org/token/0x66989231bfc369674b87eeb27943f314ec282f67
- Pool: https://basescan.org/address/0x980fafc0d1f5d697e55eb82cf8feb40b41399c35
- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.

## Dữ liệu không có / hạn chế

- swap trong cửa sổ của ca (dữ liệu swap không phủ cửa sổ)
- không có sự kiện thanh khoản sau cutoff trong dữ liệu đã thu

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
