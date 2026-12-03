# Hồ sơ Sbcbf81

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: raydium
- Token: `43VWkd99HjqkhFTZbWBpMpRhjG469nWa7x7uEsgSH7We`
- Pool: `EyktEFod1gAgsuM1hXmEpqkitFFk9XczkqLPx2vKiceg`
- Cutoff của token: 2026-08-23 (hết ngày UTC); ngày/khung cần xem: 2026-07-21 (cửa sổ 2026-07-21 .. trước 2026-07-22)
- Dữ kiện ban đầu: Cutoff 2026-08-23; cửa sổ của ca 2026-07-21 đến 2026-07-21; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -31.0%; swap đã thu trong cửa sổ: 0

## Câu hỏi cần trả lời

Trong ngày của ca, vài ví có mua và bán lượng gần bằng nhau (mục "Top ví theo volume", cột cân bằng mua/bán) không? Các ví đó lặp lại ở nhiều ngày, hay là ví lâu đời giao dịch nhiều token (market maker/bot)? Có cùng nguồn cấp vốn không (explorer, trang ví)? Loại trừ giải thích hợp lệ ở codebook Mục 4.

**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-07-17 | 6.361 | 6.396 | 5.898 | 6.059 | -4.8% | 6,605 | +33.8% |  |
| 2026-07-18 | 6.059 | 6.185 | 5.988 | 6.134 | +1.2% | 1,181 | -82.1% |  |
| 2026-07-19 | 6.134 | 6.214 | 5.962 | 6.14 | +0.1% | 3,641 | +208.3% |  |
| 2026-07-20 | 6.14 | 6.269 | 6.011 | 6.086 | -0.9% | 1,679 | -53.9% |  |
| 2026-07-21 | 6.086 | 6.501 | 6.086 | 6.136 | +0.8% | 11,139 | +563.6% | cửa sổ ca |
| 2026-07-22 | 6.136 | 6.316 | 6.089 | 6.14 | +0.1% | 1,090 | -90.2% |  |
| 2026-07-23 | 6.14 | 6.254 | 5.95 | 5.952 | -3.1% | 919 | -15.7% |  |
| 2026-07-24 | 5.952 | 6.043 | 5.758 | 5.886 | -1.1% | 2,326 | +153.1% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-07-21 đến hết 2026-07-21 (UTC). Swap đã thu của pool phủ 2026-08-17 00:28 .. 2026-08-23 23:14 UTC (692 swap).

Dữ liệu không có: không có swap đã thu nào trong cửa sổ này (swap đã thu nằm ngoài khoảng đó). Chỉ có thể xem trang token/pool trên explorer.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-23, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa xác định creator của token này.

## Link explorer

- Token: https://solscan.io/token/43VWkd99HjqkhFTZbWBpMpRhjG469nWa7x7uEsgSH7We
- Pool: https://solscan.io/account/EyktEFod1gAgsuM1hXmEpqkitFFk9XczkqLPx2vKiceg
- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.

## Dữ liệu không có / hạn chế

- swap trong cửa sổ của ca (dữ liệu swap không phủ cửa sổ)
- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot (chưa dựng cho token này)
- creator Solana

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
