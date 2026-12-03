# Hồ sơ Sfaf202

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap_v4 (v4)
- Token: `0x5b3ead9419ac7ee197322c3865a5b870baf39ba3`
- Pool: `0xab3c4d072c36f6cefbfe467f2a73ff0836a9dbec2b3162e4a35c1cd046daf8fe`
- Cutoff của token: 2026-06-15 (hết ngày UTC); ngày/khung cần xem: 2026-06-14 (cửa sổ 2026-06-14 .. trước 2026-06-15)
- Dữ kiện ban đầu: Cutoff 2026-06-15; cửa sổ của ca 2026-06-14 đến 2026-06-14; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -25.0%; swap đã thu trong cửa sổ: 2 log (2 giao dịch duy nhất), 2 ví duy nhất, tỷ lệ log mua 0.00

## Câu hỏi cần trả lời

Trong ngày của ca, vài ví có mua và bán lượng gần bằng nhau (mục "Top ví theo volume", cột cân bằng mua/bán) không? Các ví đó lặp lại ở nhiều ngày, hay là ví lâu đời giao dịch nhiều token (market maker/bot)? Có cùng nguồn cấp vốn không (explorer, trang ví)? Loại trừ giải thích hợp lệ ở codebook Mục 4.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-10 | 3.356e-07 | 3.956e-07 | 2.356e-07 | 2.356e-07 | -29.8% | 16,510 | -76.8% |  |
| 2026-06-11 | 2.356e-07 | 2.429e-07 | 2.351e-07 | 2.375e-07 | +0.8% | 379 | -97.7% |  |
| 2026-06-12 | 2.375e-07 | 2.375e-07 | 2.321e-07 | 2.334e-07 | -1.7% | 117 | -69.3% |  |
| 2026-06-13 | 2.334e-07 | 2.351e-07 | 2.325e-07 | 2.351e-07 | +0.7% | 8 | -93.2% |  |
| 2026-06-14 | 2.351e-07 | 2.351e-07 | 2.306e-07 | 2.306e-07 | -1.9% | 79 | +904.4% | cửa sổ ca |
| 2026-06-15 | 2.306e-07 | 2.546e-07 | 2.306e-07 | 2.517e-07 | +9.2% | 34 | -57.3% | cutoff |
| 2026-06-16 | 2.517e-07 | 2.517e-07 | 2.479e-07 | 2.479e-07 | -1.5% | 3 | -92.2% |  |
| 2026-06-17 | 2.479e-07 | 2.479e-07 | 2.402e-07 | 2.402e-07 | -3.1% | 8 | +188.3% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-14 đến hết 2026-06-14 (UTC). Swap đã thu của pool phủ 2026-06-09 00:00 .. 2026-06-15 20:28 UTC (917 swap).

- Số log swap: 2 (2 giao dịch duy nhất; mua 0, bán 2; tỷ lệ log mua 0.00); số ví duy nhất: 2. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 0 / bán 0.04773 WETH (tỷ lệ volume mua 0.00); 3 ví lớn nhất chiếm 100% volume

### Top 2 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0x4337…7b1f`](https://basescan.org/address/0x43370308b53e3611521ba48e2f7632a5644d7b1f) | 0 | 1 | 0 | 0.04763 | -0.04763 | 0.00 | 99.8% |
| [`0x2aac…fdd0`](https://basescan.org/address/0x2aace23408c018025ab7821c028cdf5a514ffdd0) | 0 | 1 | 0 | 0.0001033 | -0.0001033 | 0.00 | 0.2% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-15, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Trạng thái LP đã thu: không hỗ trợ (pool v4: vị thế là NFT/sổ cái singleton, không có LP ERC-20). Pool V3/V4 quản lý thanh khoản bằng NFT/sổ cái singleton nên không có token LP để tra.

Không có sự kiện Mint/Burn đã thu cho pool này (có thể ngoài khoảng thu).

## Holder tại cutoff

Snapshot tại 2026-06-15 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 161 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 4.8% tổng số dư đã dựng; top-1 1.5% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0x4985…2b2b`](https://basescan.org/address/0x498581ff718922c3f8e6a244956af099b2652b2b) | 93.76% | pool,contract |
| [`0xf7c0…55b1`](https://basescan.org/address/0xf7c0d9aee226b632a25b1c096d8c285ed20d55b1) | 1.55% | - |
| [`0x33dc…230e`](https://basescan.org/address/0x33dc632925643cf40b3eaa3548850a905572230e) | 1.35% | - |
| [`0xa0be…de22`](https://basescan.org/address/0xa0be9112d0c73ae47cd2378be7cf934db2f7de22) | 0.54% | - |
| [`0x9e28…deea`](https://basescan.org/address/0x9e28f801ee911b411aad95a66243398280e9deea) | 0.39% | - |
| [`0x77c1…99d3`](https://basescan.org/address/0x77c17fc77c66b2dae04ce2cf3a6fe35912a599d3) | 0.24% | - |
| [`0x4123…2237`](https://basescan.org/address/0x4123ffc81579e38dfff74b75d8bdf21c41e62237) | 0.16% | - |
| [`0x50a4…441d`](https://basescan.org/address/0x50a456aae04672adf6979a86b1d54ab6c230441d) | 0.16% | - |

## Creator

- Creator: [`0x4ed0…caab`](https://basescan.org/address/0x4ed01522d6d4193f98f2be67460cb38078adcaab); deploy lúc 2026-06-08 19:28 UTC; giao dịch tạo [tx](https://basescan.org/tx/0xdb06c24e59fe709e2d71b9b93373828e9327412acb197f7332d338514095f3a8); factory [`0xf0b5…7229`](https://basescan.org/address/0xf0b5141dd9096254b2ca624dff26024f46087229)
- Số token của creator này trong dữ liệu đã thu của đồ án: 2 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://basescan.org/token/0x5b3ead9419ac7ee197322c3865a5b870baf39ba3
- Pool Uniswap V4 (không có trang địa chỉ), pool id: `0xab3c4d072c36f6cefbfe467f2a73ff0836a9dbec2b3162e4a35c1cd046daf8fe` — xem qua token và giao dịch
- Ví lớn nhất #1: https://basescan.org/address/0x43370308b53e3611521ba48e2f7632a5644d7b1f
- Ví lớn nhất #2: https://basescan.org/address/0x2aace23408c018025ab7821c028cdf5a514ffdd0
- Giao dịch minh hoạ #1: https://basescan.org/tx/0x4ce5fcee53ee6db43f1c6f9c1c671f8427baa2ea9d682725c97f1e9928aa01bb
- Giao dịch minh hoạ #2: https://basescan.org/tx/0x5eda99b48746fe98c199a7843a675d82f980d9c1d54e508c15ea2c28e7672b5b

## Dữ liệu không có / hạn chế

- (không có mục nào thiếu)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
