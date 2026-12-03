# MODEL: risk score và mô hình (train → validation) — bản nháp 2026-12-03 [claude], chờ sinh viên duyệt

> Dòng lịch 07–13/12 (PLAN Mục 8) làm sớm theo yêu cầu sinh viên (báo cáo giảng viên 05/12). **Chưa chạy tập test.** Mọi con số dưới đây lấy từ `data/processed/model/` (`metrics.json`, `ablation.csv`, `group_c_scores.csv`, `run.json` có SHA-256 đầu vào). Chạy lại: `.venv/bin/python scripts/run_model.py` (từ chối split test). Số nhỏ (validation 27 token, 6 ca dương) nên **mọi kết luận chỉ là dấu hiệu, khoảng tin cậy rất rộng**.
>
> **Cập nhật 2026-12-03 tối: dựng lại sau khi holder Solana nâng trần (`features.csv` SHA 53f5cd71…, trước đó a53634ad…); kết luận không đổi.** Số trước → sau: LR PR-AUC validation 0,795 → 0,804 (CI 0,49–1,00 → 0,50–1,00); GB (TB 20 seed) 0,621 → 0,692 (CI 0,26–0,94 → 0,32–1,00), trung vị theo seed 0,63 → 0,68 (khoảng 0,61–0,74 → 0,61–0,75); LR − giá liên tục +0,05 → +0,06 (CI −0,21 đến +0,30); GB − giá liên tục −0,13 → −0,06; LR − cờ +0,42 → +0,43; GB − cờ +0,25 → +0,32 (CI +0,01 đến +0,67). Baseline cờ 0,370, giá liên tục 0,747, rule v1 0,185 và rule v2 0,519 không đổi. Ablation, nhóm B, nhãn biến thể đã cập nhật theo `metrics.json`/`ablation.csv` mới; nhóm C (mục 7) không đổi.

## 1. Khái niệm mới (3 tầng, ngắn)

| Khái niệm | Như trẻ 5 tuổi | Định nghĩa học thuật | Ví dụ đời thường |
|---|---|---|---|
| PR-AUC | Xếp hạng các bạn theo "nghi ngờ", xem các bạn thật sự có lỗi có đứng đầu hàng không | Diện tích dưới đường precision–recall; mức chuẩn ngẫu nhiên = tỷ lệ ca dương (validation: 6/27 = 0,22) | Cô giáo xếp danh sách nghi vấn; điểm cao nếu người có lỗi ở đầu danh sách |
| Bootstrap CI | Rút bài làm lại nhiều lần xem điểm dao động bao nhiêu | Lấy mẫu có hoàn lại 1.000 lần từ validation, lấy khoảng 2,5–97,5% | Chấm lại bài thi bằng nhiều bộ đề con để biết điểm có ổn không |
| Ablation | Bỏ lần lượt từng món đồ chơi xem trò chơi còn chạy không | Huấn luyện lại không có một nhóm feature, so PR-AUC | Bỏ từng nguyên liệu ra khỏi công thức để biết nguyên liệu nào quan trọng |
| Brier score | Đoán "mưa 80%" mà trời nắng thì bị trừ điểm | Trung bình (xác suất − kết quả)²; càng thấp càng tốt (đoán cố định 22% cho ra ≈ 0,17) | Dự báo thời tiết có "nói đúng mức tự tin" không |

## 2. Dữ liệu và nhãn

- Feature: `data/processed/features/features.csv` (127 token train + validation). Mô hình chính dùng nhóm A + B (94 token, 3 chuỗi); nhóm C (33 token) chỉ để chấm (RQ4).
- Nhãn (PLAN 5.2, `src/memecoin/model/labels.py`): dương tính nếu trong (cutoff, cutoff + 30 ngày] có rug pull `confirmed` **hoặc** giá đóng cửa thấp nhất giảm ≥ 80% so với giá đóng cửa tại cutoff. Token không có nến trong cửa sổ nhãn: nhãn NaN, loại khỏi mẫu số.
- **Kiểm tra cổng: KHỚP.** Tính lại trên A + B: 25/92 ca dương (Ethereum 7/29, Base 5/21, Solana 13/42), 2 token không có nến bị loại (đúng số của cổng 20/11 và 30/11). Train: 19/65 (29%); validation: 6/27 (22%). Validation theo chuỗi: Base 1/4, Ethereum 1/8, Solana 4/15 → **không tách chỉ số theo chuỗi** (quá ít ca dương).
- Nhãn chỉ mô tả kết cục giá, **không kết luận thao túng** (PLAN 5.2).

## 3. Các cách chấm điểm (đều chạy trên A + B)

1. **Baseline ngây thơ:** nguy hiểm nếu `vp_ret_total > 1,0` (giá tăng > 100% trước cutoff).
2. **Rule score 0–100** (`rule_score.py`, cờ/trọng số trong `configs/thresholds.yaml` mục `risk_score`, `source: project_choice`): 11 cờ (top-10 > 30%, ví mới > 30%, ngày wash/LPI xác minh bằng swap, ngày qua sàng lọc wash/LPI, giảm ≥ 80% từ đỉnh, price impact lệnh 100 USD > 10%, thanh khoản < 5.000 USD, creator bán). Trọng số đặt **trước khi xem validation**, tổng 100; feature thiếu thì cờ không bật. Mỗi token có `risk_score`, `risk_level` (thấp < 20 ≤ trung bình < ngưỡng cao ≤ cao) và `top_reasons` (`predictions.csv`). Ngưỡng "cao" chọn trên train theo F1: kết quả **10** (cạnh dưới của lưới, nghĩa là gần như cờ nào bật cũng bị gắn cao).
3. **Logistic regression (L2, C = 0,3)** và 4. **Gradient boosting** (100 cây, độ sâu 2, learning rate 0,05, subsample 0,8): siêu tham số cố định, **không tinh chỉnh** vì n quá nhỏ. Tiền xử lý chỉ fit trên train: cột lệch đuôi (|skew| > 2) qua sign·log1p, điền thiếu bằng trung vị train, chuẩn hoá, cắt ±5, thêm cột chỉ báo "thiếu cả nhóm" cho từng nhóm. Cột hằng/toàn thiếu trên train bị bỏ. Base thiếu một số cột creator/ví mới và Solana thiếu holder/LP nên các cột đó được điền thiếu + chỉ báo thiếu; nghĩa là mô hình có thể học "thiếu dữ liệu" gắn với chuỗi, một nguồn nhiễu cần ghi trong báo cáo. Seed = 20261112 (`split.yaml`).
5. Ngưỡng quyết định của LR/GB chọn bằng F1 trên dự đoán out-of-fold của train (CV 3 khối cutoff liền nhau); rule dùng ngưỡng cao ở trên.

## 4. Kết quả validation (27 token, 6 ca dương; trong ngoặc là bootstrap CI 95%) — sửa 2026-12-03 theo review độc lập (`docs/reviews/REVIEW_model.md`)

Thay đổi so với bản nháp đầu: (a) thêm baseline **`vp_ret_total` liên tục** (xếp hạng theo chính mức tăng giá, không có mô hình); (b) GB là **trung bình xác suất của 20 seed cố định** (`risk_score.gb_seeds`, không chọn seed) và báo thêm trung vị PR-AUC theo seed; (c) precision@k khi điểm hoà tính theo **kỳ vọng phá hoà ngẫu nhiên** (không phụ thuộc thứ tự dòng); (d) chặn trên theo bách phân vị 95 của train cho `lq_price_impact_buy`, `lq_turnover_7d` trước log/chuẩn hoá (ngưỡng trong config, `project_choice`; sửa theo review S2, không chọn theo validation).

| Cách | PR-AUC | p@5 | p@10 | Recall / Precision ở ngưỡng đã chọn | TP/FP/FN/TN |
|---|---|---|---|---|---|
| Baseline cờ (giá > +100%) | 0,37 (0,12–0,68) | 0,44 | 0,41 | 0,67 / 0,44 | 4/5/2/16 |
| **`vp_ret_total` liên tục** | **0,75 (0,40–1,00)** | 0,60 | 0,50 | (cùng ngưỡng 1,0) 0,67 / 0,44 | 4/5/2/16 |
| Rule bản 1 | 0,19 (0,07–0,37) | 0,00 | 0,10 | 0,17 / 0,07 | 1/14/5/7 |
| Rule bản 2 (mục 9) | 0,52 (0,16–0,88) | 0,56 | 0,41 | mức "cao" rỗng (n = 0 token, ngưỡng suy biến): không có recall/precision | 0/0/6/21 |
| Logistic regression | 0,80 (0,50–1,00) | 0,60 | 0,60 | 0,67 (0,25–1,00) / 0,67 (0,25–1,00) | 4/2/2/19 |
| Gradient boosting (TB 20 seed) | 0,69 (0,32–1,00) | 0,60 | 0,40 | 0,83 / 0,36 | 5/9/1/12 |

- Mức nền PR-AUC = 0,22. **GB theo seed (dựng lại 03/12 tối):** PR-AUC validation từng seed có trung vị **0,68**, khoảng 0,61–0,75 (20 seed cố định); bảng dùng trung bình xác suất của 20 seed (0,69). Con số 0,72 của bản nháp đầu (một seed) nằm trong dao động này. Chặn trên p95 train (S2) đổi ngưỡng quyết định của LR nhưng không đổi PR-AUC LR. Hệ số LR lớn nhất theo trị tuyệt đối: `hc_pool_share` −0,58, `vp_volume_change_max` −0,56, `vp_ret_total` +0,54.
- Precision của baseline nhị phân là precision của nhóm bị gắn cờ: 4/9 = 0,44. (Bản nháp đầu ghi p@5 = 0,60 do thứ tự dòng.)
- **Hiệu PR-AUC cặp (bootstrap cặp) so với baseline cờ:** LR +0,43 (CI +0,21 đến +0,67), GB +0,32 (+0,01 đến +0,67), rule v1 −0,19 (−0,45 đến 0,00).
- **So với `vp_ret_total` liên tục:** LR **+0,06 (−0,21 đến +0,30)**, GB −0,06 (−0,42 đến +0,28), rule v1 −0,56 (−0,88 đến −0,26), baseline cờ −0,38 (−0,65 đến −0,16); rule v2 −0,23 (−0,56 đến +0,12).
- **Kết luận đã sửa:** LR xếp hạng tốt hơn *cờ nhị phân* "giá > +100%", nhưng **không phân biệt được với việc xếp hạng theo chính mức tăng giá**. Dữ liệu hiện tại chưa cho thấy 4 nhóm feature hành vi (tg, hc, lq, cr) thêm được gì so với "giá đã tăng bao nhiêu". Mức tăng giá dự báo **kết cục giá** (sụp ≥ 80%), không phải bằng chứng thao túng (AGENTS Mục 12). Khớp ablation: chỉ nhóm vp đã đạt 0,88 với LR.
- **Rule score bản 1 không dùng được:** PR-AUC validation 0,19 và train 0,25, dưới tỷ lệ ca dương. Trên train nhiều cờ "rủi ro" có tỷ lệ sụp thấp hơn nền 29%: thanh khoản < 5.000 USD (16%, Fisher p = 0,15), price impact > 10% (12%, p = 0,12), giảm ≥ 80% từ đỉnh (14%, p = 0,20), top-10 > 30% (22%, p = 0,40; p hai phía, không hiệu chỉnh đa phép thử). **Chưa phân biệt được với ngẫu nhiên**; giả thuyết (chưa kiểm chứng): token đã chết hoặc đã sụp trước cutoff thì không còn gì để giảm thêm 80%. Chỉ cờ sàng lọc LPI (6 token, 4 dương, p = 0,055) và creator bán (3 token, 2 dương, p = 0,20) cùng hướng, rất ít ca. Cờ wash/LPI xác minh bằng swap gần như không bật (0–1 token) nên 25/100 điểm trọng số hầu như không bao giờ được cộng.
- **Train (tham khảo):** PR-AUC in-sample LR 0,96 và GB 1,00 (quá khớp, không dùng). CV 3 khối cutoff, PR-AUC gộp out-of-fold: LR 0,67, GB 0,53 (nền 0,29). Cửa sổ nhãn 30 ngày dài hơn khoảng cutoff train (35 ngày), khối đầu được dự đoán bởi mô hình học từ khối sau (tương lai), token cùng ngày cutoff có thể ở hai khối: **không trích số này như bằng chứng ngoài mẫu**; nó chỉ dùng để chọn ngưỡng quyết định.
- CI chỉ phản ánh sai số lấy mẫu của validation với mô hình cố định, không gồm dao động do tập train nhỏ.

### 4.1 Riêng nhóm B (review F5: `vp_ret_total` gần như là tiêu chí chọn nhóm A, nên baseline cờ ≈ nhãn nhóm)

Chỉ A + B được chấm; B là token chọn ngẫu nhiên, không bị chọn theo mức tăng giá. Validation B: **n = 21, 4 ca dương** (nền 0,19); train B: n = 53, 10 ca dương (điểm LR/GB/rule v2 là out-of-fold, naive/ret liên tục/rule v1 không có tham số fit). Ngưỡng tối thiểu để báo là 3 ca dương; CI rất rộng, chỉ đọc như dấu hiệu.

| Cách | PR-AUC validation B (CI) | PR-AUC train B (CI) |
|---|---|---|
| Baseline cờ | 0,43 (0,10–1,00) | 0,28 (0,11–0,56) |
| `vp_ret_total` liên tục | 0,76 (0,25–1,00) | 0,42 (0,19–0,78) |
| Rule bản 1 | 0,19 (0,05–0,38) | 0,15 (0,07–0,29) |
| Rule bản 2 | 0,60 (0,10–1,00) | 0,34 (0,11–0,63) |
| Logistic regression | 0,82 (0,40–1,00) | 0,41 (0,17–0,74) |
| Gradient boosting | 0,49 (0,17–1,00) | 0,32 (0,14–0,64) |

Trên B, hai cách đứng đầu (LR 0,82; giá liên tục 0,76) và cách đứng cuối (rule v1 0,19) giữ thứ tự như toàn mẫu; GB tụt gần baseline cờ (0,49 so với 0,43). Vì vậy kết luận trên không chỉ do nhóm A, nhưng B validation chỉ có 4 ca dương nên chưa kết luận chắc. Số trên A + B không phải ước lượng cho toàn thị trường.

## 5. Baseline ngây thơ báo nhầm đến đâu (RQ4, trên A + B)

Trong 94 − 2 = 92 token có nhãn, baseline gắn cờ 27 token tăng > 100%: **16 sụp thật (precision 59%), 11 không sụp** (train: 12/18 sụp; validation: 4/9 sụp). Theo nhóm: A 18 cờ (11 sụp, 7 không); B 9 cờ (5 sụp, 4 không). Tức khoảng 41% token bị gắn "nguy hiểm" vì giá tăng thì **không** sụp ≥ 80% trong 30 ngày sau.

## 6. RQ3: ablation theo nhóm (PR-AUC validation, `ablation.csv`; chạy lại 2026-12-03)

PR-AUC đầy đủ: LR 0,804; GB 0,692 (TB 20 seed). Δ là thay đổi so với mô hình đầy đủ, CI bootstrap cặp.

| Bỏ nhóm | LR Δ (CI) | GB Δ (CI) |
|---|---|---|
| vp | −0,151 (−0,37 đến 0,00) | −0,014 (−0,30 đến +0,26) |
| tg | +0,038 (−0,03 đến +0,15) | −0,031 (−0,24 đến +0,17) |
| hc | +0,005 (−0,10 đến +0,13) | −0,087 (−0,25 đến 0,00) |
| lq | +0,022 (0,00 đến +0,11) | +0,053 (0,00 đến +0,21) |
| cr | +0,060 (0,00 đến +0,20) | +0,002 (−0,02 đến +0,03) |

Chỉ dùng một nhóm (phân tích phụ, không phải kết quả chính): tốt nhất là `vp` (LR 0,88; GB 0,67); `only_cr` với LR rất thấp (0,22); các nhóm còn lại 0,60–0,67 (LR) và 0,52–0,62 (GB). **Mọi khác biệt, kể cả `only_cr`, chỉ là dấu hiệu:** có 24 phép so sánh không hiệu chỉnh đa phép thử, nên 1 phép có CI không chứa 0 không đủ để gọi là có ý nghĩa. Chỉ có thể nói thận trọng: nhóm volume–price (vp) mang nhiều tín hiệu nhất khi đứng một mình (và đây chính là nhóm chứa `vp_ret_total`); bỏ `cr`, `tg` hay `hc` không làm LR kém đi; chưa thể xếp hạng các nhóm còn lại.

**Biến chuỗi (review F3).** `cr_via_factory` (Solana luôn bằng 1, Base 0,59, Ethereum 0,17) và `cr_deploy_to_pool_hours` (định nghĩa khác theo chuỗi) gần như là biến giả chuỗi. Hai hàng thêm:

| Biến thể | LR PR-AUC val (Δ vs đầy đủ, CI) | GB PR-AUC val (Δ, CI) |
|---|---|---|
| Chỉ 3 biến giả chuỗi (ethereum/base/solana) | 0,25 (−0,55; −0,82 đến −0,30) | 0,25 (−0,44; −0,77 đến −0,13) |
| Đầy đủ trừ 2 cột trên (phân tích phụ) | 0,863 (+0,06; 0,00 đến +0,20) | 0,694 (+0,00; −0,02 đến +0,03) |

Nhận xét: chuỗi một mình xếp hạng gần mức nền (0,25 so với nền 0,22) và bỏ hai cột này không làm mô hình kém đi (LR còn tốt hơn nhẹ, trong nhiễu). Vậy kết quả validation không phải do mô hình đọc chuỗi qua hai cột creator; nhưng mẫu nhỏ nên chưa loại hẳn được.

## 7. RQ4: nhóm C (33 token "hợp lệ", chỉ có vp + tg)

C không dùng để train và không vào chỉ số chính. Để công bằng, dùng bản mô hình/rule chỉ có nhóm vp + tg (huấn luyện trên A + B train; ngưỡng chọn như trên). Nhãn C: 0/33 sụp ≥ 80% trong cửa sổ.

| Cách (chỉ vp + tg) | Token C bị gắn cao | Cùng cách trên A + B validation |
|---|---|---|
| Baseline ngây thơ | 1/33 (3%) | 9/27 |
| Rule score (ngưỡng cao 10) | 8/33 (24%) | 12/27 |
| Logistic regression | 9/33 (27%) | 8/27 |
| Gradient boosting (TB 20 seed) | 7/33 (21%) | 15/27 |

Baseline ngây thơ ít báo nhầm nhóm C chỉ vì token lâu đời hiếm khi tăng > 100% trong 7 ngày; mô hình gắn cao khoảng một phần tư token C. Theo PLAN Mục 4.1 (sửa 20/11), token C bị gắn cao phải được kiểm tay (niêm yết, tin tức, holder) trước khi gọi là false positive; chưa làm. LR vp + tg có PR-AUC validation 0,92 và GB 0,62, rule 0,20 (chỉ tham khảo).

## 8. Hạn chế và việc mình tự chọn (xin sinh viên duyệt)

**Tự chọn (đều ghi `project_choice` trong `configs/thresholds.yaml`):** 11 cờ, trọng số và ngưỡng của rule; lưới ngưỡng "cao"; danh sách feature từng nhóm; log nếu |skew| > 2, clip ±5; siêu tham số LR/GB cố định; 3 khối CV; chọn ngưỡng quyết định bằng F1 trên out-of-fold của train; 1.000 lần bootstrap. Đã thêm `scikit-learn==1.9.1` (kéo theo scipy, threadpoolctl) vào `requirements.txt`.

**Hạn chế:**
- Validation chỉ 27 token / 6 ca dương: CI rộng (PR-AUC LR 0,50–1,00); không tách theo chuỗi; mọi so sánh giữa LR và GB nằm trong nhiễu.
- Train chỉ 65 token, nhãn chồng lấn về thời gian (cửa sổ 30 ngày > khoảng cutoff 35 ngày), CV trong train không sạch.
- Thiếu dữ liệu theo chuỗi (Solana thiếu holder/LP/creator; Base thiếu ví mới/serial deployer): LR/GB có thể học "chuỗi nào" qua cột chỉ báo thiếu. Khi `features.csv` đổi (holder Solana), cần chạy lại script.
- Giá trị 1e33 (`lq_price_impact_buy`) và 1e20 (`lq_turnover_7d`) là 2 pool V2 Ethereum trong train đã cạn thanh khoản trước cutoff (dự trữ quote gần 0; công thức đúng, không phải lỗi). Cả hai đều có nhãn dương và "sụp sau cutoff" là hệ quả hiển nhiên (không rò rỉ nhưng nên báo riêng). Đã chặn trên theo bách phân vị 95 của train trước log/chuẩn hoá (sửa theo review S2, ngưỡng trong config, không chọn theo validation): PR-AUC validation trước/sau sửa: LR 0,795 / 0,795, GB (seed 20261112) 0,718 / GB trung bình 20 seed 0,621 (khác biệt của GB chủ yếu do bỏ chọn một seed, không do chặn trên: cây không đổi theo biến đổi đơn điệu).
- **Nhãn âm có token gần như ngừng giao dịch (review S3):** trong 67 ca âm của A + B, 4 token chỉ có ≤ 3 nến trong cửa sổ nhãn, 6 token ≤ 7 nến, 20 token < 15 nến (nhãn chỉ nhìn giá đóng cửa các nến có mặt, nên token chết lặng mà giá chưa giảm 80% được nhãn 0). Đúng định nghĩa PLAN 5.2 nhưng làm nhãn âm lẫn "đã ngừng giao dịch".
- **CV trong train không tách thời gian (review S4)**, không dùng làm bằng chứng ngoài mẫu.
- **Thiếu ca wash/LPI xác minh bằng swap** (2 ngày wash trong 89 token): cờ tương ứng gần như không bao giờ bật.
- **`vp_ret_total` gần trùng tiêu chí nhóm A** (review F5): xem 4.1 cho chỉ số riêng nhóm B.
- **Chốt chặn rò rỉ (review S5):** `run_model.py` dừng nếu feature/cờ có tiền tố `label` hoặc sai tiền tố nhóm; kiểm tương tự trong `tests/test_no_leakage.py`.
- Rule score hiện kém hơn mức ngẫu nhiên (mục 4); đây là kết quả thật, chưa được chỉnh theo validation.
- Mô hình dự đoán "sụp ≥ 80% trong 30 ngày", không phải "thao túng". Không có kết luận về hành vi thao túng nếu không có bằng chứng ví/pool/giao dịch (AGENTS Mục 12).
- Test chưa chạy; khi chạy sẽ chỉ một lần, sau khi sinh viên duyệt.

**Câu hỏi cần sinh viên quyết định:** (1) giữ rule score hiện tại như một kết quả âm (cờ rủi ro không dự báo sụp tiếp) hay chỉnh lại thiết kế cờ/trọng số bằng train (ví dụ chỉ dùng cờ cùng hướng) và ghi rõ; (2) có đổi định nghĩa target (ví dụ sụp ≥ 80% *tính từ token còn sống tại cutoff*, hoặc thêm mức "tương đối so với chuỗi") không, vì PLAN cấm đổi khi chưa đồng ý; (3) thêm bước kiểm tay các token C bị gắn cao vào lịch 10–17/12.

## 9. Rule score bản 2 (scorecard) — 2026-12-03 [claude], chờ sinh viên duyệt

**Bản 2 được thiết kế sau khi đã xem kết quả validation của bản 1 (rule 11 cờ kém nền), nhưng mọi lựa chọn (cờ, hệ số, điểm, ngưỡng) chỉ dùng train (A + B, 65 token, 19 ca dương). Validation không được dùng để chọn gì; số validation của bản 2 đã được in nhiều lần khi chạy thử, không có tham số nào đổi sau khi thấy chúng. Kết luận cuối cùng thuộc về tập test chạy một lần.** Mã: `src/memecoin/model/rule_score_v2.py`, bước `run_v2` trong `scripts/run_model.py`, cấu hình `configs/thresholds.yaml` mục `risk_score_v2` (`project_choice`, 2026-12-03), test `tests/test_rule_score_v2.py`. Đầu ra: `data/processed/model/{rule_v2_flags.csv, predictions.csv (cột *_v2), group_c_scores.csv, metrics.json (khối rule_score_v2)}`; bản 1 giữ nguyên số.

**Scorecard (bảng điểm) giải thích 3 tầng.** (1) Như trẻ 5 tuổi: mỗi dấu hiệu đáng ngờ được cộng vài điểm, dấu hiệu "yên tâm" bị trừ điểm, cộng lại ra một con số. (2) Học thuật: mô hình logistic regression L2 trên các cờ nhị phân; hệ số được nhân hệ số tỉ lệ rồi làm tròn thành điểm nguyên (tổng điểm các cờ dương = 100), điểm = tổng điểm cờ bật, kẹp về [0, 100]. (3) Đời thường: bảng điểm xét vay ngân hàng, ví dụ "có nợ xấu +30, thu nhập ổn định −20".

**Cách làm (đều trên train):**
1. 15 cờ ứng viên đặt sẵn trong config: 10 cờ **hành vi** (ví/pool/giao dịch: holder, creator, thanh khoản, swap, wash/LPI xác minh bằng swap), 3 cờ **`price_pattern`** (sàng lọc wash, LPI pha 1, pump & dump: chỉ tính từ nến OHLCV), 1 cờ giá `ret_gt_100` (bối cảnh), 1 trạng thái `drawdown_ge_80` (cho phép điểm âm). **Sửa phân loại 2026-12-03 theo review vòng 2 (V1, AGENTS Mục 12):** ban đầu 3 cờ OHLCV bị gắn nhầm `behavior`; vì chúng chỉ là dấu hiệu từ giá nên đổi thành `price_pattern`. Đây là sửa theo nguyên tắc dự án, không theo validation: cờ được chọn, hệ số, điểm và ngưỡng trung bình giữ nguyên; chỉ mức "cao" đổi (xem dưới).
2. Giữ cờ có ≥ 5 token mang cờ, |ln lift| ≥ ln 1,25, và hướng lift không đảo giữa nửa sớm/nửa muộn của train; lift co về nền (sức mạnh 2). Tối đa 6 cờ, ưu tiên |ln lift| lớn nhất.
3. LR L2 (C = 0,5 cố định) trên cờ đã chọn → điểm nguyên.
4. Ràng buộc "giá tăng không phải nhãn": "cao" cần điểm ≥ ngưỡng cao **và** ≥ 1 cờ hành vi bật có điểm dương. "Trung bình" chỉ cần điểm ≥ ngưỡng.
5. Ngưỡng chọn trên điểm out-of-fold của train (3 khối cutoff liền nhau; mỗi fold làm lại cả bước chọn cờ + fit): cao = F1 tối đa, trung bình = F2 tối đa trong các ngưỡng thấp hơn; lưới 5–95 bước 5.

**Cờ được chọn (train; nền 29,2% = 19/65):**

| Cờ | Loại | Token mang cờ (dương) | Lift | Hệ số LR | Điểm |
|---|---|---:|---:|---:|---:|
| giá > +100% (`ret_gt_100`) | giá (bối cảnh) | 18 (12) | 2,15 | +1,25 | +72 |
| LPI pha 1 (`lpi_screen`) | `price_pattern` (chỉ từ nến OHLCV) | 6 (4) | 1,96 | +0,49 | +28 |
| giảm ≥ 80% từ đỉnh (`drawdown_ge_80`) | trạng thái | 14 (2) | 0,55 | −0,47 | −27 |
| thanh khoản < 5.000 USD | hành vi | 19 (3) | 0,58 | −0,35 | −20 |
| top-10 > 30% | hành vi | 23 (5) | 0,76 | −0,31 | −18 |
| price impact lệnh 100 USD > 10% | hành vi | 16 (2) | 0,49 | −0,28 | −16 |

Không đạt (ví dụ): pump & dump trước cutoff và creator bán ra (lift > 1 nhưng hướng đảo giữa hai nửa train), wash screen (lift ≈ 0,9), wash/LPI xác minh bằng swap, ví mới > 30%, buy ratio ≥ 90%, top-5 trader > 80% (0–1 token mang cờ). Chi tiết mọi ứng viên: `rule_v2_flags.csv`.

**Nhận xét thẳng:** bảng điểm bị cờ **giá** chi phối (+72 trên 100). **Không có cờ hành vi nào có điểm dương** (LPI pha 1 là bộ lọc OHLCV, không phải bằng chứng ví/pool/giao dịch); mọi cờ hành vi được chọn (thanh khoản, top-10, price impact) đều có điểm âm. Vì vậy ràng buộc "cao cần ≥ 1 cờ hành vi dương" không bao giờ thoả: mức "cao" của bản 2 **rỗng** (validation 0, train 0 token). **Bản 2 thực chất ≈ baseline cờ giá:** trên validation, "điểm ≥ 40" trùng cờ "giá > +100%" ở 26/27 token (bản 2 gắn 8 token, 4 dương; baseline gắn 9, 4 dương); phần chênh PR-AUC đến từ việc xếp lại thứ tự bên trong nhóm đã bị gắn cờ giá. Không trình bày bản 2 như một detector hành vi. Các cờ "thanh khoản mỏng", "top-10", "price impact" có điểm **âm** (token mang cờ này ít sụp thêm hơn nền, xem lý giải ở mục 4), tức bảng điểm đảo chiều trực giác ban đầu, và cần kiểm tay trước khi diễn giải là "thanh khoản thấp bảo vệ".

**Ngưỡng:** trung bình = 40 (F2 OOF 0,60); **cao = 95, chạm mép lưới và suy biến**: không ngưỡng nào cho F1 > 0 trên OOF (sau sửa V1 không còn cờ hành vi dương nên không token OOF nào đủ điều kiện "cao"; quy tắc phá hoà lấy ngưỡng cao hơn nên về mép 95, phá hoà ngược lại sẽ cho 5), vì vậy mức "cao" **rỗng, không dùng được**; mức "trung bình" mới mang thông tin. Trước sửa V1 mức "cao" có 1 token validation (1 dương) và 2 token train, chỉ do cờ OHLCV bị gắn nhầm là hành vi.

**Thiết kế đã cố định bằng văn bản ở trên (cờ ứng viên, tiêu chí chọn, LR, điểm, ngưỡng) trước phần kết quả. Cần nói thẳng: validation ĐÃ được nhìn trước khi thiết kế bản 2 (bản 1 đã chấm trên validation 27 token này, và bản 2 được thiết kế để sửa lỗi bản 1). Vì vậy số validation của bản 2 không còn là số "chưa nhìn": đọc như dấu hiệu tham khảo, kết luận thuộc về tập test chạy một lần. Trong quá trình làm, số validation của bản 2 được in ra khi chạy thử mã nhiều lần nhưng không có tham số nào bị đổi sau khi thấy chúng (chỉ thêm trường báo ngưỡng suy biến, và các sửa của bản 1 không đụng tới cờ/điểm của bản 2); bản chạy cuối cùng cho cùng số.**

**Kết quả validation (27 token, 6 ca dương; CI bootstrap 95%; bảng đầy đủ có đủ các cách ở mục 4):**

| Cách | PR-AUC | p@5 | p@10 | Recall / Precision (mức "cao" hoặc ngưỡng đã chọn) | TP/FP/FN/TN |
|---|---|---|---|---|---|
| Baseline cờ | 0,37 (0,12–0,68) | 0,44 | 0,41 | 0,67 / 0,44 | 4/5/2/16 |
| `vp_ret_total` liên tục | 0,75 (0,40–1,00) | 0,60 | 0,50 | 0,67 / 0,44 | 4/5/2/16 |
| Rule bản 1 | 0,19 (0,07–0,37) | 0,00 | 0,10 | 0,17 / 0,07 | 1/14/5/7 |
| **Rule bản 2** | **0,52 (0,16–0,88)** | 0,56 | 0,41 | mức "cao" rỗng (n = 0): không có recall/precision; metrics.json không ghi CI precision (n < 5) | 0/0/6/21 |
| Logistic regression | 0,80 (0,50–1,00) | 0,60 | 0,60 | 0,67 / 0,67 | 4/2/2/19 |
| Gradient boosting (TB 20 seed) | 0,69 (0,32–1,00) | 0,60 | 0,40 | 0,83 / 0,36 | 5/9/1/12 |

Mức nền PR-AUC = 0,22. Hiệu PR-AUC của bản 2 (bootstrap cặp): so với bản 1 **+0,33 (CI 0,03 đến 0,67)**; so với baseline ngây thơ +0,15 (CI −0,001 đến +0,45, chưa tách khỏi 0); so với `vp_ret_total` liên tục **−0,23 (CI −0,56 đến +0,12)**; so với GB −0,17 (−0,46 đến +0,08); so với LR **−0,29 (CI −0,52 đến −0,06, kém hơn)**. PR-AUC OOF trên train 0,56. Phân tầng validation: thấp 19 (2 dương), trung bình 8 (4 dương), cao 0; train: thấp 48 (7), trung bình 17 (12), cao 0. Cải thiện so với bản 1 chủ yếu nhờ cờ giá + sàng lọc LPI pha 1 (bộ lọc OHLCV), tức ≈ baseline cờ giá (xem mục "Nhận xét thẳng"); chưa chứng minh được cờ hành vi nào có giá trị riêng. Số A + B ở đây không phải ước lượng cho toàn thị trường (phụ thuộc tỷ lệ A:B của thiết kế mẫu).

**Nhóm C (RQ4):** bảng điểm đầy đủ dùng cờ holder/thanh khoản mà nhóm C không có nên **không chấm được**; số dưới đây là bản vp + tg fit riêng trên train (3 cờ: giá, LPI pha 1, giảm ≥ 80%; cùng ngưỡng cao 95, trung bình 40): C có 0/33 "cao" và 1/33 "trung bình"; ở A + B validation mức "cao" cũng rỗng (0/27) vì không có cờ hành vi dương, nên C không đo được false positive mức "cao" của bản 2.

**Lựa chọn tự đặt (xin duyệt):** danh sách và ngưỡng 15 cờ ứng viên; tối thiểu 5 token, |ln lift| ≥ ln 1,25, co lift k = 2, kiểm nhất quán 2 nửa; tối đa 6 cờ; C = 0,5; F1 cho "cao", F2 cho "trung bình"; lưới ngưỡng; điều kiện "cờ hành vi dương" cho mức cao.

**Điều chưa chắc:** 19 ca dương nên cờ được chọn không ổn định (mỗi fold chọn khác nhau); ngưỡng "cao" suy biến; điểm âm của các cờ thanh khoản/holder chưa được kiểm chứng bằng tay; bản 2 có thể chỉ phản ánh "token vừa tăng mạnh còn sống" so với "đã chết". Test chưa chạy.

## 10. Độ nhạy nhãn: im lặng ≥ 14 ngày (2026-12-03, sinh viên chốt)

**Đây là độ nhạy. Target chính không đổi (PLAN 5.2, sụp ≥ 80% hoặc rug xác nhận), chốt trước khi chạy test.** Lý do (review F1 của `docs/GATE_0612_REVIEW.md`): nhãn chính chỉ nhìn giá đóng cửa của các nến có mặt, nên token ngừng giao dịch mà giá chưa kịp giảm 80% được nhãn âm.

- **Định nghĩa** (`label_silent14`, `target.sensitivity_silent_days = 14`, `project_choice`): dương nếu nhãn chính dương **hoặc** trong (cutoff, cutoff + 30 ngày] có đoạn ≥ 14 ngày lịch liên tiếp không có nến ngày (tính cả đoạn từ nến cuối đến hết cửa sổ). Token không có nến nào trong cửa sổ vẫn bị loại khỏi mẫu số. Mã: `labels.silent_gap_days`, `make_label_silent`; test `tests/test_model_labels.py` (im lặng 13 so với 14 ngày, đoạn giữa, đuôi cửa sổ, token đã dương theo nhãn chính, không có nến).
- **Token đổi nhãn âm thành dương: 4/92** (train 2, validation 2): Base 3 (train 2, validation 1), Solana 1 (validation), Ethereum 0; cả 4 đều nhóm B, 0 nhóm A. Tỷ lệ dương: A + B 27,2% thành 31,5%; train 29,2% thành 32,3% (19 thành 21/65); validation 22,2% thành 29,6% (6 thành 8/27); Base 23,8% thành 38,1%. Tất cả vẫn trong khoảng 5–50% của cổng. Số âm im lặng ≥ 7 ngày: 18; ≥ 21 ngày: 3 (rà soát F1 ghi 9 và 3; khác biệt ở cách đếm: ở đây tính đoạn liên tiếp dài nhất trong 30 ngày kể cả đuôi cửa sổ). Danh sách 4 token: `data/processed/model/label_silent14_flips.csv` (chain, token, pool, split, group, độ dài đoạn im lặng 19–28 ngày, giá nến cuối so với giá cutoff, số nến, mức giảm thấp nhất), để đưa vào mẫu kiểm tay.
- **PR-AUC validation khi CHẤM bằng nhãn biến thể** (27 token, 8 ca dương, nền 0,30; mô hình vẫn fit trên nhãn chính; CI bootstrap 95%; trong ngoặc là PR-AUC khi chấm bằng nhãn chính):

| Cách | PR-AUC (nhãn biến thể) | (nhãn chính) |
|---|---|---|
| Baseline cờ | 0,37 (0,16–0,64) | 0,37 |
| `vp_ret_total` liên tục | 0,66 (0,36–0,90) | 0,75 |
| Rule bản 1 | 0,25 (0,13–0,47) | 0,19 |
| Rule bản 2 | 0,48 (0,19–0,78) | 0,52 |
| Logistic regression | 0,76 (0,46–0,98) | 0,80 |
| Gradient boosting (TB 20 seed) | 0,63 (0,31–0,89) | 0,69 |

- **Fit lại trên nhãn biến thể của train** (21 ca dương; ngưỡng/CV không chạy lại): LR PR-AUC validation 0,80 khi chấm bằng nhãn biến thể (0,88 khi chấm bằng nhãn chính; phân tích phụ, không phải kết quả chính); GB 0,73 (nhãn biến thể).
- **Nhận xét:** thứ tự các cách không đổi (giá liên tục và LR cao nhất, rule v1 thấp nhất), thay đổi nằm trong nhiễu; chưa thấy thứ tự đổi khi token im lặng bị tính dương (dựa trên 2 token validation đổi nhãn). Chỉ 4 token đổi nhãn nên chưa nói được nhiều hơn. Nhãn biến thể không phải "thao túng": token im lặng có thể chỉ là token chết tự nhiên; kiểm tay 4 token trên mới cho biết có bằng chứng hành vi hay không.
- **Lưu ý khi đọc 4 token đổi nhãn (review vòng 2, V6):** không đổi định nghĩa nhãn; cả 4 đưa vào danh sách kiểm tay. (1) Base train `0x28e074…` và Solana validation `DPfa2B…` đã gần như không giao dịch ngay tại cutoff (volume ngày cutoff khoảng 1 USD; token Solana đã giảm hơn 99,99% trước cutoff, im lặng 19 ngày giữa cửa sổ rồi có giao dịch lại): nhãn biến thể lẫn "đã ngừng trước cutoff" với "ngừng sau cutoff". (2) Base train `0xc36a42…` có nến ngày thứ 3 giá đóng cửa gấp 111.992 lần giá cutoff rồi im 27 ngày: **nghi nến lỗi**, kiểm tay trước tiên (token này điểm bản 2 = 100). (3) Base validation `0x4e7b8e…` volume khoảng 140.000 USD/ngày tới cutoff rồi tắt hẳn sau 2–3 ngày: ngừng sau cutoff.
