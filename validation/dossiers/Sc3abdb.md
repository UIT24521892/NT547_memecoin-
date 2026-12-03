# Hồ sơ Sc3abdb

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `zhwJrHht2h1uuRN4vXpa8GaNVk4aVWqXw1UfrgYpump`
- Pool: `DPfa2BB7zMxsP7W6awJpnwr4LCQLmC6Y4vkGGrLgf762`
- Cutoff của token: 2026-08-20 (hết ngày UTC); ngày/khung cần xem: 2026-08-20 (cửa sổ 2026-08-14 .. trước 2026-08-21)
- Dữ kiện ban đầu: Cutoff 2026-08-20; cửa sổ của ca 2026-08-14 đến 2026-08-20; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: ≤ -99,99% (gần như mất hết giá); swap đã thu trong cửa sổ: 8770 log (8770 giao dịch duy nhất), 1645 ví duy nhất, tỷ lệ log mua 0.90

## Câu hỏi cần trả lời

Sau ngày cutoff giao dịch/nến có ngừng đột ngột hoặc có nến bất thường (giá nhảy phi lý, có thể là nến lỗi của nguồn dữ liệu) không? Nếu ngừng: do ví nào rút thanh khoản/bán lớn, hay token chết tự nhiên? Kiểm tra trên explorer rồi gán nhãn; không suy từ điểm hay kết quả của công cụ.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-08-14 | 0.1906 | 0.2148 | 6.008e-05 | 6.176e-05 | -100.0% | 608,715 | -37.5% |  |
| 2026-08-15 | 6.176e-05 | 6.25e-05 | 1.34e-06 | 1.671e-06 | -97.3% | 8,020 | -98.7% |  |
| 2026-08-16 | 1.671e-06 | 2.17e-06 | 1.65e-06 | 2.103e-06 | +25.9% | 242 | -97.0% |  |
| 2026-08-17 | 2.103e-06 | 2.103e-06 | 1.668e-06 | 1.668e-06 | -20.7% | 191 | -21.1% |  |
| 2026-08-19 | 1.668e-06 | 1.957e-06 | 1.668e-06 | 1.957e-06 | +17.3% | 49 | -74.3% |  |
| 2026-08-20 | 1.957e-06 | 2.031e-06 | 1.957e-06 | 2.031e-06 | +3.8% | 1 | -97.3% | cutoff |
| 2026-08-22 | 2.031e-06 | 2.285e-06 | 2.031e-06 | 2.285e-06 | +12.5% | 5 | +252.4% |  |
| 2026-08-23 | 2.285e-06 | 2.369e-06 | 2.243e-06 | 2.369e-06 | +3.7% | 45 | +846.7% |  |
| 2026-08-25 | 2.369e-06 | 2.531e-06 | 2.369e-06 | 2.404e-06 | +1.5% | 18 | -60.5% |  |
| 2026-09-14 | 2.404e-06 | 2.404e-06 | 1.922e-06 | 1.922e-06 | -20.0% | 278 | +1463.3% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-08-14 đến hết 2026-08-20 (UTC). Swap đã thu của pool phủ 2026-08-14 00:00 .. 2026-08-20 23:58 UTC (8,770 swap).

Swap đã thu chỉ phủ tới cutoff: hành vi SAU cutoff (rút thanh khoản, bán lớn) không có trong các bảng dưới; xem explorer.

- Số log swap: 8770 (8770 giao dịch duy nhất; mua 7858, bán 912; tỷ lệ log mua 0.90); số ví duy nhất: 1645. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 761 / bán 7390 SOL (tỷ lệ volume mua 0.09); 3 ví lớn nhất chiếm 75% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-08-14 | 8025 | 8025 | 1463 | 0.98 | 8038 |
| 2026-08-15 | 712 | 712 | 704 | 0.01 | 107.5 |
| 2026-08-16 | 22 | 22 | 7 | 0.86 | 3.224 |
| 2026-08-17 | 5 | 5 | 3 | 0.40 | 2.566 |
| 2026-08-19 | 1 | 1 | 1 | 1.00 | 0.5749 |
| 2026-08-20 | 5 | 5 | 5 | 0.20 | 0.01573 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`DYoVsH…Co7b`](https://solscan.io/account/DYoVsH1tgbUVMaJ3sEzTipuy8oSH6wv9nhY8eHf4Co7b) | 98 | 51 | 373.6 | 2930 | -2557 | 0.13 | 40.5% |
| [`GXUC1A…928f`](https://solscan.io/account/GXUC1AUyRDcPdr78Adp4hQ8r6Dkby8jixuxPW8hb928f) | 92 | 48 | 348.6 | 1366 | -1017 | 0.26 | 21.0% |
| [`AXE6rh…u8Yt`](https://solscan.io/account/AXE6rhudgxcv1yB2SCdn8Tt7yMexypz6ExRE67p5u8Yt) | 9 | 1 | 0.002004 | 1116 | -1116 | 0.00 | 13.7% |
| [`Ew55GZ…AByf`](https://solscan.io/account/Ew55GZmJSNGg5NKjUoyqq9FuCNt3MLzHH38pQGtUAByf) | 7 | 1 | 0.00155 | 524.4 | -524.4 | 0.00 | 6.4% |
| [`8TvxFH…HWo3`](https://solscan.io/account/8TvxFHpmXmBWopPNugvuH7fMwJCHkPDwChYHv8WQHWo3) | 13 | 1 | 0.002711 | 304.8 | -304.8 | 0.00 | 3.7% |
| [`7YHH3g…Dcw4`](https://solscan.io/account/7YHH3gWe7uSLM66fEqCEMjtU5NiHMnsrX9cPH4obDcw4) | 9 | 1 | 0.00186 | 199.3 | -199.3 | 0.00 | 2.4% |
| [`5qkDE4…qJTq`](https://solscan.io/account/5qkDE4crkE38ApSYvZsGM4G4jh6JC1HjAYD1row9qJTq) | 49 | 1 | 0.009664 | 140.4 | -140.4 | 0.00 | 1.7% |
| [`7rCvtf…88h9`](https://solscan.io/account/7rCvtfeAtZE5WGMmKVyMFUm3XYP1j8wAhBKcLAWs88h9) | 19 | 1 | 0.003786 | 104.3 | -104.3 | 0.00 | 1.3% |
| [`Fnw4Bt…wR41`](https://solscan.io/account/Fnw4BtnT6fPyyU5j9Mb194byh3T2pHieJyFWmKNdwR41) | 17 | 1 | 0.00329 | 80.56 | -80.55 | 0.00 | 1.0% |
| [`8vA4qf…qRZQ`](https://solscan.io/account/8vA4qfrNDMHAUj6y54wkxbhE88GZxw2hVBaQi56jqRZQ) | 15 | 1 | 0.003173 | 64.08 | -64.08 | 0.00 | 0.8% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-20, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff. Cửa sổ của ca nằm (một phần) sau cutoff nên bảng dưới KHÔNG cho biết có rút thanh khoản trong cửa sổ hay không: xem lịch sử pool trên explorer.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`reject`, lý do: history_gap;supply_mismatch;holder_balance_mismatch). Xem tab Holders của token trên explorer.

## Creator

- Creator (ví ký giao dịch tạo mint): [`8V6JNs…5fHe`](https://solscan.io/account/8V6JNs6n8vhTXmndsNTUY1ULEG5khCv9jhou7ZSv5fHe); thời điểm tạo 2026-08-12 23:59 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/3q2TySXLCYxZ2VvuueKoNnzmE6BQRmhwkE9WqnCTN85vSQUksRA7zF6bDMtUHCf58ryLzZSQt78UstiK2oC9PZpK)

## Link explorer

- Token: https://solscan.io/token/zhwJrHht2h1uuRN4vXpa8GaNVk4aVWqXw1UfrgYpump
- Pool: https://solscan.io/account/DPfa2BB7zMxsP7W6awJpnwr4LCQLmC6Y4vkGGrLgf762
- Ví lớn nhất #1: https://solscan.io/account/DYoVsH1tgbUVMaJ3sEzTipuy8oSH6wv9nhY8eHf4Co7b
- Ví lớn nhất #2: https://solscan.io/account/GXUC1AUyRDcPdr78Adp4hQ8r6Dkby8jixuxPW8hb928f
- Ví lớn nhất #3: https://solscan.io/account/AXE6rhudgxcv1yB2SCdn8Tt7yMexypz6ExRE67p5u8Yt
- Ví lớn nhất #4: https://solscan.io/account/Ew55GZmJSNGg5NKjUoyqq9FuCNt3MLzHH38pQGtUAByf
- Ví lớn nhất #5: https://solscan.io/account/8TvxFHpmXmBWopPNugvuH7fMwJCHkPDwChYHv8WQHWo3
- Giao dịch minh hoạ #1: https://solscan.io/tx/CRiYpoi11zro8yM92C4zL2XJPSbqnYzykYCp2knEZE3NtbHxRtTMpfU4i1rG1HXJVjofcrb3XK7FUZbbBejtcgM
- Giao dịch minh hoạ #2: https://solscan.io/tx/LChBzutZG8fsePmeLEHVDEZmU8Th2Maryv57g7UkJTfXDXNA5jF9bpCcjQforUniXhZVQuJPVaaEWMfrfeaJ2gx
- Giao dịch minh hoạ #3: https://solscan.io/tx/9cgZAyVcQ2u42eU2Q6tfR7kPTNBKbia7sgqPny2pwyVGMRSPCL1QPgbMxPNZrEX6mkMdQRZJCVwSbaDPLrCpCzd
- Giao dịch minh hoạ #4: https://solscan.io/tx/4J6ZGKWb1W6FPJXJ2mrENXXNz7Ya9kLdD4aS8D9M8ryxBXNTBjR3FNGHg4j25tgcqfU91LttAWqkfdv3YPXUUD8T
- Giao dịch minh hoạ #5: https://solscan.io/tx/4Yh8GcYXX8aRbUJBVKwxP8WxCh5K7ccvqsekfsjgALPEHacEKFp9KM6nd8DjSmSMndouJpmStwHC5vEGcViYfvM5

## Dữ liệu không có / hạn chế

- swap sau cutoff (chỉ thu 7 ngày tới cutoff)
- không có sự kiện thanh khoản sau cutoff trong dữ liệu đã thu
- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot không dùng được (history_gap;supply_mismatch;holder_balance_mismatch)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
