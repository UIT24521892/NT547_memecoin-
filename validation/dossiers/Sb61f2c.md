# Hồ sơ Sb61f2c

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap-v3-base
- Token: `0x4ed4e862860bed51a9570b96d89af5e1b0efefed`
- Pool: `0xc9034c3e7f58003e6ae0c8438e7c8f4598d5acaa`
- Cutoff của token: 2026-06-10 (hết ngày UTC); ngày/khung cần xem: 2026-06-10 (cửa sổ 2026-06-04 .. trước 2026-06-11)
- Dữ kiện ban đầu: Cutoff 2026-06-10; cửa sổ của ca 2026-06-04 đến 2026-06-10; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +122.6%; swap đã thu trong cửa sổ: không có dữ liệu

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-01 | 0.0009744 | 0.001093 | 0.0009087 | 0.0009972 | +2.3% | 1,407,314 | -30.2% |  |
| 2026-06-02 | 0.0009972 | 0.001046 | 0.0009346 | 0.0009616 | -3.6% | 502,075 | -64.3% |  |
| 2026-06-03 | 0.0009616 | 0.00124 | 0.0009516 | 0.001132 | +17.8% | 1,789,405 | +256.4% |  |
| 2026-06-04 | 0.001132 | 0.001892 | 0.001071 | 0.001455 | +28.5% | 6,294,511 | +251.8% |  |
| 2026-06-05 | 0.001455 | 0.001604 | 0.001114 | 0.001172 | -19.4% | 2,189,943 | -65.2% |  |
| 2026-06-06 | 0.001172 | 0.001734 | 0.001166 | 0.001723 | +47.0% | 3,407,391 | +55.6% |  |
| 2026-06-07 | 0.001723 | 0.001762 | 0.001476 | 0.001639 | -4.8% | 1,803,550 | -47.1% |  |
| 2026-06-08 | 0.001639 | 0.001648 | 0.001417 | 0.001517 | -7.4% | 780,980 | -56.7% |  |
| 2026-06-09 | 0.001517 | 0.001522 | 0.001352 | 0.001356 | -10.6% | 407,658 | -47.8% |  |
| 2026-06-10 | 0.001356 | 0.001821 | 0.001352 | 0.001786 | +31.6% | 1,732,163 | +324.9% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Dữ liệu không có: chưa thu swap cho pool này.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-10, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Tóm tắt LP: dữ liệu không có cho token/pool này.

Sự kiện Mint/Burn/Sync: dữ liệu không có (pool V3/V4 hoặc chưa thu).

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa thu creator của token này.

## Link explorer

- Token: https://basescan.org/token/0x4ed4e862860bed51a9570b96d89af5e1b0efefed
- Pool: https://basescan.org/address/0xc9034c3e7f58003e6ae0c8438e7c8f4598d5acaa
- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.

## Dữ liệu không có / hạn chế

- swap (không có file swap đã thu cho pool này)
- tóm tắt LP (lp_summary)
- sự kiện Mint/Burn/Sync của pool
- holder snapshot (chưa dựng cho token này)
- creator EVM

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
