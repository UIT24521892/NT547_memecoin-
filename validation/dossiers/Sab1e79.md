# Hồ sơ Sab1e79

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap-v3-base
- Token: `0xac1bd2486aaf3b5c0fc3fd868558b082a531b2b4`
- Pool: `0x4b0aaf3ebb163dd45f663b38b6d93f6093ebc2d3`
- Cutoff của token: 2026-06-13 (hết ngày UTC); ngày/khung cần xem: 2026-06-13 (cửa sổ 2026-06-07 .. trước 2026-06-14)
- Dữ kiện ban đầu: Cutoff 2026-06-13; cửa sổ của ca 2026-06-07 đến 2026-06-13; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -11.4%; swap đã thu trong cửa sổ: không có dữ liệu

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

**Lưu ý:** không có swap đã thu trong cửa sổ này, nên các câu hỏi về ví không trả lời được từ hồ sơ. Xem explorer; nếu không đủ bằng chứng thì chọn `unclear`.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-04 | 0.000142 | 0.000142 | 0.0001227 | 0.0001298 | -8.5% | 109,842 | +367.4% |  |
| 2026-06-05 | 0.0001298 | 0.0001317 | 0.0001143 | 0.000121 | -6.8% | 48,696 | -55.7% |  |
| 2026-06-06 | 0.000121 | 0.000122 | 0.0001155 | 0.000122 | +0.8% | 11,911 | -75.5% |  |
| 2026-06-07 | 0.000122 | 0.0001269 | 0.0001207 | 0.0001247 | +2.2% | 19,663 | +65.1% |  |
| 2026-06-08 | 0.0001247 | 0.0001262 | 0.0001131 | 0.0001232 | -1.2% | 53,124 | +170.2% |  |
| 2026-06-09 | 0.0001232 | 0.0001232 | 0.0001161 | 0.000118 | -4.2% | 8,419 | -84.2% |  |
| 2026-06-10 | 0.000118 | 0.0001209 | 0.0001165 | 0.0001165 | -1.2% | 12,884 | +53.0% |  |
| 2026-06-11 | 0.0001165 | 0.0001268 | 0.0001165 | 0.0001268 | +8.8% | 18,733 | +45.4% |  |
| 2026-06-12 | 0.0001268 | 0.0001328 | 0.0001248 | 0.0001252 | -1.2% | 30,222 | +61.3% |  |
| 2026-06-13 | 0.0001252 | 0.0001387 | 0.0001244 | 0.0001376 | +9.9% | 27,493 | -9.0% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Dữ liệu không có: chưa thu swap cho pool này.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-13, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Tóm tắt LP: dữ liệu không có cho token/pool này.

Sự kiện Mint/Burn/Sync: dữ liệu không có (pool V3/V4 hoặc chưa thu).

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa thu creator của token này.

## Link explorer

- Token: https://basescan.org/token/0xac1bd2486aaf3b5c0fc3fd868558b082a531b2b4
- Pool: https://basescan.org/address/0x4b0aaf3ebb163dd45f663b38b6d93f6093ebc2d3
- Giao dịch minh hoạ: không có (không có swap đã thu trong cửa sổ); dùng tab giao dịch của token/pool.

## Dữ liệu không có / hạn chế

- swap (không có file swap đã thu cho pool này)
- tóm tắt LP (lp_summary)
- sự kiện Mint/Burn/Sync của pool
- holder snapshot (chưa dựng cho token này)
- creator EVM

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
