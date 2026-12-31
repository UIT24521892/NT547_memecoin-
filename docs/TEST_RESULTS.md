# Kết quả trên tập test

> **Về giao thức.** [TEST_PROTOCOL.md](TEST_PROTOCOL.md) được giữ nguyên văn như lúc đóng băng ngày 10/12/2026 để mã băm khớp [freeze.json](../results/test/freeze.json). Vì vậy một số đường dẫn trong đó trỏ tới tài liệu làm việc nội bộ và dữ liệu không nằm trong repo này.

Tập test có 92 token có nhãn, trong đó **12 token sụp giá** (13,0%). Số ca đạt điều kiện đặt trước là ít nhất 10 để báo cáo đủ chỉ số.

- Logistic regression (LR) có average precision (AP) cao nhất, 0,680. Gradient boosting (GB) đạt 0,550, xếp theo lợi suất quá khứ (return ranking) đạt 0,478.
- **Chưa phân biệt được LR hoặc GB với return ranking** theo quy tắc đặt trước: khoảng tin cậy của cả hai hiệu AP đều chứa 0.
- LR, GB và return ranking đều có AP cao hơn quy tắc nhị phân "tăng trên 100%" (doubling rule), với khoảng tin cậy của hiệu nằm hẳn trên 0.

Các số này đo khả năng dự báo **kết cục giá**. Chúng không cho biết token có bị thao túng hay không.

## 1. Lần chạy và dữ liệu

- **Một lần chạy duy nhất**, từ 02:00:02 đến 02:01:55 ngày 01/01/2027 giờ Việt Nam. [Tệp khoá](../results/test/LOCK.json) ghi giờ UTC ngày 31/12/2026, trạng thái `completed`, không có lần khôi phục.
- **Đóng băng trước khi chạy.** Cả 23 mã băm khớp với lần đóng băng ngày 10/12/2026.
- **Tập học.** Bản chính học trên 168 token phát triển với 48 ca dương. Bản phụ chỉ học trên 120 token train với 37 ca dương. Ngưỡng cảnh báo được chọn trên tập học.
- **Tập test.** 93 token nhóm A và B có cutoff từ 30/09 đến 23/10/2026 UTC. Một token Ethereum nhóm B không có nến nào trong 30 ngày sau cutoff nên bị loại. Nhóm A có 6 ca dương trên 17 token, nhóm B có 6 trên 75.
- **Nhãn.** Cả 12 ca dương đều có giá đóng cửa thấp nhất giảm ít nhất 80% so với giá tại cutoff.

### Độ phủ của nhãn

Ca âm chỉ có nghĩa là chưa quan sát thấy sụp giá. Ngày trống có thể do thiếu dữ liệu hoặc do không có giao dịch.

| Đo lường | Train | Validation | Test |
|---|---:|---:|---:|
| Token có nhãn | 120 | 48 | 92 |
| Đủ 30 giá đóng cửa sau cutoff | 32 | 10 | 16 |

Trong 80 ca âm của test, 65 ca thiếu ít nhất một ngày. Trên cả 93 token, trung vị là 16 nến trong 30 ngày và 56 token có dưới 20 nến ([check.json](../results/test/check.json)).

## 2. So sánh xếp hạng

AP được lưu dưới tên `pr_auc` trong [metrics.json](../results/test/metrics.json). P@5 và P@10 là tỷ lệ ca dương trong 5 và 10 vị trí đầu, tính kỳ vọng nếu hoà điểm ở biên. Khoảng tin cậy (KTC) 95% lấy từ 1.000 mẫu bootstrap theo token với seed 20261112.

| Phương pháp | AP | KTC 95% của AP | P@5 | P@10 | Brier |
|---|---:|---:|---:|---:|---:|
| Doubling rule | 0,324 | [0,133 đến 0,548] | 0,421 | 0,421 | — |
| Return ranking | 0,478 | [0,244 đến 0,754] | 0,600 | 0,500 | — |
| Weighted rules | 0,171 | [0,082 đến 0,397] | 0,267 | 0,307 | — |
| Scorecard | 0,304 | [0,121 đến 0,553] | 0,450 | 0,433 | — |
| LR | 0,680 | [0,414 đến 0,890] | 0,800 | 0,600 | 0,099 |
| GB | 0,550 | [0,334 đến 0,867] | 0,600 | 0,600 | 0,078 |

Trong 5 token đầu, LR có 4 ca dương, GB và return ranking đều có 3. Trong 10 token đầu, LR và GB đều có 6, return ranking có 5. Xác suất trung bình của LR là 25,1% và GB là 18,0%, đều cao hơn tỷ lệ quan sát 13,0%.

Hiệu AP theo cặp, dùng chung mẫu bootstrap:

| Phương pháp | So với return ranking [KTC 95%] | So với doubling rule [KTC 95%] |
|---|---:|---:|
| Doubling rule | −0,154 [−0,345 đến −0,027] | — |
| Return ranking | — | +0,154 [+0,027 đến +0,345] |
| Weighted rules | −0,307 [−0,552 đến −0,074] | −0,153 [−0,323 đến +0,087] |
| Scorecard | −0,175 [−0,420 đến +0,041] | −0,020 [−0,155 đến +0,168] |
| LR | +0,202 [−0,004 đến +0,367] | +0,356 [+0,168 đến +0,540] |
| GB | +0,072 [−0,124 đến +0,289] | +0,226 [+0,065 đến +0,477] |

## 3. Cảnh báo tại ngưỡng chọn trước test

TP là phát hiện đúng, FP là báo nhầm, FN là bỏ sót, TN là ca âm được xếp đúng.

| Phương pháp | Ngưỡng | TP | FP | FN | TN | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hai baseline theo giá | Tăng 100%¹ | 8 | 11 | 4 | 69 | 42,1% | 66,7% |
| Weighted rules | 10 | 5 | 43 | 7 | 37 | 10,4% | 41,7% |
| Scorecard | 95 và cờ hành vi dương | 0 | 0 | 12 | 80 | Không xác định | 0% |
| LR | 0,3233 | 11 | 14 | 1 | 66 | 44,0% | 91,7% |
| GB | 0,3501 | 9 | 8 | 3 | 72 | 52,9% | 75,0% |

¹ Doubling rule dùng > 100%, return ranking dùng ≥ 100%. Hai cách cho cùng kết quả trên mẫu này.

- **Khối lượng rà soát.** LR phát 25 cảnh báo và bắt 11 ca; GB phát 17 và bắt 9. Hai mô hình có 13 cảnh báo chung, chứa 9 ca. Thay GB bằng LR thêm 8 lượt rà soát và 2 ca.
- **Doubling rule.** 11 trong 19 cảnh báo (57,9%) không đi kèm sụp giá quan sát được, tương ứng 13,8% của 80 ca âm.
- **Weighted rules.** 48 token ở mức cao, 0 ở mức trung bình, 44 ở mức thấp. Ngưỡng cao 10 thấp hơn ngưỡng trung bình 20 nên không còn mức trung bình. Trong 48 cảnh báo, 17 không bật cờ nào ngoài nhóm giá và khối lượng, và 16 trong số đó chỉ có cờ drawdown.
- **Scorecard.** 72 token mức thấp, 20 trung bình, 0 cao. Hai token đạt ngưỡng điểm cao nhưng thiếu cờ hành vi có điểm dương. Hai cờ hành vi được giữ khi học mang điểm −35 và −60, nên mức cao không thể đạt được. Ngưỡng 95 là ngưỡng suy biến: mọi ngưỡng ứng viên có F1 = 0 trên dữ liệu học.

Hai bảng điểm theo luật được giữ nguyên như giao thức quy định, không sửa sau khi xem kết quả.

## 4. Đóng góp của từng nhóm feature

Bảng ghi thay đổi AP khi bỏ một nhóm và học lại, kèm KTC 95% theo cặp. Giá trị âm nghĩa là AP giảm khi bỏ nhóm.

| Nhóm bị bỏ | LR | GB |
|---|---:|---:|
| Giá và khối lượng | +0,046 [−0,076 đến +0,198] | +0,024 [−0,143 đến +0,131] |
| Hoạt động giao dịch | −0,036 [−0,152 đến +0,083] | +0,061 [−0,050 đến +0,129] |
| Tập trung sở hữu | −0,117 [−0,302 đến +0,059] | −0,080 [−0,170 đến −0,009] |
| Thanh khoản | −0,004 [−0,042 đến +0,036] | +0,010 [−0,086 đến +0,092] |
| Hành vi creator | −0,042 [−0,114 đến +0,015] | +0,025 [−0,030 đến +0,097] |

Bỏ nhóm tập trung sở hữu làm AP của GB giảm từ 0,550 xuống 0,470. Đây là khoảng duy nhất trong 10 khoảng không chứa 0, và các khoảng chưa hiệu chỉnh cho nhiều phép thử.

AP của mô hình chỉ dùng một nhóm:

| Nhóm duy nhất | LR | GB |
|---|---:|---:|
| Giá và khối lượng | 0,458 | 0,446 |
| Hoạt động giao dịch | 0,399 | 0,277 |
| Tập trung sở hữu | 0,709 | 0,753 |
| Thanh khoản | 0,265 | 0,371 |
| Hành vi creator | 0,256 | 0,138 |

Mô hình chỉ dùng nhóm tập trung sở hữu có AP cao hơn mô hình đầy đủ, nhưng khoảng của hiệu chứa 0 ở cả hai: [−0,168; +0,210] cho LR và [−0,037; +0,341] cho GB. Kết quả này là giả thuyết cho dữ liệu mới. **Không biến thể nào được dùng để chọn lại mô hình.** Đủ 24 biến thể nằm trong [ablation.csv](../results/test/ablation.csv).

## 5. Phân tích phụ

Các cột phương pháp là AP.

| Mẫu hoặc biến thể | Ca dương | Doubling rule | Return ranking | Weighted rules | Scorecard | LR | GB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ học trên train | 12/92 | 0,324 | 0,478 | 0,171 | 0,304 | 0,657 | 0,583 |
| Riêng nhóm B, bản chính | 6/75 | 0,387 | 0,487 | 0,148 | 0,303 | 0,678 | 0,861 |
| Nhãn biến thể: im lặng 14 ngày | 18/92 | 0,296 | 0,466 | 0,218 | 0,286 | 0,560 | 0,483 |
| Base | 1/5 | — | — | — | — | — | — |
| Ethereum | 5/36 | 0,416 | 0,643 | 0,265 | 0,383 | 0,663 | 0,786 |
| Solana | 6/51 | 0,244 | 0,334 | 0,110 | 0,346 | 0,681 | 0,452 |

- Số theo chuỗi chỉ để mô tả. Base có dưới ba ca dương nên không tính AP.
- Nhãn biến thể coi 14 ngày liên tiếp không có nến là sụp giá. Sáu ca âm chuyển thành dương và AP của cả LR lẫn GB giảm, nên kết quả nhạy với cách xử lý token ngừng giao dịch.

Hai phép đếm mô tả sau được làm **sau** lần chạy, không nằm trong giao thức và không đổi nhãn hay mô hình:

- **Thời gian đến khi sụp giá.** Trung vị là 4,5 ngày từ cutoff; 9 trong 12 ca được ghi nhận trong 6 ngày đầu, ba ca còn lại ở ngày 17, 20 và 25.
- **Ngưỡng sụp giá khác.** Với mức giảm 70%, 80% và 90%, test có lần lượt 18, 12 và 9 ca dương.

## 6. Kiểm tra kết quả

AP, P@5, P@10, ma trận nhầm lẫn của sáu phương pháp và Brier của LR, GB đã được tính lại từ tệp dự đoán đã lưu và đều khớp. Tệp có đủ 92 dòng riêng biệt, không trùng token với tập phát triển. Phiên bản thư viện và mã băm đầu vào nằm trong [run.json](../results/test/run.json).

Mã SHA-256 của các tệp đầu ra, ghi ngay khi lần chạy hoàn tất. Bốn tệp công khai trong `results/test/` được chép nguyên từng byte nên khớp bảng dưới.

| Tệp | SHA-256 |
|---|---|
| [LOCK.json](../results/test/LOCK.json) | `818474f5a8d66d71633c7572f434196aa61d282adb58636140049fa63d8ea7a5` |
| [metrics.json](../results/test/metrics.json) | `dd44ee391a3cc5b55ff82a755d06c740eeb7e2c42d256b573e2ea6f2cde1ee5f` |
| `predictions.csv` (lưu cục bộ) | `4360fa74f472534ce4a9f072b3b7d4471a5fcede721696cb7df84ffa58654095` |
| [ablation.csv](../results/test/ablation.csv) | `a52341a7b2c64ba472ffd8cb315a68354c7ff42207675c79ee183530a6e39f8a` |
| [run.json](../results/test/run.json) | `86a00eabc15597d4545550dcdde250ff21adaa7a11112703e37c276599eb21f9` |

Tệp dự đoán không được công khai vì chứa điểm rủi ro và lý do theo từng token. Không chạy lại test.
