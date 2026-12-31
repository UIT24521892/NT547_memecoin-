# Sáu phương pháp xếp hạng rủi ro

Bài toán: tại cutoff (hết ngày giao dịch thứ bảy), xếp hạng các token theo rủi ro **sụp giá** (collapse) trong 30 ngày tiếp theo. Sụp giá nghĩa là có giá đóng cửa ngày thấp hơn hoặc bằng 20% giá đóng cửa tại cutoff. Đây là kết cục về giá, **không phải nhãn thao túng**. Điểm cao chỉ cho biết token đáng được xem xét trước.

- Mã nguồn: [src/memecoin/model/](../src/memecoin/model/). Tham số: mục `risk_score` và `risk_score_v2` của [thresholds.yaml](../configs/thresholds.yaml).
- Định nghĩa feature: [FEATURES.md](FEATURES.md). Giao thức test: [TEST_PROTOCOL.md](TEST_PROTOCOL.md). Kết quả đầy đủ: [TEST_RESULTS.md](TEST_RESULTS.md).

## 1. Dữ liệu và nhãn

| Tập | Cutoff (UTC, 2026) | Token | Có nhãn | Sụp giá | Đủ 30 giá đóng cửa sau cutoff |
|---|---|---:|---:|---:|---:|
| Train | 09/06 đến 13/07 | 123 | 120 | 37 | 32 |
| Validation | 13/08 đến 30/08 | 48 | 48 | 11 | 10 |
| Test | 30/09 đến 23/10 | 93 | 92 | 12 | 16 |

Tổng cộng 264 token mới trên Base, Ethereum và Solana. Bốn token không có nến nào sau cutoff nên không có nhãn và bị loại khỏi các chỉ số. Hai khoảng đệm 30 ngày tách cửa sổ nhãn của tập trước khỏi cutoff của tập sau.

Nhãn cũng nhận một proxy rug pull: giá giảm hơn 99% trong một ngày và hai ngày sau có volume dưới 1% ngày đó. Trong dữ liệu này, proxy không thêm ca dương nào ngoài điều kiện giá.

**Nhãn âm nghĩa là chưa quan sát thấy sụp giá**, không phải chắc chắn không xảy ra. Ngày không có nến có thể do không có giao dịch hoặc do nguồn thiếu dữ liệu.

## 2. Sáu phương pháp

| Tên | Tên trong mã | Học từ dữ liệu | Đầu ra |
|---|---|---|---|
| Doubling rule | `naive` | Không | Cảnh báo nếu giá tăng > 100% trước cutoff |
| Return ranking | `ret_continuous` | Không | Xếp theo chính mức tăng giá trước cutoff |
| Weighted rules | `rule_v1` | Chỉ ngưỡng cao | Điểm 0–100 và lý do |
| Scorecard | `rule_v2` | Cờ, điểm và ngưỡng | Điểm 0–100 và lý do |
| Logistic regression (LR) | `lr` | Có | Xác suất |
| Gradient boosting (GB) | `gb` | Có | Xác suất, trung bình của 20 mô hình |

### 2.1 Hai baseline theo giá

Cả hai dùng `vp_ret_total`, mức tăng từ ngày giao dịch đầy đủ đầu tiên đến cutoff. Doubling rule coi mọi token tăng hơn 100% như nhau; return ranking giữ lại độ lớn của mức tăng. So mô hình với return ranking cho biết các dữ liệu khác có thêm gì ngoài giá quá khứ hay không.

### 2.2 Weighted rules

Mười một cờ có trọng số đặt trước khi xem kết quả validation, tổng bằng 100. Điểm là tổng trọng số của các cờ bật.

| Cờ | Trọng số | Scorecard (điểm học trên 168 token phát triển) |
|---|---:|---:|
| Top-10 holder nắm > 30% cung | 15 | — |
| Ví mới trong top-10 nắm > 30% cung | 10 | — |
| Có ngày wash đã xác minh | 15 | — |
| Có ngày LPI đã xác minh | 10 | — |
| Có ngày qua sàng lọc wash | 5 | −2 |
| Có ngày qua sàng lọc LPI | 5 | +47 |
| Drawdown ≥ 80% trước cutoff | 15 | −35 |
| Lệnh mua 100 USD đẩy giá > 10% | 10 | −35 |
| Thanh khoản < 5.000 USD | 5 | −60 |
| Creator bán > 5% cung vào pool | 5 | — |
| Creator chiếm > 5% volume bán 7 ngày | 5 | — |
| Giá tăng > 100% | — | +53 |

Ngưỡng trung bình cố định ở 20. Ngưỡng cao được chọn trên tập học theo F1 và nhận giá trị **10**, thấp hơn ngưỡng trung bình. Vì ngưỡng cao được xét trước, không token nào rơi vào mức trung bình.

### 2.3 Scorecard

Scorecard được thiết kế sau khi đã xem kết quả validation đầu tiên của weighted rules. Quy trình học chỉ dùng tập học:

1. Xét 15 cờ ứng viên. Giữ cờ có ít nhất 5 token, tỷ lệ sụp lệch khỏi nền ít nhất 25% (theo lift đã co về nền), và không đảo chiều giữa nửa sớm và nửa muộn.
2. Lấy tối đa 6 cờ có độ lệch lớn nhất, khớp logistic regression L2 (C = 0,5).
3. Đổi hệ số thành điểm nguyên sao cho tổng điểm dương bằng 100, cộng điểm các cờ bật rồi cắt về 0–100.
4. Mức cao đòi hỏi thêm ít nhất một **cờ hành vi** (holder, thanh khoản hoặc giao dịch) có điểm dương.

Hai cờ hành vi được giữ lại, price impact và thanh khoản thấp, đều mang điểm âm. Điều kiện ở bước 4 vì vậy không thể thoả, và scorecard **không thể phát mức cao**. Ngưỡng cao 95 cũng là ngưỡng suy biến: mọi ngưỡng ứng viên đều có F1 = 0 trên dữ liệu học.

### 2.4 Logistic regression và gradient boosting

| Mô hình | Siêu tham số cố định |
|---|---|
| LR | Phạt L2, C = 0,3, tối đa 2.000 vòng lặp |
| GB | 100 cây, độ sâu 2, learning rate 0,05, subsample 0,8, ít nhất 3 quan sát mỗi lá; trung bình xác suất của 20 seed (101 đến 120) |

Siêu tham số không được tinh chỉnh, vì mẫu quá nhỏ để tìm kiếm đáng tin cậy.

## 3. Tiền xử lý cho LR và GB

Mọi thống kê dưới đây chỉ học trên tập học, rồi áp nguyên cho tập đánh giá.

1. Chặn trên `lq_price_impact_buy` và `lq_turnover_7d` ở bách phân vị 95.
2. Biến đổi sign(x) · log(1 + |x|) cho cột có độ lệch (skewness) tuyệt đối lớn hơn 2.
3. Điền giá trị thiếu bằng trung vị.
4. Chuẩn hoá theo trung bình và độ lệch chuẩn, cắt về [−5, 5].
5. Loại cột hằng số. Trên tập phát triển, `tg_n_lpi_event_days` bị loại, còn 41 trong 42 feature.
6. Thêm cờ thiếu cho ba nhóm: giao dịch, tập trung sở hữu, thanh khoản.

Sáu cột khuyết ở mọi token Solana được điền trung vị lấy từ Ethereum và Base: `hc_holder_growth_3d`, `hc_fresh_top10_share`, `cr_creator_share`, `cr_creator_outflow_share`, `cr_creator_sold_to_pool_share`, `cr_serial_deployer`.

## 4. Chọn ngưỡng cảnh báo

Tập học được chia thành ba khối liền nhau theo cutoff. Mô hình học trên hai khối và dự đoán khối còn lại, lần lượt cho cả ba. Ngưỡng của LR và GB là giá trị tối đa F1 trên các dự đoán ngoài khối (out-of-fold) này.

| Bản | Tập học | Ngưỡng LR | Ngưỡng GB |
|---|---|---:|---:|
| Chính | 168 token phát triển, 48 ca dương | 0,3233 | 0,3501 |
| Phụ | 120 token train, 37 ca dương | 0,3699 | 0,2700 |

Trong bước này token muộn có thể góp phần dự đoán token sớm hơn, nhưng chỉ bên trong tập học. Kết quả ngoài khối dùng để chọn ngưỡng, không phải bằng chứng về hiệu năng.

## 5. Chỉ số

| Chỉ số | Ý nghĩa |
|---|---|
| Average precision (AP) | Trung bình precision tại các mức điểm, trọng số là phần recall tăng thêm. Cao khi ca dương nằm đầu danh sách. Trong tệp kết quả có tên `pr_auc` |
| P@5, P@10 | Tỷ lệ ca dương trong 5 và 10 token đầu; điểm hoà ở biên được tính theo kỳ vọng |
| Precision, recall | Tính tại ngưỡng đã chọn trước test |
| Brier | Sai số bình phương trung bình của xác suất, thấp là tốt; chỉ cho LR và GB |

**Khoảng tin cậy.** Lấy mẫu lại token của tập đánh giá 1.000 lần có hoàn lại, bỏ lần không có ca dương, lấy bách phân vị 2,5 và 97,5. Khi so hai phương pháp, dùng cùng các mẫu lặp và tính hiệu AP (bootstrap theo cặp). Mô hình được giữ cố định, nên khoảng này không phản ánh dao động do tập học nhỏ.

**Quy tắc kết luận đặt trước test:** chỉ viết "tốt hơn return ranking" khi toàn bộ khoảng 95% của hiệu AP nằm trên 0.

## 6. Kết quả tóm tắt

| Phương pháp | AP validation | AP test | KTC 95% (test) | P@5 | P@10 |
|---|---:|---:|---:|---:|---:|
| Doubling rule | 0,455 | 0,324 | 0,133 đến 0,548 | 0,421 | 0,421 |
| Return ranking | 0,801 | 0,478 | 0,244 đến 0,754 | 0,600 | 0,500 |
| Weighted rules | 0,190 | 0,171 | 0,082 đến 0,397 | 0,267 | 0,307 |
| Scorecard | 0,519 | 0,304 | 0,121 đến 0,553 | 0,450 | 0,433 |
| LR | 0,819 | 0,680 | 0,414 đến 0,890 | 0,800 | 0,600 |
| GB | 0,887 | 0,550 | 0,334 đến 0,867 | 0,600 | 0,600 |

Cột validation dùng mô hình học trên train; cột test dùng mô hình học trên toàn bộ tập phát triển. P@5 và P@10 tính trên test. Tỷ lệ sụp giá là 22,9% trên validation và 13,0% trên test, nên không so AP trực tiếp giữa hai tập.

- **Chưa phân biệt được LR hoặc GB với return ranking.** Hiệu AP trên test là +0,202 [−0,004; +0,367] cho LR và +0,072 [−0,124; +0,289] cho GB. Trên validation, hai khoảng tương ứng cũng chứa 0.
- **Return ranking hơn doubling rule** 0,154 [0,027; 0,345]. Chỉ so với quy tắc nhị phân sẽ phóng đại lợi ích của mô hình.
- **Cảnh báo:** LR phát 25 cảnh báo và bắt 11 trong 12 ca; GB phát 17 và bắt 9.
- **Hai bảng điểm theo luật không dùng được để cảnh báo:** weighted rules gắn mức cao cho 48 trong 92 token, chỉ đúng 5; scorecard không phát cảnh báo nào.

### Nhóm C: token tham chiếu lâu đời

Nhóm C chỉ có feature giá và giao dịch, nên đồ án học các mô hình rút gọn riêng trên train. Trong 33 token C thuộc giai đoạn phát triển, không token nào có sụp giá quan sát được. Doubling rule cảnh báo 1 token, weighted rules rút gọn 8, LR rút gọn 24, GB rút gọn 30. Kết quả này không đánh giá mô hình chính. Nó cho thấy mô hình học trên token mới không nên áp thẳng cho token lâu đời.

## 7. Giới hạn

- **Ít ca dương.** Test chỉ có 12 ca, nên khoảng tin cậy rộng và không kết luận theo từng chuỗi.
- **Validation chỉ mang tính thăm dò.** Mẫu được mở rộng một lần sau khi đã xem kết quả validation đầu tiên. Kết luận dựa trên tập test.
- **Nhãn phụ thuộc độ phủ.** Trong 80 ca âm của test, 65 ca thiếu ít nhất một ngày sau cutoff. Nếu coi 14 ngày im lặng liên tiếp là sụp giá, AP giảm còn 0,560 (LR) và 0,483 (GB).
- **Return và nhãn dùng chung một mốc giá.** Giá tại cutoff cao bất thường vừa làm mức tăng lớn vừa làm mức giảm sau đó dễ xảy ra. Return ranking có thể đúng chỉ vì giá đảo chiều, không cần có thao túng.
- **Khác biệt giữa các chuỗi.** Độ phủ và định nghĩa của vài feature khác nhau theo chuỗi, nên mô hình có thể học chuỗi thay cho hành vi.
- **Xác suất chưa hiệu chỉnh.** Trên test, xác suất trung bình của LR là 25,1% và GB là 18,0%, cao hơn tỷ lệ quan sát 13,0%.
- **Đánh giá hồi cứu.** Xếp hạng gộp mọi ngày cutoff của một tập, khác với việc ra quyết định từng ngày.
- **Không đo độ chính xác của bộ phát hiện thao túng.** Việc này cần nhãn do người gán, hiện chưa hoàn tất; xem [ANNOTATION_CODEBOOK.md](ANNOTATION_CODEBOOK.md).
