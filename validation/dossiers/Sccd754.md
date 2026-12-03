# Hồ sơ Sccd754

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: ethereum; DEX: uniswap_v2 (v2)
- Token: `0x3cdb41027d61c413e064e84d9c21812b6ef004f1`
- Pool: `0x70f4e3ed1ee30494c29150558a0b738af3e1b318`
- Cutoff của token: 2026-08-16 (hết ngày UTC); ngày/khung cần xem: 2026-08-16 (cửa sổ 2026-08-10 .. trước 2026-08-17)
- Dữ kiện ban đầu: Cutoff 2026-08-16; cửa sổ của ca 2026-08-10 đến 2026-08-16; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +66.3%; swap đã thu trong cửa sổ: 4168 log (4145 giao dịch duy nhất), 816 ví duy nhất, tỷ lệ log mua 0.57

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-08-09 | 2.453e-05 | 0.001526 | 2.453e-05 | 0.001267 | n/a | 88,405 | n/a |  |
| 2026-08-10 | 0.001267 | 0.002214 | 0.0005752 | 0.001227 | -3.2% | 91,256 | +3.2% |  |
| 2026-08-11 | 0.001227 | 0.004298 | 0.0008608 | 0.00329 | +168.0% | 142,263 | +55.9% |  |
| 2026-08-12 | 0.00329 | 0.006741 | 0.001869 | 0.002747 | -16.5% | 281,055 | +97.6% |  |
| 2026-08-13 | 0.002747 | 0.004486 | 0.002202 | 0.003276 | +19.3% | 81,722 | -70.9% |  |
| 2026-08-14 | 0.003276 | 0.005015 | 0.002549 | 0.003785 | +15.5% | 77,108 | -5.6% |  |
| 2026-08-15 | 0.003785 | 0.004296 | 0.002361 | 0.002565 | -32.2% | 40,686 | -47.2% |  |
| 2026-08-16 | 0.002565 | 0.002565 | 0.001223 | 0.002041 | -20.4% | 69,189 | +70.1% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-08-10 đến hết 2026-08-16 (UTC). Swap đã thu của pool phủ 2026-08-10 00:00 .. 2026-08-16 23:56 UTC (4,168 swap).

- Số log swap: 4168 (4145 giao dịch duy nhất; mua 2380, bán 1788; tỷ lệ log mua 0.57); số ví duy nhất: 816. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 209.5 / bán 207.4 WETH (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 10% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (WETH) |
|---|---|---|---|---|---|
| 2026-08-10 | 656 | 656 | 226 | 0.59 | 48.22 |
| 2026-08-11 | 737 | 737 | 327 | 0.61 | 75.69 |
| 2026-08-12 | 1107 | 1101 | 324 | 0.58 | 149.8 |
| 2026-08-13 | 453 | 453 | 206 | 0.53 | 43.52 |
| 2026-08-14 | 480 | 479 | 215 | 0.52 | 41.15 |
| 2026-08-15 | 283 | 274 | 153 | 0.54 | 21.68 |
| 2026-08-16 | 452 | 445 | 185 | 0.59 | 36.81 |

### Top 10 ví theo volume (đơn vị WETH)

| ví | log mua | log bán | mua (WETH) | bán (WETH) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`0xb2b6…89c3`](https://etherscan.io/address/0xb2b6a2b2611e0e64ae5042ec20a31158f5ce89c3) | 72 | 36 | 8.802 | 9.627 | -0.8249 | 0.91 | 4.4% |
| [`0xae2f…ae13`](https://etherscan.io/address/0xae2fc483527b8ef99eb5d9b44875f005ba1fae13) | 14 | 13 | 5.606 | 5.653 | -0.04612 | 0.99 | 2.7% |
| [`0x3942…666e`](https://etherscan.io/address/0x394268e73afa9644e27430772c373b722932666e) | 35 | 20 | 4.734 | 5.601 | -0.8674 | 0.85 | 2.5% |
| [`0x96e3…97bd`](https://etherscan.io/address/0x96e30c467ea2e36486e328e1098902b988c297bd) | 11 | 8 | 5.373 | 3.442 | 1.931 | 0.64 | 2.1% |
| [`0x5bb8…f778`](https://etherscan.io/address/0x5bb8cae25611da552de05907fa6e50ebfc93f778) | 33 | 18 | 3.885 | 3.727 | 0.158 | 0.96 | 1.8% |
| [`0x7fa7…543d`](https://etherscan.io/address/0x7fa704b936db4006a5e91df3150ba8a093b8543d) | 50 | 29 | 3 | 4.448 | -1.448 | 0.67 | 1.8% |
| [`0x1111…3911`](https://etherscan.io/address/0x11111215b72e894c60f24e91ac2c8ccb1d373911) | 26 | 26 | 3.133 | 3.17 | -0.0372 | 0.99 | 1.5% |
| [`0x080c…26ed`](https://etherscan.io/address/0x080cd7756c4a9bc98ff98f41ff11ad5b3bee26ed) | 6 | 5 | 3.155 | 3.056 | 0.09887 | 0.97 | 1.5% |
| [`0xcd58…5a48`](https://etherscan.io/address/0xcd58a488a69dcc32709f28842d221f5266b75a48) | 16 | 28 | 0.9 | 4.244 | -3.344 | 0.21 | 1.2% |
| [`0xa67d…3fbb`](https://etherscan.io/address/0xa67d7eb4dc68fa6ce8e34ef8cadaf075b9893fbb) | 38 | 9 | 4.18 | 0.4007 | 3.779 | 0.10 | 1.1% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

EVM: ví ở đây là `evm_tx_from` của giao dịch (có thể là router/bot; xem ví nhận token trên explorer).

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-16, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Token LP (tính đến cutoff): trạng thái `reconstructed`; số lần mint LP 24, burn 8; LP đã burn / đã mint = 6.91%; phần LP của creator 0%, của địa chỉ burn 99.51%, của factory 0%.

Sự kiện Mint/Burn đã thu: tổng 17 (mint 9, burn 8); khoảng phủ 2026-08-09 13:37 .. 2026-08-14 15:19 UTC; hiển thị 14/17 sự kiện gần ngày bắt đầu cửa sổ của ca nhất. Số lượng ở dạng **raw** (chưa chia decimals: token meme thường 18, WETH 18, USDC 6). `actor` là địa chỉ gọi sự kiện (có thể là router/position manager).

| giờ UTC | loại | actor | amount0 (raw) | amount1 (raw) | tx |
|---|---|---|---|---|---|
| 2026-08-09 13:37 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 57000000000000000 | 700000000000000000 | [tx](https://etherscan.io/tx/0x4fc9a5fbe298b4971923fd9d40c3ccc093315cc30a8ec5a35845a4af8477c141) |
| 2026-08-10 00:42 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 14479531629186 | 8999999999999841 | [tx](https://etherscan.io/tx/0x628465b7b7fb6236f3610c2d303e7d2cb4d5aa6fa9344424cafbe9f73138525b) |
| 2026-08-10 17:49 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 60389943396579 | 55678000000000000 | [tx](https://etherscan.io/tx/0x856c1558a56a220659432bcbd5daa130ce11f566119e1f42eb3217262376c7c4) |
| 2026-08-10 21:58 | burn | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 61882209209898 | 54492664009259078 | [tx](https://etherscan.io/tx/0xd9c718a33e850256e43cac51cb7d2e72b9780cefe5340ad8d393cef0eaaeaf54) |
| 2026-08-10 22:06 | burn | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 13631042902788 | 9758819769008477 | [tx](https://etherscan.io/tx/0x68dd4c84969d09b96a4f4effd83d68d2278fa4f40d57011dd046eeeb63486fb7) |
| 2026-08-10 22:40 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 137167845565081 | 98999999999999354 | [tx](https://etherscan.io/tx/0x2ed13771f752278debe004e2d9d78c61b18ffe5f0754300cf433021901e94424) |
| 2026-08-11 09:12 | burn | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 139808679383698 | 97583674417338443 | [tx](https://etherscan.io/tx/0x47bf52ab39e0ca0cd81a94e297a7eef1ef944871450b25ecaa13ba05772a7ead) |
| 2026-08-11 22:14 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 39148053717454 | 69999999999999955 | [tx](https://etherscan.io/tx/0x7c57655bd2a83dcfb5b018f8aa2547169032254961563168c7369a35c9af6fbc) |
| 2026-08-11 23:21 | burn | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 35348953657337 | 77683923524812738 | [tx](https://etherscan.io/tx/0x41063157262371e3c9080b66ce0884f29134c4a312ad3f9208292a86827d8422) |
| 2026-08-12 02:16 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 53934711545278 | 99999999999998768 | [tx](https://etherscan.io/tx/0xcb29f6126beea4c332ff357cf9e9197442b9af91f5f61c23c0cb463653b9f460) |
| 2026-08-12 07:03 | mint | [`0x7969…1201`](https://etherscan.io/address/0x7969d11d6f9f7ee9a839948a7387d40b27911201) | 4932221677 | 9984982650515 | [tx](https://etherscan.io/tx/0xf46a6ce7d2857a1c17448c2b0184e108faec7e6359915826c0509ec7b63ea6b6) |
| 2026-08-12 07:03 | burn | [`0x7969…1201`](https://etherscan.io/address/0x7969d11d6f9f7ee9a839948a7387d40b27911201) | 47636570631891 | 96437338455371967 | [tx](https://etherscan.io/tx/0xf46a6ce7d2857a1c17448c2b0184e108faec7e6359915826c0509ec7b63ea6b6) |
| 2026-08-12 14:31 | burn | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 50390261278096 | 108959537670289842 | [tx](https://etherscan.io/tx/0x67ec90822596b9976d1318555894380befb8da8a1ec6e2006575c9e9b3224a78) |
| 2026-08-12 17:47 | mint | [`0x7a25…488d`](https://etherscan.io/address/0x7a250d5630b4cf539739df2c5dacb4c659f2488d) | 46882905772604 | 69999999999999775 | [tx](https://etherscan.io/tx/0x213a357827fe17601f1779f29e8845c93db3e0e02326171f3f27a3345d0e3101) |

## Holder tại cutoff

Snapshot tại 2026-08-16 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 479 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 21.1% tổng số dư đã dựng; top-1 3.1% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`0x70f4…b318`](https://etherscan.io/address/0x70f4e3ed1ee30494c29150558a0b738af3e1b318) | 6.64% | pool,contract |
| [`0x336f…6300`](https://etherscan.io/address/0x336fd1fa58b0ff779e9990e90a43ea57f9d16300) | 3.08% | - |
| [`0x3f7b…0b60`](https://etherscan.io/address/0x3f7b8e539fd4c058825c43ab4b19b4b57e930b60) | 2.58% | - |
| [`0x2fd1…003d`](https://etherscan.io/address/0x2fd1887e5d99014cb0b8884f06560ed20d65003d) | 2.30% | - |
| [`0x734a…412d`](https://etherscan.io/address/0x734af56c308d71484f1aa3cf78499a053b95412d) | 2.20% | - |
| [`0x1364…133d`](https://etherscan.io/address/0x13647a2bee57b3a3b97571fab8ee7f42e8e5133d) | 2.07% | - |
| [`0x2ed1…e838`](https://etherscan.io/address/0x2ed10c95549930e39237fd5b9e733af44ef9e838) | 2.06% | - |
| [`0x9017…6f3c`](https://etherscan.io/address/0x901727d725e2e11de3ebff3d82a5a996d7e36f3c) | 2.03% | - |

## Creator

- Creator: [`0x2997…ac31`](https://etherscan.io/address/0x29978382dabaf4e0a8f9da038aa27c8bc13dac31); deploy lúc 2026-08-09 12:58 UTC; giao dịch tạo [tx](https://etherscan.io/tx/0xeb95fd2cf9d3f6e77fbfb6ed7ba82da5363a901e0f6a53abff85688b82f2fd9a)
- Số token của creator này trong dữ liệu đã thu của đồ án: 1 (chỉ là phạm vi mẫu, không phải toàn bộ lịch sử ví)

## Link explorer

- Token: https://etherscan.io/token/0x3cdb41027d61c413e064e84d9c21812b6ef004f1
- Pool: https://etherscan.io/address/0x70f4e3ed1ee30494c29150558a0b738af3e1b318
- Ví lớn nhất #1: https://etherscan.io/address/0xb2b6a2b2611e0e64ae5042ec20a31158f5ce89c3
- Ví lớn nhất #2: https://etherscan.io/address/0xae2fc483527b8ef99eb5d9b44875f005ba1fae13
- Ví lớn nhất #3: https://etherscan.io/address/0x394268e73afa9644e27430772c373b722932666e
- Ví lớn nhất #4: https://etherscan.io/address/0x96e30c467ea2e36486e328e1098902b988c297bd
- Ví lớn nhất #5: https://etherscan.io/address/0x5bb8cae25611da552de05907fa6e50ebfc93f778
- Giao dịch minh hoạ #1: https://etherscan.io/tx/0xc6d038a26baa8cfe59f8aa350db129f27d7e017024bac2208a8abdaf263ffa4c
- Giao dịch minh hoạ #2: https://etherscan.io/tx/0x8969d9c9ee19b5cb13981c18ebc91b3577e0344a03cd1a54f8d53749f4162bbf
- Giao dịch minh hoạ #3: https://etherscan.io/tx/0xcdbef6aaa2711311108c81fb950a4eedb2ba68390cb1beca332623022e30edf5
- Giao dịch minh hoạ #4: https://etherscan.io/tx/0xa32b54721f55264d730d7a05b57b80f0c525db298e5ac71a27ef3eafa1b9caf9
- Giao dịch minh hoạ #5: https://etherscan.io/tx/0xcd0f49b789e28c55a4d56c9707d13ff1c9a8cde2cd94fbab61ec6ec387c33cf5

## Dữ liệu không có / hạn chế

- (không có mục nào thiếu)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
