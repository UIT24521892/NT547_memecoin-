# Hồ sơ Sd7fa75

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `E2rQLGJxb1pq4u4AoXSAmqTbspupMXfgfbJsXU5npump`
- Pool: `79fndUpyBcU7Nqc2Vvn2mTPJrhhSTDNso1gutYRux3g1`
- Cutoff của token: 2026-08-25 (hết ngày UTC); ngày/khung cần xem: 2026-08-25 (cửa sổ 2026-08-19 .. trước 2026-08-26)
- Dữ kiện ban đầu: Cutoff 2026-08-25; cửa sổ của ca 2026-08-19 đến 2026-08-25; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +137.4%; swap đã thu trong cửa sổ: 10000 log (10000 giao dịch duy nhất), 1942 ví duy nhất, tỷ lệ log mua 0.56

## Câu hỏi cần trả lời

Xem tổng thể token tại cutoff: có dấu hiệu hành vi đáng ngờ (creator, thanh khoản, ví giao dịch qua lại, holder tập trung) bị bỏ sót không? Hay có giải thích hợp lệ rõ ràng (niêm yết, tin tức, holder phân tán, thanh khoản sâu/LP khoá)? Làm checklist codebook Mục 3, mục 1, 2, 3, 5, 6 là chính.

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-08-17 | 3.073e-05 | 4.661e-05 | 2.18e-06 | 2.273e-06 | n/a | 45,755 | n/a |  |
| 2026-08-18 | 2.273e-06 | 2.273e-06 | 1.927e-06 | 1.957e-06 | -13.9% | 137 | -99.7% |  |
| 2026-08-19 | 1.957e-06 | 2.088e-06 | 1.911e-06 | 2.055e-06 | +5.0% | 49 | -64.4% |  |
| 2026-08-20 | 2.055e-06 | 2.127e-06 | 2.055e-06 | 2.103e-06 | +2.3% | 13 | -73.7% |  |
| 2026-08-22 | 2.103e-06 | 2.28e-06 | 2.103e-06 | 2.207e-06 | +5.0% | 19 | +50.5% |  |
| 2026-08-23 | 2.207e-06 | 2.268e-06 | 2.207e-06 | 2.238e-06 | +1.4% | 5 | -75.0% |  |
| 2026-08-24 | 2.238e-06 | 0.0001641 | 2.238e-06 | 7.142e-06 | +219.1% | 501,553 | +10432796.9% |  |
| 2026-08-25 | 7.142e-06 | 8.073e-06 | 4.467e-06 | 4.645e-06 | -35.0% | 5,523 | -98.9% | cutoff |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-08-19 đến hết 2026-08-25 (UTC). Swap đã thu của pool phủ 2026-08-19 01:24 .. 2026-08-25 23:36 UTC (10,000 swap).

- Số log swap: 10000 (10000 giao dịch duy nhất; mua 5577, bán 4423; tỷ lệ log mua 0.56); số ví duy nhất: 1942. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 2703 / bán 2695 SOL (tỷ lệ volume mua 0.50); 3 ví lớn nhất chiếm 5% volume

| ngày | log swap | giao dịch duy nhất | ví duy nhất | tỷ lệ log mua | volume (SOL) |
|---|---|---|---|---|---|
| 2026-08-19 | 6 | 6 | 5 | 0.17 | 0.627 |
| 2026-08-20 | 4 | 4 | 3 | 0.25 | 0.1471 |
| 2026-08-22 | 7 | 7 | 6 | 0.14 | 0.207 |
| 2026-08-23 | 2 | 2 | 1 | 0.50 | 0.05069 |
| 2026-08-24 | 9834 | 9834 | 1906 | 0.56 | 5341 |
| 2026-08-25 | 147 | 147 | 94 | 0.35 | 56.61 |

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`75xtyw…V7Qu`](https://solscan.io/account/75xtywCwqBFgJmXriQXAFPXipeTcBCt2C5BJGtWKV7Qu) | 7 | 4 | 42.74 | 42.76 | -0.02555 | 1.00 | 1.6% |
| [`AMUu3R…dusz`](https://solscan.io/account/AMUu3Rixn58FAqBgHmhJt2fmGWiqV4Y9Ecm1CRfndusz) | 69 | 26 | 41.08 | 43.75 | -2.676 | 0.94 | 1.6% |
| [`CAPn1y…UJdw`](https://solscan.io/account/CAPn1yH4oSywsxGU456jfgTrSSUidf9jgeAnHceNUJdw) | 3 | 3 | 40.07 | 38.87 | 1.205 | 0.97 | 1.5% |
| [`ByWqqx…93rW`](https://solscan.io/account/ByWqqxWCC1G4RbfKDojPpCh5QKno2txegL99Xcvs93rW) | 7 | 6 | 31.87 | 32.92 | -1.053 | 0.97 | 1.2% |
| [`68xaw2…WMK9`](https://solscan.io/account/68xaw2jz26BwR6yRtQxdX1Xb7cyGKrdaNMzAy6WXWMK9) | 36 | 12 | 29.88 | 34.08 | -4.194 | 0.88 | 1.2% |
| [`8X5pJ2…MDsE`](https://solscan.io/account/8X5pJ2J34ShQDZ1MYMEuKg7UpqFgbsymENB2sbxQMDsE) | 3 | 10 | 29.09 | 26.52 | 2.573 | 0.91 | 1.0% |
| [`FyVsHp…yZsJ`](https://solscan.io/account/FyVsHpQG7QfEEvooU8PTnbs1VUR7tf6W6Uwwd5qeyZsJ) | 7 | 3 | 24.5 | 27.35 | -2.85 | 0.90 | 1.0% |
| [`79nMjs…CDV3`](https://solscan.io/account/79nMjs72wH4wDJXrHMK71UnfKPSaBmNHJ21kfh3KCDV3) | 4 | 7 | 22.51 | 26.97 | -4.461 | 0.83 | 0.9% |
| [`FakTNn…dXcj`](https://solscan.io/account/FakTNncyXnEmJYPGTwvHZWD7tTh2aqkKQ8ndvi2tdXcj) | 21 | 13 | 21.69 | 23.29 | -1.594 | 0.93 | 0.8% |
| [`4fyQKq…kx8u`](https://solscan.io/account/4fyQKqhP3nY44hoDXhGPbz1QTYvGwdmSc5XKmht9kx8u) | 21 | 18 | 19.85 | 21.54 | -1.699 | 0.92 | 0.8% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-08-25, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Snapshot tại 2026-08-25 (chất lượng dựng: `exact`; dựng lại từ dữ liệu chuyển token/giao dịch đã thu, EVM: log Transfer; 211 ví có số dư dương). Top-10 loại pool và địa chỉ burn nắm 20.5% tổng số dư đã dựng; top-1 3.4% (định nghĩa của hồ sơ: loại ví nhãn pool và burn; có thể lệch nhẹ so với định nghĩa trong feature của đồ án).

| ví | % tổng số dư | nhãn dựng tự động |
|---|---|---|
| [`79fndU…x3g1`](https://solscan.io/account/79fndUpyBcU7Nqc2Vvn2mTPJrhhSTDNso1gutYRux3g1) | 67.42% | pool |
| [`9tAm2J…KswH`](https://solscan.io/account/9tAm2JU2fFXsjqzRSFEcr6pWuLxA7mbWHu7oXeCLKswH) | 3.41% | - |
| [`HbNRUf…SMU2`](https://solscan.io/account/HbNRUfaKrbMcb6PXAmgqQEZERYfyQma2XbaErgAZSMU2) | 2.86% | - |
| [`4iEYhW…THCA`](https://solscan.io/account/4iEYhWfoAd56GtEK4ZTMEHdpYc7KtXVrBp7CjPrKTHCA) | 2.53% | - |
| [`8fSnLT…EyLJ`](https://solscan.io/account/8fSnLTnRViK83dDesivTsPx2wiRhwti9xoafeMGjEyLJ) | 2.46% | - |
| [`7tCwDH…DkWF`](https://solscan.io/account/7tCwDHQ3TEMFE4HK3o5S89wvrHBNB44jAnMMcxmSDkWF) | 2.45% | - |
| [`9Bz5Ak…Mv6i`](https://solscan.io/account/9Bz5AkZup38BcaTL1dxBqykmN6YwGQBpN46wK5qyMv6i) | 1.58% | - |
| [`HtpS6A…T3Pp`](https://solscan.io/account/HtpS6ANB3o9Gqt1iKQGCuThNP5tzWycuX4TEroF6T3Pp) | 1.57% | - |

## Creator

- Creator (ví ký giao dịch tạo mint): [`CBV91t…XT4J`](https://solscan.io/account/CBV91tbUk6aq6gJkkHKqoZrqjm3gBbwUJ44gEtCSXT4J); thời điểm tạo 2026-08-17 18:46 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/5WPKuBsgZyWNbMk64xJY9QZhY6fGYikVSRdyKMGKyTLncA7RDmHoWqX1Tmn8gLcG5kfBwFc1ifVciBpAnfuaFBbm)

## Link explorer

- Token: https://solscan.io/token/E2rQLGJxb1pq4u4AoXSAmqTbspupMXfgfbJsXU5npump
- Pool: https://solscan.io/account/79fndUpyBcU7Nqc2Vvn2mTPJrhhSTDNso1gutYRux3g1
- Ví lớn nhất #1: https://solscan.io/account/75xtywCwqBFgJmXriQXAFPXipeTcBCt2C5BJGtWKV7Qu
- Ví lớn nhất #2: https://solscan.io/account/AMUu3Rixn58FAqBgHmhJt2fmGWiqV4Y9Ecm1CRfndusz
- Ví lớn nhất #3: https://solscan.io/account/CAPn1yH4oSywsxGU456jfgTrSSUidf9jgeAnHceNUJdw
- Ví lớn nhất #4: https://solscan.io/account/ByWqqxWCC1G4RbfKDojPpCh5QKno2txegL99Xcvs93rW
- Ví lớn nhất #5: https://solscan.io/account/68xaw2jz26BwR6yRtQxdX1Xb7cyGKrdaNMzAy6WXWMK9
- Giao dịch minh hoạ #1: https://solscan.io/tx/6tQTPkUrHnBw7WtE2ddHtPPvfZmT261qPnmvQNQCoac5kF7dHg6Jcama2cMuwekc5US5FGU2vHi13n4ZdCpWo6F
- Giao dịch minh hoạ #2: https://solscan.io/tx/2dZsGNBywmHobC1q5MgX2RqXDC4vhGbUXFR83NB1LE7Fntmpe3pynGpBFLPoANRH4xa1WNbGXbwwtdAhbdu1Pvf7
- Giao dịch minh hoạ #3: https://solscan.io/tx/39yJxMqbArxggxQtLJh39oAhYpfTdyvV798AHH6zz3cNdLtGHhKyykcfqAfuZm5h2oye28H3a1dH4hg7ENehGequ
- Giao dịch minh hoạ #4: https://solscan.io/tx/5f7gwTmGPSLzagcbNexwWB4rcvM1SQXrpqdxSetLT5TcpmCyASEzWaPZUs4C1DaeUZicniXfPor3jkhV3oEmAvbV
- Giao dịch minh hoạ #5: https://solscan.io/tx/2v1GAhbN2ss3FJKaudCtbm44ZgKs736EtyLEmGKcJKb9RGYRN6xS219eMTUNa4E9exXMiSYWnKQWbHpu6ntHK3nR

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
