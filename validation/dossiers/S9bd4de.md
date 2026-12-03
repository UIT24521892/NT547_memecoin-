# Hồ sơ S9bd4de

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: base; DEX: uniswap_v4 (v4)
- Token: `0x9f8b110a1d599043a94a7ef09f128286a4ce1ba3`
- Pool: `0xf806985a675c6c3c6c879520b39df2e536fba403f7c669292f194e0a5efec2b5`
- Cutoff của token: 2026-06-10 (hết ngày UTC); ngày/khung cần xem: 2026-06-04 (cửa sổ 2026-06-04 .. trước 2026-06-05)
- Dữ kiện ban đầu: Cutoff 2026-06-10; cửa sổ của ca 2026-06-04 đến 2026-06-04; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -21.2%; swap đã thu trong cửa sổ: 3015 log (1964 giao dịch duy nhất), 468 ví duy nhất, tỷ lệ log mua 0.35

## Câu hỏi cần trả lời

Giá nhảy là do vài lệnh mua lớn trong pool rất mỏng (ít ví, mua gần hết volume), hay do nhiều ví độc lập? Thanh khoản vừa được thêm hoặc rút quanh ngày này không? Có tin tức/niêm yết?

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-03 | 2.015e-07 | 2.399e-06 | 1.989e-07 | 1.231e-06 | n/a | 728,390 | n/a |  |
| 2026-06-04 | 1.231e-06 | 4.887e-06 | 1.089e-06 | 2.604e-06 | +111.5% | 616,514 | -15.4% | cửa sổ ca |
| 2026-06-05 | 2.604e-06 | 4.559e-06 | 2.108e-06 | 3.24e-06 | +24.4% | 262,486 | -57.4% |  |
| 2026-06-06 | 3.24e-06 | 5.732e-06 | 2.519e-06 | 4.143e-06 | +27.8% | 193,230 | -26.4% |  |
| 2026-06-07 | 4.143e-06 | 5.255e-06 | 3.402e-06 | 3.976e-06 | -4.0% | 119,442 | -38.2% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-04 đến hết 2026-06-04 (UTC). Swap đã thu của pool phủ 2026-06-04 00:13 .. 2026-06-10 23:38 UTC (7,777 swap).

- Số log swap: 3015 (1964 giao dịch duy nhất; mua 1049, bán 1966; tỷ lệ log mua 0.35); số ví duy nhất: 468. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 180.7 / bán 167 WETH (tỷ lệ volume mua 0.52); 3 ví lớn nhất chiếm 7% volume

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0xfad2…0bd2`](https://basescan.org/address/0xfad2c5da2a56631e588ef8ab618c9942498d0bd2) | 11 | 18 | 4.869 | 3.992 | 0.877 | 0.82 | 2.5% |
| [`0xce93…b6b8`](https://basescan.org/address/0xce931bf1f618e7c8d616b20c5d69277a0489b6b8) | 5 | 8 | 4.138 | 2.993 | 1.146 | 0.72 | 2.1% |
| [`0x18dd…8e25`](https://basescan.org/address/0x18dd3c14e34c1bc379f7538068c59160d9f68e25) | 22 | 23 | 6.708 | 0.1032 | 6.604 | 0.02 | 2.0% |
| [`0x9bc3…2815`](https://basescan.org/address/0x9bc334f083c0987b61aab0af84fd798d938e2815) | 5 | 8 | 3.967 | 2.72 | 1.247 | 0.69 | 1.9% |
| [`0xfc28…dea1`](https://basescan.org/address/0xfc280e9dd9a820474394caaedbc80ab6b3f4dea1) | 8 | 14 | 3.085 | 3.102 | -0.01699 | 0.99 | 1.8% |
| [`0xa246…2607`](https://basescan.org/address/0xa246036458de2906fda6cfaee444adc2019f2607) | 13 | 15 | 4.257 | 1.071 | 3.186 | 0.25 | 1.5% |
| [`0x56c2…8a8b`](https://basescan.org/address/0x56c262027e0de4aea31d2489529cb25d23e58a8b) | 22 | 22 | 4.995 | 0.02976 | 4.965 | 0.01 | 1.4% |
| [`0xca7d…4589`](https://basescan.org/address/0xca7ded7e4f4ba8ab3b10009236ae6d1b95094589) | 23 | 24 | 4.813 | 0.06016 | 4.753 | 0.01 | 1.4% |
| [`0xbb1d…c306`](https://basescan.org/address/0xbb1d4bb53940c3bcd6d683501f4351a2fda4c306) | 1 | 2 | 2.499 | 2.233 | 0.2656 | 0.89 | 1.4% |
| [`0x9689…a3e3`](https://basescan.org/address/0x9689b11b77d799181612227e474af7da3f49a3e3) | 3 | 7 | 1.98 | 2.722 | -0.7423 | 0.73 | 1.4% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-06-10, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Trạng thái LP đã thu: không hỗ trợ (pool v4: vị thế là NFT/sổ cái singleton, không có LP ERC-20). Pool V3/V4 quản lý thanh khoản bằng NFT/sổ cái singleton nên không có token LP để tra.

Không có sự kiện Mint/Burn đã thu cho pool này (có thể ngoài khoảng thu).

## Holder tại cutoff

Snapshot tại 2026-06-10 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 538 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 26.1% tổng số dư đã dựng; top-1 3.9% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0x4985…2b2b`](https://basescan.org/address/0x498581ff718922c3f8e6a244956af099b2652b2b) | 29.63% | pool,contract |
| [`0xbdf9…6544`](https://basescan.org/address/0xbdf938149ac6a781f94faa0ed45e6a0e984c6544) | 3.88% | - |
| [`0xc07d…91fc`](https://basescan.org/address/0xc07dd88d8ef56c38b4acdb03322ee0eb4a7391fc) | 3.18% | - |
| [`0x13df…92f7`](https://basescan.org/address/0x13df28343ab966ae28c5f13aea8632f14d2e92f7) | 3.04% | - |
| [`0x9b5d…04bf`](https://basescan.org/address/0x9b5daf8fe589a8fa66d7ff3c9ad5d18fb35504bf) | 3.02% | - |
| [`0x0cec…789b`](https://basescan.org/address/0x0cecbc83d5df2d45f3d08ecc68e3b9faf3b5789b) | 2.83% | - |
| [`0xd634…be9f`](https://basescan.org/address/0xd6348c903ba7c06a42bd8ad4f5213c976a92be9f) | 2.37% | - |
| [`0x165c…aad9`](https://basescan.org/address/0x165c2af1e86935e72df935e33fe1d3a9cfdfaad9) | 2.19% | - |

## Creator

- Creator: [`0x6a6f…be41`](https://basescan.org/address/0x6a6fb757b09178de160a39e1d82c9626ebd2be41); deploy lúc 2026-06-03 12:25 UTC; giao dịch tạo [tx](https://basescan.org/tx/0xdaa6784853559f4bab5cc5399bf4308442b79d61f173498a8270b88bfea839d2); factory [`0xf0b5…7229`](https://basescan.org/address/0xf0b5141dd9096254b2ca624dff26024f46087229)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://basescan.org/token/0x9f8b110a1d599043a94a7ef09f128286a4ce1ba3
- Pool Uniswap V4 (không có trang địa chỉ), pool id: `0xf806985a675c6c3c6c879520b39df2e536fba403f7c669292f194e0a5efec2b5` — xem qua token và giao dịch
- Ví lớn nhất #1: https://basescan.org/address/0xfad2c5da2a56631e588ef8ab618c9942498d0bd2
- Ví lớn nhất #2: https://basescan.org/address/0xce931bf1f618e7c8d616b20c5d69277a0489b6b8
- Ví lớn nhất #3: https://basescan.org/address/0x18dd3c14e34c1bc379f7538068c59160d9f68e25
- Ví lớn nhất #4: https://basescan.org/address/0x9bc334f083c0987b61aab0af84fd798d938e2815
- Ví lớn nhất #5: https://basescan.org/address/0xfc280e9dd9a820474394caaedbc80ab6b3f4dea1
- Giao dịch minh hoạ #1: https://basescan.org/tx/0x355c5afd9d35621fb15e6999c5b0a19008ba40667b7150622786f1dd5e53dfd7
- Giao dịch minh hoạ #2: https://basescan.org/tx/0x9450c3f34532ffa7a91e545a7e83911ad43279eea411bfed244f001fe6e1c4bc
- Giao dịch minh hoạ #3: https://basescan.org/tx/0x766ad3e9965f4ff8473cea3852da974afb2bfb856036773b58ca3400db65bdcc
- Giao dịch minh hoạ #4: https://basescan.org/tx/0xaa5216fc2759a3e63b4b211d81e6e50dc1726c8b9350b5ddaa4c44458d822d9c
- Giao dịch minh hoạ #5: https://basescan.org/tx/0x3be1db853b6c610a17bbb4feafaa28ac596287becb9855350838c39805a90fcd

## Dữ liệu không có / hạn chế

- (không có mục nào thiếu)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
