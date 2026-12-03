# Hồ sơ Sbdf10a

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v2
- Token: `0xcf0c122c6b73ff809c693db761e7baebe62b6a2e`
- Pool: `0xca7c2771d248dcbe09eabe0ce57a62e18da178c0`
- Cutoff của token: 2026-07-12 (hết ngày UTC); ngày/khung cần xem: 2026-07-12 (cửa sổ 2026-07-06 .. trước 2026-07-13)
- Dữ kiện ban đầu: Cutoff 2026-07-12; cửa sổ của ca 2026-07-06 đến 2026-07-12; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -23.4%; swap đã thu trong cửa sổ: 584 log (343 giao dịch duy nhất), 119 ví duy nhất, tỷ lệ log mua 0.17

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-07-03 | 2.21e-05 | 2.44e-05 | 2.206e-05 | 2.416e-05 | +9.3% | 135,811 | +131.1% |  |
| 2026-07-04 | 2.416e-05 | 2.445e-05 | 2.368e-05 | 2.402e-05 | -0.6% | 123,526 | -9.0% |  |
| 2026-07-05 | 2.402e-05 | 2.413e-05 | 2.336e-05 | 2.396e-05 | -0.2% | 115,257 | -6.7% |  |
| 2026-07-06 | 2.396e-05 | 2.396e-05 | 2.294e-05 | 2.363e-05 | -1.4% | 33,864 | -70.6% |  |
| 2026-07-07 | 2.363e-05 | 2.363e-05 | 2.28e-05 | 2.297e-05 | -2.8% | 28,869 | -14.8% |  |
| 2026-07-08 | 2.297e-05 | 2.297e-05 | 2.224e-05 | 2.229e-05 | -2.9% | 17,233 | -40.3% |  |
| 2026-07-09 | 2.229e-05 | 2.29e-05 | 2.221e-05 | 2.279e-05 | +2.2% | 36,350 | +110.9% |  |
| 2026-07-10 | 2.279e-05 | 2.359e-05 | 2.277e-05 | 2.351e-05 | +3.2% | 91,673 | +152.2% |  |
| 2026-07-11 | 2.351e-05 | 2.356e-05 | 2.305e-05 | 2.305e-05 | -2.0% | 53,488 | -41.7% |  |
| 2026-07-12 | 2.305e-05 | 2.306e-05 | 2.233e-05 | 2.239e-05 | -2.8% | 41,113 | -23.1% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-07-06 đến hết 2026-07-12 (UTC). Swap đã thu của pool phủ 2026-07-06 00:17 .. 2026-07-12 23:39 UTC (584 swap).

- Số log swap: 584 (343 giao dịch duy nhất; mua 102, bán 482; tỷ lệ log mua 0.17); số ví duy nhất: 119. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 56.63 / bán 114.1 WETH (tỷ lệ volume mua 0.33); 3 ví lớn nhất chiếm 36% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-07-06 | 93 | 57 | 31 | 0.23 | 19.09 |
| 2026-07-07 | 78 | 45 | 23 | 0.15 | 17.31 |
| 2026-07-08 | 24 | 15 | 12 | 0.25 | 9.871 |
| 2026-07-09 | 72 | 49 | 30 | 0.36 | 20.81 |
| 2026-07-10 | 115 | 69 | 30 | 0.20 | 51.26 |
| 2026-07-11 | 119 | 64 | 31 | 0.08 | 29.61 |
| 2026-07-12 | 83 | 44 | 18 | 0.06 | 22.77 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0x5b43…efd1`](https://etherscan.io/address/0x5b43453fce04b92e190f391a83136bfbecedefd1) | 23 | 0 | 23.06 | 0 | 23.06 | 0.00 | 13.5% |
| [`0xbee8…b008`](https://etherscan.io/address/0xbee898bca98a5b6de7323eeca168a775c566b008) | 2 | 62 | 0.9293 | 20.83 | -19.9 | 0.04 | 12.7% |
| [`0xbee7…b006`](https://etherscan.io/address/0xbee771bdfd802a8a6e3c040902aec1be1a11b006) | 0 | 42 | 0 | 16.29 | -16.29 | 0.00 | 9.5% |
| [`0xbee1…e013`](https://etherscan.io/address/0xbee12bd9a3b777b29fecf6097f18aec13db6e013) | 1 | 44 | 0.4136 | 12.34 | -11.93 | 0.03 | 7.5% |
| [`0x028a…c3d3`](https://etherscan.io/address/0x028a1f5927bdc9164b038db1059b3f44f56ec3d3) | 11 | 42 | 6.429 | 6.144 | 0.2849 | 0.96 | 7.4% |
| [`0xbee4…9011`](https://etherscan.io/address/0xbee4b69f6821ee7196182788392ff188bac99011) | 1 | 28 | 0.4994 | 11.25 | -10.75 | 0.04 | 6.9% |
| [`0xbee2…7014`](https://etherscan.io/address/0xbee2a0be64fbf551424c9a66f837a28aefc97014) | 2 | 30 | 1.805 | 9.121 | -7.316 | 0.20 | 6.4% |
| [`0xbee6…8004`](https://etherscan.io/address/0xbee6a469e91e8787d44455e38318769e02f88004) | 0 | 24 | 0 | 7.66 | -7.66 | 0.00 | 4.5% |
| [`0xbee0…1005`](https://etherscan.io/address/0xbee018a99073a0d838d2412add382db3af711005) | 1 | 24 | 0.5231 | 6.567 | -6.044 | 0.08 | 4.2% |
| [`0xf20e…8fde`](https://etherscan.io/address/0xf20e67f0fa99ed46b95a31f9927577b2086a8fde) | 0 | 6 | 0 | 6.975 | -6.975 | 0.00 | 4.1% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-12, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Tóm tắt LP: dữ liệu không có cho token/pool này.

Sự kiện Mint/Burn/Sync: dữ liệu không có (pool V3/V4 hoặc chưa thu).

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa thu creator của token này.

## Link explorer

- Token: https://etherscan.io/token/0xcf0c122c6b73ff809c693db761e7baebe62b6a2e
- Pool: https://etherscan.io/address/0xca7c2771d248dcbe09eabe0ce57a62e18da178c0
- Ví lớn nhất #1: https://etherscan.io/address/0x5b43453fce04b92e190f391a83136bfbecedefd1
- Ví lớn nhất #2: https://etherscan.io/address/0xbee898bca98a5b6de7323eeca168a775c566b008
- Ví lớn nhất #3: https://etherscan.io/address/0xbee771bdfd802a8a6e3c040902aec1be1a11b006
- Ví lớn nhất #4: https://etherscan.io/address/0xbee12bd9a3b777b29fecf6097f18aec13db6e013
- Ví lớn nhất #5: https://etherscan.io/address/0x028a1f5927bdc9164b038db1059b3f44f56ec3d3
- Giao dịch minh hoạ #1: https://etherscan.io/tx/0x0ffa6a4838abd02114707eb9aa0450bbe4ca8e2479cdc774edb97a70b0568d56
- Giao dịch minh hoạ #2: https://etherscan.io/tx/0x3b30201b905328ea861e6927244a90af61ec203e3977699ceed489eb7a748174
- Giao dịch minh hoạ #3: https://etherscan.io/tx/0xd272ba1736b6733e6fd8e2a0c7cca23694102ef2500c7c17750175aa40041671
- Giao dịch minh hoạ #4: https://etherscan.io/tx/0xe1ea8dd5cb65a6d5415e968b827299454e84ac1bcc23ba16d4f7e89276167406
- Giao dịch minh hoạ #5: https://etherscan.io/tx/0x59e2c303dec1b98929395ad4919446f44fb59b3175540a5f384126270eeea4e8

## Dữ liệu không có / hạn chế

- tóm tắt LP (lp_summary)
- sự kiện Mint/Burn/Sync của pool
- holder snapshot (chưa dựng cho token này)
- creator EVM

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
