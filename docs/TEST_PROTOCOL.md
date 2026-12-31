# Quy trình chạy tập test (chốt TRƯỚC khi chạy)

> Viết 2026-12-10 [claude], trước khi có bất kỳ nhãn test nào được tính. Sinh viên đồng ý làm 4 bước chuẩn bị ngày 10/12.
> File này bị đóng băng bằng SHA-256 trong `data/processed/test_run/freeze.json`. Sửa file sau khi đóng băng làm `--run` từ chối.
> **Sửa 2026-12-10 khuya [claude], sinh viên đồng ý, TRƯỚC khi `--run` và trước khi tính bất kỳ nhãn test nào:** nguồn nến gán nhãn thêm nến ngày đợt 2 (Mục 2, dòng "Nguồn nến nhãn"). Lý do: nến đợt 1 dừng ở 2026-11-11 nên 34/93 token test bị cụt cửa sổ nhãn (ngắn nhất 19/30 ngày), trái PLAN 5.3 (cửa sổ nhãn test tới 2026-11-22). Chỉ đếm theo ngày để phát hiện, không xem giá hay nhãn. Không đổi tham số nào; `--check` chạy lại và đóng băng lại sau khi sửa.
> Script: `scripts/run_test_once.py`. Nguồn quy tắc: AGENTS.md Mục 10 ("test chạy một lần cuối"), PLAN Mục 5.3 và Mục 7 (cổng 13/12).

## 1. Vì sao chỉ chạy một lần

- **Như trẻ 5 tuổi:** đề thi thật chỉ được làm một lần. Xem đáp án rồi làm lại thì điểm lần hai không còn nói gì về sức học.
- **Học thuật:** tập test là ước lượng không chệch (unbiased) của hiệu năng trên dữ liệu tương lai, nhưng chỉ khi không có lựa chọn nào dựa vào nó. Nếu chỉnh tham số theo kết quả test rồi chạy lại, test đã bị dùng như validation và con số bị lạc quan (test-set overfitting / data snooping).
- **Đời thường:** thợ may đo vải trên người mẫu thử (train/validation). Đến buổi trình diễn (test) thì không được sửa áo nữa.

## 2. Dữ liệu

| Mục | Giá trị chốt |
|---|---|
| Token chấm | A/B có cutoff trong [2026-09-30, 2026-10-23] (`configs/split.yaml`). Có 93 token: Solana 51, Ethereum 37, Base 5. Nhóm C không chấm ở đây (RQ4 đã đo riêng). |
| Feature | `scripts/build_features.py --test-prep`, cùng code và cùng `thresholds.yaml` với train/validation; chỉ dữ liệu ≤ cutoff. Kết quả ở `data/processed/test_run/features_test/features.csv`. |
| Wash / LPI | `run_wash_trading.py --test-prep`, `run_lpi.py --test-prep`, chạy 10/12, ghi vào `data/interim/indicators_test/`. Chỉ dữ liệu ≤ cutoff. |
| Nhãn chính | Dương nếu trong (cutoff, cutoff + 30 ngày] có rug pull `confirmed` **hoặc** giá đóng cửa thấp nhất giảm ≥ 80% so với giá tại cutoff (PLAN 5.2). Rug của token test do script tính **sau khi khoá**, cùng hàm `rugpull.rug_pull_in_window` với train/validation. |
| Nguồn nến nhãn | Nến ngày đợt 1 (`data/interim/task2/screening/*/ohlcv_day.csv`, tới 2026-11-11) gộp nến ngày đợt 2 (`data/interim/ohlcv_sample/round2/ohlcv.csv`, 2026-11-12 → 2026-11-22, cùng nguồn GeckoTerminal). Trùng (pool, ngày) thì giữ đợt 1, nên nhãn train/validation không đổi. Dùng chung cho nhãn sụp giá, rule rug pull và nhãn biến thể. `--check` từ chối đóng băng nếu token test cần đợt 2 mà `coverage.json` của đợt 2 báo lỗi hoặc không phủ hết cửa sổ. Ngày không có nến: nguồn không tách được "không có swap" với "nguồn thiếu"; không tự gán volume 0. |
| Nhãn biến thể | `label_silent14`: nhãn chính, hoặc có ≥ 14 ngày liền không có nến. Chỉ để đo độ nhạy, không phải target. |
| Token không nhãn | Không có nến nào trong cửa sổ nhãn thì loại khỏi mẫu số, báo số lượng. |

## 3. Mô hình được chấm (không đổi gì so với validation)

Mọi siêu tham số, danh sách feature, tiền xử lý, 20 seed GB, lưới ngưỡng và cách chọn ngưỡng giữ đúng như `configs/thresholds.yaml` lúc đóng băng.

| Bản | Học trên | Vai trò |
|---|---|---|
| **Chính** | train + validation (168 token có nhãn, 48 ca dương) | Số báo cáo chính. Sau khi chọn mô hình trên validation, học lại trên toàn bộ dữ liệu trước test với **cùng quy trình**: đây là cách làm chuẩn, và dùng dữ liệu gần thời điểm test hơn. |
| Phụ | chỉ train (120 token, 37 ca dương) | Độ nhạy: đúng mô hình đã đánh giá trên validation. |

Ngưỡng được học lại trên tập "học" của từng bản, bằng đúng thủ tục cũ:
- LR/GB: ngưỡng tối đa F1 trên dự đoán out-of-fold, CV 3 khối theo cutoff.
- Rule v1: `high_cut` chọn trên tập học.
- Rule v2: chọn cờ, hệ số và mức trên tập học.

Tập test không được dùng để chọn bất cứ thứ gì.

`--check` đã chạy thử bản "chỉ train" với validation đóng vai test. PR-AUC của cả 6 phương pháp và ngưỡng LR/GB khớp chính xác `data/processed/model/metrics.json`, tức code test dùng đúng quy trình đã đánh giá.

## 4. Phương pháp và chỉ số báo cáo

Phương pháp:
- Baseline ngây thơ "giá tăng > 100%".
- `ret_continuous`: dùng chính mức tăng giá làm điểm.
- Rule v1, rule v2 (scorecard).
- Logistic regression (LR), gradient boosting (GB).

Chỉ số cho mỗi phương pháp:
- PR-AUC kèm CI bootstrap 95% (1.000 lần, seed cố định).
- precision@5 và @10.
- Recall và precision tại ngưỡng, confusion matrix.
- Brier (LR/GB), số token theo mức rủi ro.

So sánh cặp (bootstrap chung): hiệu PR-AUC của từng phương pháp với `ret_continuous` và với baseline ngây thơ.

Báo thêm:
- Riêng nhóm B.
- Theo chuỗi (chỉ mô tả).
- Theo nhãn biến thể.
- Ablation theo nhóm feature (RQ3) trên bản chính.
- Số báo động sai của baseline ngây thơ (RQ4).

**Cách đọc kết quả (chốt trước):**
- "X tốt hơn `ret_continuous`" chỉ được viết khi CI 95% của hiệu PR-AUC nằm hẳn trên 0. Nếu CI chứa 0, viết "chưa phân biệt được với baseline lợi suất".
- Không kết luận theo từng chuỗi (n quá nhỏ, nhất là Base 5 token).
- Ngôn ngữ dùng "rủi ro / dấu hiệu", không viết "lừa đảo".
- Kết quả xấu vẫn báo đúng như thế.

## 5. Cổng 13/12 (PLAN Mục 7)

Tiêu chí: test có ≥ 10 ca dương. Script in số ca dương trước khi tính chỉ số.
- **Đạt:** báo cáo đủ chỉ số.
- **Không đạt:** vẫn ghi kết quả, nhưng chỉ báo khoảng tin cậy và số ca thật, không kết luận theo từng chuỗi.

Cả hai nhánh đều không được chạy lại.

## 6. Quy tắc chạy một lần

1. `--check` (không đọc nhãn test) đạt thì ghi `freeze.json`.
2. Commit `TEST_PROTOCOL.md`, `run_test_once.py` và `freeze.json` (sinh viên yêu cầu thì mới commit).
3. Sinh viên duyệt, rồi chạy `--run`.
4. `--run` từ chối trong các trường hợp sau:
   - chưa có `freeze.json`;
   - bất kỳ file đóng băng nào đổi (code, config, feature, nguồn nhãn, file này);
   - `LOCK.json` đã tồn tại.

   `LOCK.json` được tạo nguyên tử (atomic) **trước** khi đọc nhãn test.
5. **Lần chạy thứ hai bị từ chối.** Có 3 trường hợp:
   - **Lần đầu xong** (`status: completed`): từ chối vĩnh viễn.
   - **Lần đầu dừng giữa chừng vì lỗi code** (`status: started`, chưa có `results/`):
     - Chỉ được chạy lại bằng `--after-crash "<lý do>"`. Lý do được ghi vào `LOCK.json` và `docs/LOG.md`.
     - Chỉ được sửa lỗi làm script dừng, không đổi tham số.
     - Nếu phải sửa file đã đóng băng thì phải chạy lại `--check`. Lúc đó cần xoá `LOCK.json` bằng tay, và việc này phải ghi rõ trong LOG và báo cáo.
   - **Phát hiện lỗi sau khi đã thấy kết quả:**
     - Kết quả lần đầu vẫn là kết quả chính.
     - Nếu sửa và chạy lại, báo cáo phải đưa **cả hai** con số và nói rõ lần hai chạy sau khi đã xem test.
6. Khoá chỉ là cơ chế trung thực, không phải bảo mật: người dùng máy vẫn xoá được file. Bằng chứng thật là commit git trước khi chạy, kèm SHA-256 trong `results/run.json`.

## 7. Đầu ra

`data/processed/test_run/`:
- `check.json`: độ phủ feature test, số nến trong cửa sổ nhãn (chỉ đếm), độ phủ đợt 2 (`round2_coverage`), kết quả chạy thử.
- `freeze.json`, `LOCK.json`.
- `results/`:
  - `metrics.json`: cổng, bản chính, bản phụ.
  - `predictions.csv`: mỗi token gồm điểm, mức, lý do của rule v1/v2, xác suất LR/GB.
  - `ablation.csv`, `run.json`.
