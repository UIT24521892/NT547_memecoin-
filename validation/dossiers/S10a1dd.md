# Hồ sơ S10a1dd

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap_v3 (v3)
- Token: `0xdebb55124fdd5fcd7b4fce5f2ee1bda4858dea70`
- Pool: `0x5160f7777a3fc0d94ae3c46269d11e6999d32d6b`
- Cutoff của token: 2026-06-15 (hết ngày UTC); ngày/khung cần xem: 2026-06-15 (cửa sổ 2026-06-09 .. trước 2026-06-16)
- Dữ kiện ban đầu: Cutoff 2026-06-15; cửa sổ của ca 2026-06-09 đến 2026-06-15; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +227.3%; swap đã thu trong cửa sổ: 30250 log (30250 giao dịch duy nhất), 1773 ví duy nhất, tỷ lệ log mua 0.47

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-08 | 1.014e-05 | 7.055e-05 | 1.014e-05 | 5.342e-05 | n/a | 214,015 | n/a |  |
| 2026-06-09 | 5.342e-05 | 0.0001131 | 5.342e-05 | 9.649e-05 | +80.6% | 432,346 | +102.0% |  |
| 2026-06-10 | 9.649e-05 | 0.0001311 | 8.566e-05 | 0.0001072 | +11.1% | 445,758 | +3.1% |  |
| 2026-06-11 | 0.0001072 | 0.0001498 | 0.0001003 | 0.0001477 | +37.8% | 396,579 | -11.0% |  |
| 2026-06-12 | 0.0001477 | 0.0001949 | 8.074e-05 | 9.145e-05 | -38.1% | 481,530 | +21.4% |  |
| 2026-06-13 | 9.145e-05 | 0.0002806 | 4.883e-05 | 0.0001895 | +107.2% | 634,191 | +31.7% |  |
| 2026-06-14 | 0.0001895 | 0.0002121 | 9.984e-05 | 0.0001775 | -6.3% | 197,166 | -68.9% |  |
| 2026-06-15 | 0.0001775 | 0.0003374 | 0.0001727 | 0.0003158 | +77.9% | 469,149 | +137.9% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-09 đến hết 2026-06-15 (UTC). Swap đã thu của pool phủ 2026-06-09 00:00 .. 2026-06-15 23:59 UTC (30,250 swap).

- Số log swap: 30250 (30250 giao dịch duy nhất; mua 14332, bán 15918; tỷ lệ log mua 0.47); số ví duy nhất: 1773. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 918.1 / bán 908.5 WETH (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 3% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-06-09 | 5268 | 5268 | 865 | 0.44 | 260.8 |
| 2026-06-10 | 5627 | 5627 | 1335 | 0.44 | 274.2 |
| 2026-06-11 | 3888 | 3888 | 1030 | 0.45 | 239.9 |
| 2026-06-12 | 4501 | 4501 | 1089 | 0.48 | 289.3 |
| 2026-06-13 | 4643 | 4643 | 1150 | 0.49 | 378.9 |
| 2026-06-14 | 1997 | 1997 | 825 | 0.49 | 117.9 |
| 2026-06-15 | 4326 | 4326 | 1117 | 0.53 | 265.4 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0x082c…0631`](https://basescan.org/address/0x082cfc3e215962d44f05a5276ec81d3e57010631) | 55 | 78 | 13.45 | 12.72 | 0.7241 | 0.95 | 1.4% |
| [`0xba8f…3087`](https://basescan.org/address/0xba8f20df767e849bb1b6781c9db69d3755763087) | 58 | 64 | 7.379 | 6.969 | 0.4107 | 0.94 | 0.8% |
| [`0xa659…e1a9`](https://basescan.org/address/0xa65960240859ae4798847df3249e38c855c2e1a9) | 50 | 61 | 6.323 | 6.359 | -0.03568 | 0.99 | 0.7% |
| [`0xba7f…02d0`](https://basescan.org/address/0xba7f16960c652e52390163c2762567e52ee702d0) | 46 | 51 | 6.171 | 6.319 | -0.1481 | 0.98 | 0.7% |
| [`0x6672…1898`](https://basescan.org/address/0x6672c687fa506e1fb56ef54198ae43977d391898) | 35 | 33 | 6.844 | 5.354 | 1.49 | 0.78 | 0.7% |
| [`0xbaf4…b9dc`](https://basescan.org/address/0xbaf43255959e37ba7d6862e6523771a598a5b9dc) | 49 | 51 | 5.575 | 5.346 | 0.2294 | 0.96 | 0.6% |
| [`0x1f39…8c0a`](https://basescan.org/address/0x1f3988e34eda5c432e1d6a32c10c0a0cf1ca8c0a) | 45 | 36 | 6.388 | 4.128 | 2.26 | 0.65 | 0.6% |
| [`0x07e4…9704`](https://basescan.org/address/0x07e43f48686388924e46a3d4ef30b104162d9704) | 40 | 32 | 6.122 | 4.326 | 1.796 | 0.71 | 0.6% |
| [`0x5841…afaa`](https://basescan.org/address/0x5841608072c056ae95cb77a349e90819ba38afaa) | 46 | 60 | 5.066 | 5.296 | -0.23 | 0.96 | 0.6% |
| [`0xc1ef…b48e`](https://basescan.org/address/0xc1ef3767fd2fc7e29bca5b002e2fb0019382b48e) | 39 | 41 | 5.077 | 4.722 | 0.3553 | 0.93 | 0.5% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-15, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Trạng thái LP đã thu: không hỗ trợ (pool v3: vị thế là NFT/sổ cái singleton, không có LP ERC-20). Pool V3/V4 quản lý thanh khoản bằng NFT/sổ cái singleton nên không có token LP để tra.

Không có sự kiện Mint/Burn đã thu cho pool này (có thể ngoài khoảng thu).

## Holder tại cutoff

Snapshot tại 2026-06-15 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 1747 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 12.9% tổng số dư đã dựng; top-1 1.9% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0x5160…2d6b`](https://basescan.org/address/0x5160f7777a3fc0d94ae3c46269d11e6999d32d6b) | 9.40% | pool,contract |
| [`0x082c…0631`](https://basescan.org/address/0x082cfc3e215962d44f05a5276ec81d3e57010631) | 1.93% | - |
| [`0x6672…1898`](https://basescan.org/address/0x6672c687fa506e1fb56ef54198ae43977d391898) | 1.82% | - |
| [`0x1f39…8c0a`](https://basescan.org/address/0x1f3988e34eda5c432e1d6a32c10c0a0cf1ca8c0a) | 1.74% | - |
| [`0xa659…e1a9`](https://basescan.org/address/0xa65960240859ae4798847df3249e38c855c2e1a9) | 1.72% | - |
| [`0x07e4…9704`](https://basescan.org/address/0x07e43f48686388924e46a3d4ef30b104162d9704) | 1.24% | - |
| [`0x8392…3be3`](https://basescan.org/address/0x8392713f66921d4275dcf149ef116653fc843be3) | 1.06% | - |
| [`0xba8f…3087`](https://basescan.org/address/0xba8f20df767e849bb1b6781c9db69d3755763087) | 0.93% | - |

## Creator

- Creator: [`0x3140…f107`](https://basescan.org/address/0x31403753f7db73492f5fcecc62e931131eacf107); deploy lúc 2026-06-08 10:07 UTC; giao dịch tạo [tx](https://basescan.org/tx/0xee8ff26cd9d762e26c88fbd3ed4490daadf8852cd990e826224f7914dbe85cd8)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://basescan.org/token/0xdebb55124fdd5fcd7b4fce5f2ee1bda4858dea70
- Pool: https://basescan.org/address/0x5160f7777a3fc0d94ae3c46269d11e6999d32d6b
- Ví lớn nhất #1: https://basescan.org/address/0x082cfc3e215962d44f05a5276ec81d3e57010631
- Ví lớn nhất #2: https://basescan.org/address/0xba8f20df767e849bb1b6781c9db69d3755763087
- Ví lớn nhất #3: https://basescan.org/address/0xa65960240859ae4798847df3249e38c855c2e1a9
- Ví lớn nhất #4: https://basescan.org/address/0xba7f16960c652e52390163c2762567e52ee702d0
- Ví lớn nhất #5: https://basescan.org/address/0x6672c687fa506e1fb56ef54198ae43977d391898
- Giao dịch minh hoạ #1: https://basescan.org/tx/0x3da895fda941bb514d7d80f2fb8d230b582e25d3cd6fc324d3d4e1dfc28a70f7
- Giao dịch minh hoạ #2: https://basescan.org/tx/0x9df3147e3856f6482829960f76a1ea2973ccb91eeb7a562a7ad32192581ec090
- Giao dịch minh hoạ #3: https://basescan.org/tx/0x896cbb93fde2323324de76867b59034c527fdbb080aedf931dc349d31e6b2453
- Giao dịch minh hoạ #4: https://basescan.org/tx/0x756906d527ef8ebaf7401dbe546521efee179cc862d4471386f7f915359f3a80
- Giao dịch minh hoạ #5: https://basescan.org/tx/0xfc199176f0f8495dc99b0c16f8094227eafc1609bb1e17c00c354f9b94d49c93

## Dữ liệu không có / hạn chế

- (không có mục nào thiếu)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
