# Hồ sơ S41fdc3

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `8F4U3SNxoTrTRhgZLqhHqMtETt2uzo7qDRD6Y4AMpump`
- Pool: `AbjPVhLC74Xw718fKxSoNbQjWygnXsGhbpyfM8kJ8Vvo`
- Cutoff của token: 2026-08-27 (hết ngày UTC); ngày/khung cần xem: 2026-08-27 (cửa sổ 2026-08-21 .. trước 2026-08-28)
- Dữ kiện ban đầu: Cutoff 2026-08-27; cửa sổ của ca 2026-08-21 đến 2026-08-27; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: -19.1%; swap đã thu trong cửa sổ: 269 log (269 giao dịch duy nhất), 92 ví duy nhất, tỷ lệ log mua 0.52

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-08-20 | 3.439e-05 | 7.855e-05 | 3.108e-06 | 3.611e-06 | n/a | 206,324 | n/a |  |
| 2026-08-21 | 3.611e-06 | 5.705e-06 | 3.19e-06 | 3.829e-06 | +6.0% | 6,246 | -97.0% |  |
| 2026-08-22 | 3.829e-06 | 5.708e-06 | 2.951e-06 | 3.222e-06 | -15.9% | 5,586 | -10.6% |  |
| 2026-08-23 | 3.222e-06 | 3.222e-06 | 2.736e-06 | 2.736e-06 | -15.1% | 141 | -97.5% |  |
| 2026-08-24 | 2.736e-06 | 2.736e-06 | 2.465e-06 | 2.465e-06 | -9.9% | 130 | -7.8% |  |
| 2026-08-25 | 2.465e-06 | 2.783e-06 | 2.465e-06 | 2.658e-06 | +7.8% | 200 | +53.5% |  |
| 2026-08-26 | 2.658e-06 | 2.814e-06 | 2.4e-06 | 2.814e-06 | +5.8% | 156 | -21.7% |  |
| 2026-08-27 | 2.814e-06 | 3.098e-06 | 2.814e-06 | 3.098e-06 | +10.1% | 25 | -84.3% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-08-21 đến hết 2026-08-27 (UTC). Swap đã thu của pool phủ 2026-08-21 00:01 .. 2026-08-27 15:39 UTC (269 swap).

- Số log swap: 269 (269 giao dịch duy nhất; mua 139, bán 130; tỷ lệ log mua 0.52); số ví duy nhất: 92. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 66.04 / bán 70.39 SOL (tỷ lệ volume mua 0.48); 3 ví lớn nhất chiếm 21% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-08-21 | 166 | 166 | 64 | 0.56 | 69.75 |
| 2026-08-22 | 73 | 73 | 28 | 0.47 | 59.63 |
| 2026-08-23 | 11 | 11 | 8 | 0.27 | 1.506 |
| 2026-08-24 | 6 | 6 | 4 | 0.17 | 1.745 |
| 2026-08-25 | 3 | 3 | 1 | 0.33 | 1.975 |
| 2026-08-26 | 7 | 7 | 4 | 0.86 | 1.593 |
| 2026-08-27 | 3 | 3 | 3 | 0.33 | 0.2342 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`5xVpr2…9bGo`](https://solscan.io/account/5xVpr2eKDMPE5KxqmwnRguMGZn6wYNsVUP7v5Nsn9bGo) | 1 | 1 | 4.89 | 4.931 | -0.04114 | 0.99 | 7.2% |
| [`Bzzy8f…mCYT`](https://solscan.io/account/Bzzy8fSPnhWNMb8Rc3SkJGWoDMf9rs934bDRMRZPmCYT) | 1 | 1 | 4.89 | 4.709 | 0.1812 | 0.96 | 7.0% |
| [`3n4n5Y…QmCN`](https://solscan.io/account/3n4n5YdfCr9ukL7gE84Qxv83iSKafDiHaxFM8rJnQmCN) | 8 | 5 | 4.89 | 4.223 | 0.6668 | 0.86 | 6.7% |
| [`5GGqDQ…73XJ`](https://solscan.io/account/5GGqDQVr2LasfmWFXSH54V6ryVrXGwkZSjkK6xR473XJ) | 2 | 2 | 4.016 | 4.089 | -0.07304 | 0.98 | 5.9% |
| [`BLj14G…oXbM`](https://solscan.io/account/BLj14GfMKSL27a4MmrNDyPVMG2ay7S3kXJCQdyHoXbM) | 2 | 1 | 6.351 | 1.539 | 4.812 | 0.24 | 5.8% |
| [`2wa9kz…o52L`](https://solscan.io/account/2wa9kz53pEiYDJa1Atv8TpJbv6Amwt1SFnj3sP82o52L) | 1 | 2 | 2.347 | 4.247 | -1.9 | 0.55 | 4.8% |
| [`5aLY85…JUfG`](https://solscan.io/account/5aLY85pyxiuX3fd4RgM3Yc1e3MAL6b7UgaZz6MS3JUfG) | 7 | 7 | 2.719 | 2.956 | -0.2369 | 0.92 | 4.2% |
| [`FL6Rn9…hZRn`](https://solscan.io/account/FL6Rn99Z9JhvdYPWNrZN2SmEgREfizHDzGUXRFqrhZRn) | 1 | 2 | 1.505 | 2.656 | -1.152 | 0.57 | 3.0% |
| [`89inMz…8HyV`](https://solscan.io/account/89inMzwUK8NCGpV3uVXhigXKGbraa2ALKyZ4UZGx8HyV) | 1 | 2 | 1.429 | 2.124 | -0.6951 | 0.67 | 2.6% |
| [`GnqguT…Tnbq`](https://solscan.io/account/GnqguTwbdpyirLNMRiYDB5MpMF9gARgYy5JuiQLETnbq) | 2 | 2 | 1.729 | 1.679 | 0.04975 | 0.97 | 2.5% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-27, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Snapshot tại 2026-08-27 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 53 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 17.2% tổng số dư đã dựng; top-1 2.8% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`AbjPVh…8Vvo`](https://solscan.io/account/AbjPVhLC74Xw718fKxSoNbQjWygnXsGhbpyfM8kJ8Vvo) | 82.00% | pool |
| [`CBhk2S…fB7e`](https://solscan.io/account/CBhk2S9JBPqyeLR5zs9UYzdrUzYNeoXopAQ6mjaJfB7e) | 2.78% | - |
| [`VJSDW6…Usy1`](https://solscan.io/account/VJSDW6S74YXR4rRR9P4xwhMvLZJQMhrUb8XMFirUsy1) | 2.65% | - |
| [`78HQtW…8mD3`](https://solscan.io/account/78HQtWRUAkP7mdugqPz15fCe3nFWiosV1xWrUdfS8mD3) | 2.47% | - |
| [`FvW8FE…fWrL`](https://solscan.io/account/FvW8FE46LVj2BvxbLZEj89ponEKsdd7i2UGCcgbBfWrL) | 2.36% | - |
| [`JAiFXg…b8Ph`](https://solscan.io/account/JAiFXgmYiL9qDwFJqR7StCU7DQtH2BYp5uuyyCLMb8Ph) | 1.91% | - |
| [`81HHNS…ePC1`](https://solscan.io/account/81HHNStHsNMN8hrLbD2LFxzaikvzueZp4XWzvvmGePC1) | 1.75% | - |
| [`FtDHJL…Eep2`](https://solscan.io/account/FtDHJLveBvGQ7w4qDfBY2CK1x4iZudrz2e9weDbEEep2) | 1.47% | - |

## Creator

- Creator (ví ký giao dịch tạo mint): [`9aztCh…gKjv`](https://solscan.io/account/9aztChMYbsF5HRFG2ECkjfEdHHZChB1b3tRHQ2TPgKjv); thời điểm tạo 2026-08-20 15:54 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/9Sx122cgXdLyJmCXbJs2b9nGtduAcsJPVvAZ2kJadQy3kyc9G6Rfamw8ZZ1Y6r2SKbP1sBw3wQv22NUEnRC7Yhu)

## Link explorer

- Token: https://solscan.io/token/8F4U3SNxoTrTRhgZLqhHqMtETt2uzo7qDRD6Y4AMpump
- Pool: https://solscan.io/account/AbjPVhLC74Xw718fKxSoNbQjWygnXsGhbpyfM8kJ8Vvo
- Ví lớn nhất #1: https://solscan.io/account/5xVpr2eKDMPE5KxqmwnRguMGZn6wYNsVUP7v5Nsn9bGo
- Ví lớn nhất #2: https://solscan.io/account/Bzzy8fSPnhWNMb8Rc3SkJGWoDMf9rs934bDRMRZPmCYT
- Ví lớn nhất #3: https://solscan.io/account/3n4n5YdfCr9ukL7gE84Qxv83iSKafDiHaxFM8rJnQmCN
- Ví lớn nhất #4: https://solscan.io/account/5GGqDQVr2LasfmWFXSH54V6ryVrXGwkZSjkK6xR473XJ
- Ví lớn nhất #5: https://solscan.io/account/BLj14GfMKSL27a4MmrNDyPVMG2ay7S3kXJCQdyHoXbM
- Giao dịch minh hoạ #1: https://solscan.io/tx/3bqP3i9VtzhLExuFJY9pr6ntAptuYBK8CtFqU12c24FHqxSWzDw4VbV4wsrKQVEGR1VvX5DJa5hYXNF9NK8cgrsj
- Giao dịch minh hoạ #2: https://solscan.io/tx/2jbUkxCkkjgzqQWLWKasgNrpwMMq4eNwWsVCtAmwfpe96QYsi7TckvS6J7K6WeySXPUyaxfSXAH5N2ETxjwvbK1W
- Giao dịch minh hoạ #3: https://solscan.io/tx/SkkaLZjU3xiD5s1nkFHgu2jAcstRtCQqn4KFsGmEdqjU2tPwZtRQp1rjb6yMf5xsw67HEkqFN8QWUTi4P5brTA8
- Giao dịch minh hoạ #4: https://solscan.io/tx/4Jk2wt4FhZcXPJ7Yp5ehrcLUTCfY3xN8my2o5HfSuW3ikR1LK4XTrdWKAaE23JCw9ziBiGjNDRWDfV8XNHGoJGj4
- Giao dịch minh hoạ #5: https://solscan.io/tx/3r9MVe38Z8dNeFRX96pVcHEzBdNQLuJ8GdEdCfxosLrF4efPAJ1LFLcuz1p41zSh9eJQfGjbqw3E595TgxL7q4jN

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
