# Kết quả tổng hợp

Thư mục này là ảnh chụp các kết quả tổng hợp của đồ án, để người đọc đối chiếu số trong báo cáo mà không cần dữ liệu thô. Mọi số là dấu hiệu rủi ro hoặc kết cục về giá, không phải kết luận gian lận.

- `test/`: lần chạy test duy nhất, theo quy trình đóng băng trong [TEST_PROTOCOL.md](../docs/TEST_PROTOCOL.md). Diễn giải: [TEST_RESULTS.md](../docs/TEST_RESULTS.md).
- `model/`: lần chạy train → validation ngày 10/12/2026. Diễn giải: [MODEL.md](../docs/MODEL.md).
- `indicators/`: bảng tóm tắt và độ nhạy của wash trading và LPI. Tiền tố `dev` là tập phát triển (train + validation), `test` là tập test.
- `validation/`: trạng thái kiểm tra thủ công (chưa hoàn tất).

## Đọc nhanh AP của sáu phương pháp

Chạy từ thư mục gốc repo:

```bash
python3 -c "import json; m=json.load(open('results/test/metrics.json'))['primary_fit_train_validation']['methods']; [print(f'{k:15s} {v[\"pr_auc\"]:.3f}') for k,v in m.items()]"
```

Kết quả:

```text
naive           0.324
ret_continuous  0.478
rule_v1         0.171
lr              0.680
gb              0.550
rule_v2         0.304
```

AP (average precision) nằm ở khoá `pr_auc`. `naive` là luật giá tăng trên 100%, `ret_continuous` là xếp hạng theo lợi suất, `rule_v1` và `rule_v2` là hai bảng điểm, `lr` là logistic regression, `gb` là gradient boosting. Tập test có 92 token có nhãn, trong đó 12 ca sụp giá, nên khoảng tin cậy rộng: đọc kèm `ci95` và mục `paired_pr_auc_vs_ret_continuous`. Trong `model/metrics.json`, sáu phương pháp nằm ở hai chỗ: `methods` (bảng điểm đầu tiên có khoá `rule`) và `rule_score_v2.metrics_validation`.

## Danh sách file

Cột "File gốc" là đường dẫn trong pipeline. Ngày tính theo giờ Việt Nam; dấu thời gian trong JSON là UTC, nên lần chạy test ngày 01/01/2027 hiện là 31/12/2026 trong file.

| File | Nội dung | File gốc | Ngày tạo | SHA-256 file gốc | SHA-256 bản công khai |
|---|---|---|---|---|---|
| `test/LOCK.json` | Khoá một lần: giờ bắt đầu, giờ xong, danh sách lần thử lại (rỗng) | `data/processed/test_run/LOCK.json` | 01/01/2027 | `818474f5a8d66d71633c7572f434196aa61d282adb58636140049fa63d8ea7a5` | như bản gốc |
| `test/freeze.json` | SHA-256 của quy trình, mã, cấu hình và dữ liệu vào tại lúc đóng băng, trước khi chạy test | `data/processed/test_run/freeze.json` | 10/12/2026 | `4fdd235b365f502d1ae2f37a1802673bd81c8d782d50e51402794d9d13b03832` | như bản gốc |
| `test/check.json` | Kiểm tra trước khi chạy: số token test, độ phủ feature và nến, chạy thử trên validation khớp số đã lưu | `data/processed/test_run/check.json` | 10/12/2026 | `86a8129591e279f9fc41091d973eb3665273d09ac58839c5027d01c4b1143973` | như bản gốc |
| `test/metrics.json` | Kết quả test: chỉ số chính, chỉ số phụ, khoảng tin cậy, so sánh cặp | `data/processed/test_run/results/metrics.json` | 01/01/2027 | `dd44ee391a3cc5b55ff82a755d06c740eeb7e2c42d256b573e2ea6f2cde1ee5f` | như bản gốc |
| `test/ablation.csv` | Bỏ từng nhóm feature, đo lại trên test | `data/processed/test_run/results/ablation.csv` | 01/01/2027 | `a52341a7b2c64ba472ffd8cb315a68354c7ff42207675c79ee183530a6e39f8a` | như bản gốc |
| `test/run.json` | Hash đầu vào và phiên bản thư viện của lần chạy test | `data/processed/test_run/results/run.json` | 01/01/2027 | `86a00eabc15597d4545550dcdde250ff21adaa7a11112703e37c276599eb21f9` | như bản gốc |
| `model/metrics.json` | Kết quả fit trên train, đo trên validation | `data/processed/model/metrics.json` | 10/12/2026 | `e91f66fea9b42199b9d83aa239ee0d614da9bbcc178b0301338226bef473a6a5` | như bản gốc |
| `model/ablation.csv` | Bỏ từng nhóm feature, đo lại trên validation | `data/processed/model/ablation.csv` | 10/12/2026 | `b81a77a2645584613a31fc20b623a717c7cc116223603ec9d501f6f2b5686392` | như bản gốc |
| `model/run.json` | Hash đầu vào, seed, cấu hình mô hình và bảng điểm | `data/processed/model/run.json` | 10/12/2026 | `6ffcea35c121c472dbcc542ec3182f67ce76c6b64e9b53e8efa2275bb3e45c4a` | như bản gốc |
| `indicators/dev_wash_trading_summary_by_chain.csv` | Wash trading theo chuỗi, tập phát triển | `data/interim/indicators/wash_trading/summary_by_chain.csv` | 06/12/2026 | `4f7ce692491d28af40b4dd2b26c2be3085999da30e772893edd58ac901940bac` | như bản gốc |
| `indicators/dev_wash_trading_sensitivity.csv` | Độ nhạy ngưỡng wash trading, tập phát triển | `data/interim/indicators/wash_trading/sensitivity.csv` | 06/12/2026 | `d8d1dfda99bb5050c04c97b8f9ff1c2bb521092f92b9d5771473542c13cf649b` | như bản gốc |
| `indicators/dev_wash_trading_recurrence.csv` | Số ngày có tín hiệu wash trading theo tuần, tập phát triển | `data/interim/indicators/wash_trading/recurrence.csv` | 06/12/2026 | `f56f46d05c2c474c4e53568c42346abd76358a73e9c48fce0d1da7bb527d3887` | như bản gốc |
| `indicators/dev_lpi_summary_by_group.csv` | LPI theo chuỗi, tập và nhóm mẫu, tập phát triển | `data/interim/indicators/lpi/summary_by_group.csv` | 06/12/2026 | `7999944137802d346b779a0b647c13b7c8043b576b58a28c9d3c5f0f706f8ac5` | như bản gốc |
| `indicators/dev_lpi_sensitivity.csv` | Độ nhạy ngưỡng LPI, tập phát triển | `data/interim/indicators/lpi/sensitivity.csv` | 06/12/2026 | `ae4e50a8341546ba4c491afcfcffb4d328ea02c9d0007893ff39ca863efe875b` | như bản gốc |
| `indicators/test_wash_trading_summary_by_chain.csv` | Wash trading theo chuỗi, tập test | `data/interim/indicators_test/wash_trading/summary_by_chain.csv` | 10/12/2026 | `ce0164e07f63321a9caee93beeac819f12253daa98ed70010a70d743d62a4e23` | như bản gốc |
| `indicators/test_wash_trading_sensitivity.csv` | Độ nhạy ngưỡng wash trading, tập test | `data/interim/indicators_test/wash_trading/sensitivity.csv` | 10/12/2026 | `24fb9507999c8aebc01a18156d5f68289071fb280fc1c3ac4a2c68fd96eafba8` | như bản gốc |
| `indicators/test_wash_trading_recurrence.csv` | Số ngày có tín hiệu wash trading theo tuần, tập test | `data/interim/indicators_test/wash_trading/recurrence.csv` | 10/12/2026 | `dc8e1f8b9e1c9b12502a71e86f6f5fc9154ae5eb5ef8ce222c5e45612496e6a0` | như bản gốc |
| `indicators/test_lpi_summary_by_group.csv` | LPI theo chuỗi, tập và nhóm mẫu, tập test | `data/interim/indicators_test/lpi/summary_by_group.csv` | 10/12/2026 | `ebeb6a59c609e8d7a1b1d012ec6561f16c2b10b20a1ba4032de066b637dedfcc` | như bản gốc |
| `indicators/test_lpi_sensitivity.csv` | Độ nhạy ngưỡng LPI, tập test | `data/interim/indicators_test/lpi/sensitivity.csv` | 10/12/2026 | `54ebc81fa48cbfa81023ea54de7ea1073f1e9ba185a63de9ce7a519382f79ba3` | như bản gốc |

## Chỗ khác bản gốc

Không có. Mọi file trong thư mục này được chép nguyên từng byte, nên SHA-256 khớp cột "file gốc" và khớp bảng trong [docs/TEST_RESULTS.md](../docs/TEST_RESULTS.md). Không file nào chứa địa chỉ token, pool hay ví.

Vì giữ nguyên văn, có hai chi tiết đến từ lúc chạy: trường `user` trong `test/LOCK.json` là tên tài khoản hệ điều hành của máy chạy (không phải tên người), và ba chuỗi ghi chú trong `test/metrics.json` nhắc "PLAN Mục 7", là tài liệu kế hoạch làm việc không kèm trong repo.

## Lưu ý khi đọc

- `test/freeze.json` ghi hash của 23 tệp lúc đóng băng. 14 tệp trong đó là mã, cấu hình và giao thức có trong repo này và được giữ nguyên từng byte, nên hash khớp. 9 tệp còn lại là dữ liệu không nằm trong repo.
- `event_makers` có hai cách đếm. `summary_by_chain` đếm số địa chỉ khác nhau, còn `sensitivity` đếm số cặp pool và địa chỉ. Vì vậy tập phát triển có 49 ở bảng này và 50 ở bảng kia.
- `dev_lpi_summary_by_group.csv` có cả nhóm tham chiếu C. Bảng wash trading của tập phát triển chỉ gồm nhóm A và B.

## Những gì không công khai

Các file theo từng token không có ở đây: dự đoán và điểm (`predictions.csv`, `group_c_scores.csv`), nhãn (`labels.csv`, `label_silent14_flips.csv`), feature (`features.csv`), cờ và sự kiện (`rule_v2_flags.csv`, `events.csv`, `flagged_days.csv`, `tokens.csv`, `summary_by_token.csv`). Metadata của lần chạy indicator (`run.json`, `run_meta.json`) cũng không có vì liệt kê địa chỉ pool.

Lý do là đạo đức nghiên cứu. Báo cáo chỉ nêu số tổng hợp và không nêu token nào, vì giao dịch hai chiều cũng có thể đến từ market maker hoặc arbitrage. Gắn điểm rủi ro với một địa chỉ cụ thể có thể gây hại khi chưa có bằng chứng hành vi đã được người kiểm tra.
