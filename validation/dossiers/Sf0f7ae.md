# Hồ sơ Sf0f7ae

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `7JynQAvMuBwkxo6oW2dbAjemXmUJh7juqKjpv7pxpump`
- Pool: `GmkKuCUe475nEcvs3kNHf2MTawnpZ19fZugqTgfmYfHa`
- Cutoff của token: 2026-07-05 (hết ngày UTC); ngày/khung cần xem: 2026-07-05 (cửa sổ 2026-06-29 .. trước 2026-07-06)
- Dữ kiện ban đầu: Cutoff 2026-07-05; cửa sổ của ca 2026-06-29 đến 2026-07-05; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +45.2%; swap đã thu trong cửa sổ: 830 log (830 giao dịch duy nhất), 254 ví duy nhất, tỷ lệ log mua 0.52

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-28 | 2.881e-05 | 0.0002473 | 1.504e-06 | 1.509e-06 | n/a | 349,567 | n/a |  |
| 2026-06-29 | 1.509e-06 | 5.039e-06 | 1.509e-06 | 2.14e-06 | +41.8% | 9,023 | -97.4% |  |
| 2026-06-30 | 2.14e-06 | 1.361e-05 | 1.912e-06 | 2.489e-06 | +16.3% | 17,671 | +95.9% |  |
| 2026-07-01 | 2.489e-06 | 2.719e-06 | 2.134e-06 | 2.311e-06 | -7.2% | 1,686 | -90.5% |  |
| 2026-07-02 | 2.311e-06 | 5.212e-06 | 2.245e-06 | 2.81e-06 | +21.6% | 3,953 | +134.4% |  |
| 2026-07-03 | 2.81e-06 | 3.527e-06 | 2.386e-06 | 2.988e-06 | +6.3% | 4,118 | +4.2% |  |
| 2026-07-04 | 2.988e-06 | 3.23e-06 | 2.988e-06 | 3.078e-06 | +3.0% | 276 | -93.3% |  |
| 2026-07-05 | 3.078e-06 | 3.108e-06 | 3.039e-06 | 3.108e-06 | +1.0% | 10 | -96.5% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-29 đến hết 2026-07-05 (UTC). Swap đã thu của pool phủ 2026-06-29 00:38 .. 2026-07-05 22:17 UTC (830 swap).

- Số log swap: 830 (830 giao dịch duy nhất; mua 432, bán 398; tỷ lệ log mua 0.52); số ví duy nhất: 254. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 252 / bán 245.3 SOL (tỷ lệ volume mua 0.51); 3 ví lớn nhất chiếm 20% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-06-29 | 266 | 266 | 100 | 0.49 | 123.5 |
| 2026-06-30 | 303 | 303 | 111 | 0.56 | 239.4 |
| 2026-07-01 | 63 | 63 | 21 | 0.54 | 22.57 |
| 2026-07-02 | 96 | 96 | 43 | 0.51 | 49.49 |
| 2026-07-03 | 84 | 84 | 32 | 0.46 | 58.77 |
| 2026-07-04 | 13 | 13 | 9 | 0.62 | 3.394 |
| 2026-07-05 | 5 | 5 | 3 | 0.40 | 0.1192 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`58fnGh…kFRf`](https://solscan.io/account/58fnGhQQSLQebaXysboqY8Ske487j2KminKtyoyAkFRf) | 1 | 1 | 24.7 | 19.8 | 4.895 | 0.80 | 8.9% |
| [`3H4GRC…2PWJ`](https://solscan.io/account/3H4GRCwM7Vuqbss84JDENECskVMzHx8LMNbwDh9j2PWJ) | 8 | 8 | 15.65 | 16.85 | -1.205 | 0.93 | 6.5% |
| [`9LxMdv…tUMm`](https://solscan.io/account/9LxMdvs1m8QRFvFuhvzzMXykAkpaHTJhktULdpBztUMm) | 4 | 5 | 7.09 | 16.89 | -9.804 | 0.42 | 4.8% |
| [`456xjx…Sft7`](https://solscan.io/account/456xjxMrRKcp5odo8B1McWiTbvTUffFi5iCV1Ky9Sft7) | 5 | 5 | 7.824 | 6.851 | 0.9732 | 0.88 | 3.0% |
| [`6qLWeC…WyHQ`](https://solscan.io/account/6qLWeCuTKGx8yjyZfuqHvhiktT9b8Hh5X33upgycWyHQ) | 2 | 2 | 3.912 | 7.668 | -3.756 | 0.51 | 2.3% |
| [`Hr1ond…j1xH`](https://solscan.io/account/Hr1ondqwF2oDw8sH27exPjik78QwRnUe4GA834qHj1xH) | 1 | 1 | 5.927 | 3.937 | 1.99 | 0.66 | 2.0% |
| [`9aEKcb…NxRv`](https://solscan.io/account/9aEKcbrhmZyiQyuqeq6aPQ18q6EusZXUMCmRiUBNxRv) | 1 | 1 | 4.829 | 4.891 | -0.06187 | 0.99 | 2.0% |
| [`BRx8TP…Tsym`](https://solscan.io/account/BRx8TP6HsD9srJ62rcYizjAHyZ5mt3cp8wPBEZioTsym) | 3 | 1 | 5.868 | 3.568 | 2.3 | 0.61 | 1.9% |
| [`5aLY85…JUfG`](https://solscan.io/account/5aLY85pyxiuX3fd4RgM3Yc1e3MAL6b7UgaZz6MS3JUfG) | 11 | 12 | 4.157 | 4.712 | -0.5554 | 0.88 | 1.8% |
| [`CD6qww…6jaG`](https://solscan.io/account/CD6qwwae8p4SGdKChKGK6eQyYA7icBcN2UzKfdUz6jaG) | 1 | 1 | 3.912 | 4.455 | -0.5429 | 0.88 | 1.7% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-05, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Snapshot tại 2026-07-05 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 61 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 28.8% tổng số dư đã dựng; top-1 6.4% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`GmkKuC…YfHa`](https://solscan.io/account/GmkKuCUe475nEcvs3kNHf2MTawnpZ19fZugqTgfmYfHa) | 70.59% | pool |
| [`2XZGt2…FtNA`](https://solscan.io/account/2XZGt2sF4HEpGRrRVHARfotDcyfLnbMBrUxgaB5JFtNA) | 6.42% | - |
| [`9LxMdv…tUMm`](https://solscan.io/account/9LxMdvs1m8QRFvFuhvzzMXykAkpaHTJhktULdpBztUMm) | 3.84% | - |
| [`AcWGZE…VCLK`](https://solscan.io/account/AcWGZE1QF7R3MYQAFdUS94ochkPCmekWuvSVS7eZVCLK) | 3.58% | - |
| [`musPin…ag58`](https://solscan.io/account/musPinyE7ZmbTmrxS4Kjp3uyVd4zGiAyBW6eB8wag58) | 3.17% | - |
| [`HREjNe…YEtT`](https://solscan.io/account/HREjNeUHpL6K62CrnxXL7JSnKU7j7shiiDstNfooYEtT) | 3.14% | - |
| [`HFG3Gd…qsvp`](https://solscan.io/account/HFG3GdrkCy97HMDDAT4cw7JhiGuWrzyfDzTx4cVHqsvp) | 3.07% | - |
| [`Duc2Jr…kNcv`](https://solscan.io/account/Duc2JrqbpZzuiiixncck3vXGQUsdm2oxEVCvivqxkNcv) | 2.89% | - |

## Creator

- Creator (ví ký giao dịch tạo mint): [`DEVsZn…y1fQ`](https://solscan.io/account/DEVsZnwbqtjDyn5kJyvP4YFcfnqQdbS1u5jDyeFVy1fQ); thời điểm tạo 2026-06-28 18:14 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/5pvcr5CJUovoDcctoUF1pgRZ87SCQJ3uRPEUVfBeBa1nugRAfadweKCPBp8waCZXWNW2JUkBYZC8fPQtLiQdK6ct)

## Link explorer

- Token: https://solscan.io/token/7JynQAvMuBwkxo6oW2dbAjemXmUJh7juqKjpv7pxpump
- Pool: https://solscan.io/account/GmkKuCUe475nEcvs3kNHf2MTawnpZ19fZugqTgfmYfHa
- Ví lớn nhất #1: https://solscan.io/account/58fnGhQQSLQebaXysboqY8Ske487j2KminKtyoyAkFRf
- Ví lớn nhất #2: https://solscan.io/account/3H4GRCwM7Vuqbss84JDENECskVMzHx8LMNbwDh9j2PWJ
- Ví lớn nhất #3: https://solscan.io/account/9LxMdvs1m8QRFvFuhvzzMXykAkpaHTJhktULdpBztUMm
- Ví lớn nhất #4: https://solscan.io/account/456xjxMrRKcp5odo8B1McWiTbvTUffFi5iCV1Ky9Sft7
- Ví lớn nhất #5: https://solscan.io/account/6qLWeCuTKGx8yjyZfuqHvhiktT9b8Hh5X33upgycWyHQ
- Giao dịch minh hoạ #1: https://solscan.io/tx/5wvK97u6VVWVzn7d8uq3rZSDgBi4oxnNdF6KaERREv7CoR5TCYnYazTTJK851JFcRNkC2Agyubcm4wsuSesGfn4n
- Giao dịch minh hoạ #2: https://solscan.io/tx/318QRo1MhekkzcEBqWC9DSMMzp9J9aqT3cLvxPT8zrKBeNok7mRJfYxvqS9BdfuuLzM9f2hpSgSpzSofJaAwYGZG
- Giao dịch minh hoạ #3: https://solscan.io/tx/2i5xcVZm7kEaE5odEkQ2wPrqG1dkQJJG8Mu7dnKGojxEG9Nq1puaxdn4qUagdyAhLw5EYjRc1y5eFtBncNzzPQ2j
- Giao dịch minh hoạ #4: https://solscan.io/tx/ExtF9tTdq8qa6KwEsV2xRdwgwWZm27u2RvXVmEqyuocwjnp9k1XY81dNR9gtwAzy1ethdgVdkA5DcopnL4P5GkH
- Giao dịch minh hoạ #5: https://solscan.io/tx/3n4eAi9nLqMwb4M1XEqkpvwWUgCJrorLYbPvuKuTQ5dZan9FFK1at2b3cBhWYHKFfaYxNY51UmBP3JELKNyMHooZ

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
