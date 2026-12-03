# Hồ sơ Sbcb63e

> Hồ sơ số liệu trung lập, sinh tự động từ dữ liệu đã thu. Không phải kết luận. Gán nhãn theo codebook (`docs/ANNOTATION_CODEBOOK.md`), không suy đoán danh tính ví.

## Thông tin chung

- Chuỗi: solana; DEX: pumpswap
- Token: `FpzZHtp5tbvz6xndEtoJHoGEWcT7cFEuscdCh9RApump`
- Pool: `5ukdRdkEY8takptjBTgS7vfmoWhKJoRLV8zexF1XFs6p`
- Cutoff của token: 2026-07-03 (hết ngày UTC); ngày/khung cần xem: 2026-06-28 (cửa sổ 2026-06-28 .. trước 2026-06-29)
- Dữ kiện ban đầu: Cutoff 2026-07-03; cửa sổ của ca 2026-06-28 đến 2026-06-28; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: +570.1%; swap đã thu trong cửa sổ: 2117 log (2117 giao dịch duy nhất), 543 ví duy nhất, tỷ lệ log mua 0.40

## Câu hỏi cần trả lời

Giá nhảy là do vài lệnh mua lớn trong pool rất mỏng (ít ví, mua gần hết volume), hay do nhiều ví độc lập? Thanh khoản vừa được thêm hoặc rút quanh ngày này không? Có tin tức/niêm yết?

## Nến ngày quanh sự kiện

| ngày (UTC) | mở | cao | thấp | đóng | Δ đóng | volume USD | Δ volume | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-06-26 | 3.066e-05 | 0.0001625 | 1.676e-05 | 0.0001031 | n/a | 617,380 | n/a |  |
| 2026-06-27 | 0.0001031 | 0.0001461 | 2.927e-05 | 6.605e-05 | -36.0% | 332,193 | -46.2% |  |
| 2026-06-28 | 6.605e-05 | 0.0001468 | 5.197e-05 | 0.0001349 | +104.3% | 119,864 | -63.9% | cửa sổ ca |
| 2026-06-29 | 0.0001349 | 0.0003644 | 0.0001206 | 0.0001921 | +42.3% | 356,606 | +197.5% |  |
| 2026-06-30 | 0.0001921 | 0.000295 | 0.0001515 | 0.0001917 | -0.2% | 121,813 | -65.8% |  |
| 2026-07-01 | 0.0001917 | 0.000291 | 0.0001451 | 0.0001702 | -11.2% | 90,455 | -25.7% |  |

Ngày không có dòng nghĩa là nguồn không có nến ngày đó (thường: không có giao dịch). Giá theo đơn vị USD của nguồn nến; Δ tính so với nến liền trước có mặt trong dữ liệu.

## Ví giao dịch trong cửa sổ của ca

Cửa sổ: 2026-06-28 đến hết 2026-06-28 (UTC). Swap đã thu của pool phủ 2026-06-27 00:00 .. 2026-07-03 23:59 UTC (19,224 swap).

- Số log swap: 2117 (2117 giao dịch duy nhất; mua 850, bán 1267; tỷ lệ log mua 0.40); số ví duy nhất: 543. Mỗi log Swap tính một lần; một giao dịch có thể có nhiều log (ví dụ hook của pool V4).
- Volume mua 876.1 / bán 815.2 SOL (tỷ lệ volume mua 0.52); 3 ví lớn nhất chiếm 9% volume

### Top 10 ví theo volume (đơn vị SOL)

| ví | log mua | log bán | mua (SOL) | bán (SOL) | mua − bán | cân bằng mua/bán | % volume |
|---|---|---|---|---|---|---|---|
| [`hnu5iB…1CYN`](https://solscan.io/account/hnu5iBK8UoHb51UFsH1RYTUAYdrhjHvV5YMTf9T1CYN) | 11 | 388 | 26.87 | 28.09 | -1.222 | 0.96 | 3.2% |
| [`3q9Qrt…zZN3`](https://solscan.io/account/3q9QrtdJyCxV7NmNGNkA7BuZZLNevyh2y3sk4NC3zZN3) | 5 | 2 | 24.75 | 29.46 | -4.71 | 0.84 | 3.2% |
| [`5WJ8vA…Pa9x`](https://solscan.io/account/5WJ8vABvVHzNwutbtqKBAMPXWENa5Vin2i7FGKinPa9x) | 2 | 2 | 26.1 | 20.77 | 5.337 | 0.80 | 2.8% |
| [`nigger…HXjY`](https://solscan.io/account/nigger7UFt7V1oCXM6FfAb7jQcBc1G4pWMqcDakHXjY) | 2 | 3 | 21.88 | 12.27 | 9.609 | 0.56 | 2.0% |
| [`Fzcnx3…Zf5s`](https://solscan.io/account/Fzcnx3AMdTzguahKtGfCb4NPytJw8ebxDcefhXixZf5s) | 7 | 1 | 19.6 | 13.56 | 6.047 | 0.69 | 2.0% |
| [`HUg1XN…Xz3f`](https://solscan.io/account/HUg1XNBfdJbFDLEaMBmc2VWf6SCrBkFe11E83ktXXz3f) | 2 | 3 | 18.31 | 11.65 | 6.653 | 0.64 | 1.8% |
| [`8zkgFG…sNsZ`](https://solscan.io/account/8zkgFGVZrDLieViwqiXFCydSX6WL5hsxmUu55yBdsNsZ) | 5 | 5 | 14.88 | 15 | -0.1163 | 0.99 | 1.8% |
| [`4wpokV…sPVi`](https://solscan.io/account/4wpokVKJmrfN5QVkFAF4DEAHTNtWYhN9TQUGGbofsPVi) | 1 | 1 | 13.73 | 15.82 | -2.094 | 0.87 | 1.7% |
| [`GHN1qr…5q52`](https://solscan.io/account/GHN1qrUZwsqSTWSgQrCzZ56i9M5peFV9xakowms55q52) | 7 | 11 | 12.47 | 16.13 | -3.664 | 0.77 | 1.7% |
| [`iK7Bmy…F2bb`](https://solscan.io/account/iK7BmyUoFm2GDXfXSi61u94kJXSFyknFnGFQukbF2bb) | 9 | 9 | 12.2 | 15.27 | -3.071 | 0.80 | 1.6% |

`cân bằng mua/bán` = min(mua, bán)/max(mua, bán): gần 1 nghĩa là ví mua và bán lượng gần bằng nhau; 0 là chỉ một chiều. Đây là số liệu mô tả, không tự nó là bằng chứng thao túng (market maker/bot hợp lệ cũng có cân bằng cao).

Solana: ví ở đây là người ký/chủ số dư chính của giao dịch (trạng thái thường gặp: `exact_signer`); ví trả phí không phải lúc nào cũng là người giao dịch, hãy đọc số dư trước/sau trên Solscan khi nghi ngờ.

## Thanh khoản

**Dữ liệu LP/Mint/Burn đã thu chỉ tới hết ngày cutoff (2026-07-03, snapshot_time = cutoff)**; không có sự kiện thanh khoản sau cutoff.

Dữ liệu không có: chưa thu sự kiện thêm/rút thanh khoản của pool Solana. Xem lịch sử pool trên Solscan.

## Holder tại cutoff

Dữ liệu không dùng được: snapshot không qua kiểm tra (quality=`reject`, lý do: history_gap;supply_mismatch;holder_balance_mismatch). Xem tab Holders của token trên explorer.

## Creator

- Creator (ví ký giao dịch tạo mint): [`BSn573…KXC5`](https://solscan.io/account/BSn573bjkQa5iffMg6zA8eb9mHyzewu2ps9R85qNKXC5); thời điểm tạo 2026-06-26 20:06 UTC; số người ký 2; tạo qua pump.fun: True
- Giao dịch tạo: [tx](https://solscan.io/tx/3y5REgRTYc8ua5kb5gR16nRkfV6JkjUSYP1QrMu5LCvovQA9DoqBzAqapweyXFH9vCca2gt1Khp76eaP6YCtS2HA)

## Link explorer

- Token: https://solscan.io/token/FpzZHtp5tbvz6xndEtoJHoGEWcT7cFEuscdCh9RApump
- Pool: https://solscan.io/account/5ukdRdkEY8takptjBTgS7vfmoWhKJoRLV8zexF1XFs6p
- Ví lớn nhất #1: https://solscan.io/account/hnu5iBK8UoHb51UFsH1RYTUAYdrhjHvV5YMTf9T1CYN
- Ví lớn nhất #2: https://solscan.io/account/3q9QrtdJyCxV7NmNGNkA7BuZZLNevyh2y3sk4NC3zZN3
- Ví lớn nhất #3: https://solscan.io/account/5WJ8vABvVHzNwutbtqKBAMPXWENa5Vin2i7FGKinPa9x
- Ví lớn nhất #4: https://solscan.io/account/nigger7UFt7V1oCXM6FfAb7jQcBc1G4pWMqcDakHXjY
- Ví lớn nhất #5: https://solscan.io/account/Fzcnx3AMdTzguahKtGfCb4NPytJw8ebxDcefhXixZf5s
- Giao dịch minh hoạ #1: https://solscan.io/tx/2Dd6DfAE5J2mXqEMXV2TNq4znhzMdB3ubvBUFMEuouf5BmpoKQweArSu6VTqcJ7AMVsgKn3oxdz32By1HsA5xWgi
- Giao dịch minh hoạ #2: https://solscan.io/tx/34ixjmEVHkxJJnrrYGQTiusCG2zULwtQPJeVKkDaDsYfBzLe2UELBrMiQ12ti7hph5Ns6LK8Jh1snWfvRSEc8sni
- Giao dịch minh hoạ #3: https://solscan.io/tx/wo1w1Nu7KsETXGpFS4Gu1b31VvJeoF9dX9WQKaxArkWX8b2Vg3DwDUCgrCA4WxFHkmhZeJmCeAVbDXQCE8whokS
- Giao dịch minh hoạ #4: https://solscan.io/tx/gs49jMz4ZXhPRwsxn4tUU6v2ku4BcGqhK7674ct55ZkypRBqYg47okEt7pcBt2FcBpKBXELAMWpQtyeRLqEfbSM
- Giao dịch minh hoạ #5: https://solscan.io/tx/h7Ab7DSoM8WhMaU88g4VpnNQ8CdR84o4S3r69RH67wJ6SLnsfAMAPdw4uJMD58a4k9XhMDSZB1XYecc9JzP8Cmr

## Dữ liệu không có / hạn chế

- lịch sử thêm/rút thanh khoản (Solana: chưa thu sự kiện LP)
- holder snapshot không dùng được (history_gap;supply_mismatch;holder_balance_mismatch)

Việc còn phải làm trên explorer (checklist codebook Mục 3): creator/LP/ví qua lại/nguồn cấp vốn/tin tức. Ghi vào `note` ngắn gọn mục đã xem và thấy gì.
