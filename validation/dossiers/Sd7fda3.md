# Hồ sơ Sd7fda3

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v2
- Token: `0xc56c7a0eaa804f854b536a5f3d5f49d2ec4b12b8`
- Pool: `0x2aeee741fa1e21120a21e57db9ee545428e683c9`
- Cutoff của token: 2026-06-27 (hết ngày UTC); ngày/khung cần xem: 2026-06-27 (cửa sổ 2026-06-21 .. trước 2026-06-28)
- Dữ kiện ban đầu: Cutoff 2026-06-27; cửa sổ của ca 2026-06-21 đến 2026-06-27; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -41.6%; swap đã thu trong cửa sổ: 315 log (315 giao dịch duy nhất), 127 ví duy nhất, tỷ lệ log mua 0.44

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-18 | 9.212e-06 | 9.319e-06 | 8.828e-06 | 8.956e-06 | -2.8% | 7,055 | -64.0% |  |
| 2026-06-19 | 8.956e-06 | 9.109e-06 | 8.894e-06 | 9.109e-06 | +1.7% | 10,827 | +53.5% |  |
| 2026-06-20 | 9.109e-06 | 9.176e-06 | 9.033e-06 | 9.147e-06 | +0.4% | 5,594 | -48.3% |  |
| 2026-06-21 | 9.147e-06 | 9.198e-06 | 8.938e-06 | 9.041e-06 | -1.2% | 10,388 | +85.7% |  |
| 2026-06-22 | 9.041e-06 | 9.332e-06 | 8.986e-06 | 8.989e-06 | -0.6% | 5,950 | -42.7% |  |
| 2026-06-23 | 8.989e-06 | 9.15e-06 | 7.859e-06 | 7.934e-06 | -11.7% | 24,039 | +304.0% |  |
| 2026-06-24 | 7.934e-06 | 8.023e-06 | 7.377e-06 | 7.875e-06 | -0.7% | 13,179 | -45.2% |  |
| 2026-06-25 | 7.875e-06 | 8.064e-06 | 7.41e-06 | 7.501e-06 | -4.7% | 10,606 | -19.5% |  |
| 2026-06-26 | 7.501e-06 | 7.64e-06 | 7.356e-06 | 7.567e-06 | +0.9% | 3,150 | -70.3% |  |
| 2026-06-27 | 7.567e-06 | 7.73e-06 | 7.514e-06 | 7.514e-06 | -0.7% | 3,440 | +9.2% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-21 đến hết 2026-06-27 (UTC). Swap đã thu của pool phủ 2026-06-21 00:48 .. 2026-06-27 23:47 UTC (315 swap).

- Số log swap: 315 (315 giao dịch duy nhất; mua 139, bán 176; tỷ lệ log mua 0.44); số ví duy nhất: 127. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 17.25 / bán 25.59 WETH (tỷ lệ volume mua 0.40); 3 ví lớn nhất chiếm 31% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-06-21 | 47 | 47 | 32 | 0.47 | 6.014 |
| 2026-06-22 | 43 | 43 | 29 | 0.28 | 3.418 |
| 2026-06-23 | 65 | 65 | 41 | 0.45 | 14.44 |
| 2026-06-24 | 54 | 54 | 31 | 0.50 | 8.197 |
| 2026-06-25 | 46 | 46 | 30 | 0.46 | 6.58 |
| 2026-06-26 | 31 | 31 | 21 | 0.55 | 2.013 |
| 2026-06-27 | 29 | 29 | 19 | 0.38 | 2.176 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0xd657…2f48`](https://etherscan.io/address/0xd657f93b17fd1fb6537162e879bc9a711ba42f48) | 0 | 2 | 0 | 6.129 | -6.129 | 0.00 | 14.3% |
| [`0xcf7e…7573`](https://etherscan.io/address/0xcf7e09e344a2cd692be45fdda137180427f97573) | 20 | 42 | 1.819 | 1.901 | -0.08231 | 0.96 | 8.7% |
| [`0xb3f4…6da4`](https://etherscan.io/address/0xb3f41fafa49be49ba446f4cb145c4d9a07336da4) | 0 | 5 | 0 | 3.399 | -3.399 | 0.00 | 7.9% |
| [`0xf48e…fd58`](https://etherscan.io/address/0xf48e94ab3bf4cab38ad31f62b9fb23c30f55fd58) | 1 | 0 | 2.985 | 0 | 2.985 | 0.00 | 7.0% |
| [`0x3aec…c28f`](https://etherscan.io/address/0x3aecfe7526c3c61ff1eb8a7e5bb59c50b2ebc28f) | 0 | 1 | 0 | 2.069 | -2.069 | 0.00 | 4.8% |
| [`0x2b99…01da`](https://etherscan.io/address/0x2b992c1bf221e899f442a08dcb9e4e44379c01da) | 2 | 0 | 1.731 | 0 | 1.731 | 0.00 | 4.0% |
| [`0xfe18…d1ef`](https://etherscan.io/address/0xfe18b179c1c091063f08a644e986d1530ac5d1ef) | 0 | 10 | 0 | 1.621 | -1.621 | 0.00 | 3.8% |
| [`0x0a66…c38f`](https://etherscan.io/address/0x0a667209a556631bb45c390084e1816d0079c38f) | 3 | 6 | 0.7373 | 0.8319 | -0.09466 | 0.89 | 3.7% |
| [`0x12b6…aa5a`](https://etherscan.io/address/0x12b6f12df1f879b586a5f494b15aeaf6b202aa5a) | 2 | 0 | 1.152 | 0 | 1.152 | 0.00 | 2.7% |
| [`0xdc15…4051`](https://etherscan.io/address/0xdc15395e1eac6d016f980c6e9936eba4f6234051) | 0 | 1 | 0 | 1.147 | -1.147 | 0.00 | 2.7% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-27, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Tóm tắt LP: dữ liệu không có cho token/pool này.

Sự kiện Mint/Burn/Sync: dữ liệu không có (pool V3/V4 hoặc chưa thu).

## Holder tại cutoff

Dữ liệu không có: chưa dựng holder snapshot cho token này.

## Creator

Dữ liệu không có: chưa thu creator của token này.

## Link explorer

- Token: https://etherscan.io/token/0xc56c7a0eaa804f854b536a5f3d5f49d2ec4b12b8
- Pool: https://etherscan.io/address/0x2aeee741fa1e21120a21e57db9ee545428e683c9
- Ví lớn nhất #1: https://etherscan.io/address/0xd657f93b17fd1fb6537162e879bc9a711ba42f48
- Ví lớn nhất #2: https://etherscan.io/address/0xcf7e09e344a2cd692be45fdda137180427f97573
- Ví lớn nhất #3: https://etherscan.io/address/0xb3f41fafa49be49ba446f4cb145c4d9a07336da4
- Ví lớn nhất #4: https://etherscan.io/address/0xf48e94ab3bf4cab38ad31f62b9fb23c30f55fd58
- Ví lớn nhất #5: https://etherscan.io/address/0x3aecfe7526c3c61ff1eb8a7e5bb59c50b2ebc28f
- Giao dịch minh hoạ #1: https://etherscan.io/tx/0xefd357f9ea9843078e51e9f013735bca7b159637de1239df9c0584ecba76aa9f
- Giao dịch minh hoạ #2: https://etherscan.io/tx/0x75ff8c2b9851baab843432a55389e1087a999b3b557d19db768607874b7619cf
- Giao dịch minh hoạ #3: https://etherscan.io/tx/0x060e740b240598fd6e068f6334ce7e8ac02a2fbfb49361aa9ec1346ec62f9675
- Giao dịch minh hoạ #4: https://etherscan.io/tx/0xc5704edf7baed435e0b23251ed869f916fe9b7aaaf14a997e81746e7721b05ce
- Giao dịch minh hoạ #5: https://etherscan.io/tx/0x85be5b0ca2b3c43555555ca3390c5b7805dd87fac46b6efc2cd570b1f12d47d9

## Dữ liệu không có / hạn chế

- tóm tắt LP (lp_summary)
- sự kiện Mint/Burn/Sync của pool
- holder snapshot (chưa dựng cho token này)
- creator EVM

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
