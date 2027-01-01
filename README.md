# Phát hiện dấu hiệu thao túng meme coin

**Wash trading, liquidity-pool price inflation (LPI) và tiền dấu hiệu sụp giá trên Base, Ethereum và Solana**

Đồ án môn NT547 (Blockchain), Trường Đại học Công nghệ Thông tin, ĐHQG-HCM (UIT).

| Thành viên | MSSV |
|---|---|
| Hồ Lê Anh Trường | 24521892 |
| Nguyễn Xuân Trung | 24521888 |
| Đào Xuân Trung | 24521875 |

**Báo cáo:** [report/paper.pdf](report/paper.pdf) (tiếng Anh, 11 trang), *Early Trading Signals and Price Collapses in New Token Pools: Replicating Meme Coin Manipulation Indicators on Base, Ethereum, and Solana*.

**Kết quả ngắn gọn**

- Trong tuần giao dịch đầu, dấu hiệu nhất quán với thao túng hiếm gặp: 10/264 token mới có ngày wash trading đạt kiểm tra swap, không có ngày LPI nào đạt.
- Chỉ 1/60 ca sụp giá quan sát được có tín hiệu wash trading đi trước.
- Trên tập test (92 token, 12 ca sụp giá), Logistic Regression có average precision (AP) 0,680, so với 0,478 khi chỉ xếp hạng theo lợi suất quá khứ. Khoảng tin cậy của hiệu còn chứa 0, nên **chưa kết luận được mô hình tốt hơn**.
- Dự báo đúng sụp giá không đồng nghĩa với phát hiện đúng thao túng.

**Muốn kiểm tra nhanh?** Đến [Mục 8](#8-cài-đặt-môi-trường) để cài đặt, rồi [Mục 10](#10-kiểm-chứng-kết-quả-không-cần-thu-dữ-liệu). Không cần API key hay dữ liệu thô.

## Mục lục

1. [Bài toán và động lực](#1-bài-toán-và-động-lực)
2. [Câu hỏi nghiên cứu](#2-câu-hỏi-nghiên-cứu)
3. [Kiến trúc](#3-kiến-trúc)
4. [Cấu trúc repo](#4-cấu-trúc-repo)
5. [Dataset và quy trình thu thập](#5-dataset-và-quy-trình-thu-thập)
6. [Phát hiện wash trading và LPI](#6-phát-hiện-wash-trading-và-lpi)
7. [Feature engineering và mô hình](#7-feature-engineering-và-mô-hình)
8. [Cài đặt môi trường](#8-cài-đặt-môi-trường)
9. [Chạy từng bước pipeline](#9-chạy-từng-bước-pipeline)
10. [Kiểm chứng kết quả không cần thu dữ liệu](#10-kiểm-chứng-kết-quả-không-cần-thu-dữ-liệu)
11. [Kết quả chính](#11-kết-quả-chính)
12. [Kiểm tra thủ công](#12-kiểm-tra-thủ-công)
13. [Hạn chế và hướng phát triển](#13-hạn-chế-và-hướng-phát-triển)
14. [Đạo đức và việc dùng AI](#14-đạo-đức-và-việc-dùng-ai)
15. [Tài liệu tham khảo](#15-tài-liệu-tham-khảo)
16. [Lời cảm ơn](#16-lời-cảm-ơn)

## 1. Bài toán và động lực

Meme coin lấy giá trị từ sự chú ý của cộng đồng, nên người tạo và người nắm giữ sớm có động cơ tạo ra vẻ ngoài của nhu cầu. Mongardini và Mei (USENIX Security 2026) báo cáo rằng 62,9% token tăng giá mạnh về sau bị pump-and-dump hoặc rug pull đã từng có wash trading hoặc LPI. Con số này được tính khi **đã biết** kết cục. Người cần cảnh báo sớm thì phải quyết định khi chưa biết token nào sẽ tăng hay giảm.

Đồ án đặt câu hỏi theo chiều đó: nếu chỉ thấy dữ liệu tới hết ngày giao dịch thứ 7 của một pool mới, ta nói được gì về 30 ngày tiếp theo?

Hai loại bằng chứng được tách riêng trong toàn bộ đồ án:

- **Giá tăng hay giảm mạnh không tự chứng minh thao túng.** Trong pool có 100 token và 0,01 ETH, chỉ cần mua 50 token (tốn 0,01 ETH, bỏ qua phí) là giá niêm yết tăng 300%.
- **Dấu hiệu thao túng phải dựa trên hành vi giao dịch**: địa chỉ nào mua, bán bao nhiêu, trong ngày nào.

## 2. Câu hỏi nghiên cứu

| | Câu hỏi | Trả lời ngắn |
|---|---|---|
| **RQ1** Tái lập | Bao nhiêu ngày bị bộ lọc nến ngày gắn cờ wash trading và LPI được dữ liệu swap xác nhận, và so với nghiên cứu gốc thì thế nào? | Wash trading: 11/19 ngày xác minh được. LPI: 0/29 ngày. |
| **RQ2** Tiền dấu hiệu | Quan sát tại cutoff xếp hạng các token sụp giá trong 30 ngày tốt đến đâu, và còn bao nhiêu thời gian từ cutoff tới lúc sụp giá? | Có xếp hạng được, nhưng chưa chứng minh được mô hình hơn lợi suất quá khứ. 9/12 ca được ghi nhận trong 6 ngày sau cutoff. |
| **RQ3** Nhóm feature | Nhóm nào trong năm nhóm feature đóng góp vào việc xếp hạng? | Chỉ khi bỏ nhóm holder ở Gradient Boosting thì AP giảm với khoảng tin cậy không chứa 0. Bằng chứng còn yếu. |
| **RQ4** Báo động nhầm | Cảnh báo dựa trên giá trỏ vào token không có sụp giá quan sát được thường xuyên đến mức nào? | 11/19 cảnh báo của quy tắc "tăng trên 100%". |

## 3. Kiến trúc

```mermaid
flowchart TD
    A["Phát hiện pool mới<br/>log tạo pool, migration pump.fun"] --> B["Sàng lọc ngẫu nhiên có seed<br/>tuổi hợp đồng, số ngày giao dịch, volume"]
    B --> C["Nến ngày và cutoff<br/>đóng cửa ngày giao dịch thứ 7"]
    C --> D["Thu swap, holder, thanh khoản, creator<br/>chỉ dữ liệu tới cutoff"]
    C --> E["Screen trên nến ngày"]
    D --> F["Swap check"]
    E --> F
    F --> G["Chỉ báo wash trading và LPI"]
    D --> H["Feature 5 nhóm"]
    G --> H
    C --> I["Nhãn collapse<br/>30 ngày sau cutoff"]
    H --> J["Sáu phương pháp<br/>2 baseline giá, 2 risk score, LR, GB"]
    I --> K["Đánh giá theo thời gian<br/>train, validation, test chạy một lần"]
    J --> K
    G --> L["Kiểm tra thủ công<br/>73 ca phân tầng"]
    K --> L
```

Các ca kiểm tra thủ công lấy từ train và validation, không lấy từ tập test.

## 4. Cấu trúc repo

| Đường dẫn | Nội dung |
|---|---|
| [`configs/`](configs/) | Chuỗi và nguồn dữ liệu, ngưỡng chỉ báo, mốc chia thời gian |
| [`src/memecoin/`](src/memecoin/) | Mã nguồn: thu dữ liệu, công thức AMM, chỉ báo, feature, mô hình |
| [`scripts/`](scripts/) | Lệnh chạy từng bước |
| [`tests/`](tests/) | Unit test, gồm kiểm tra rò rỉ tương lai (data leakage) |
| [`notebooks/`](notebooks/) | Notebook kiểm tra chất lượng thu thập |
| [`data/`](data/README.md) | Mô tả thư mục dữ liệu sinh ra khi chạy pipeline |
| [`results/`](results/README.md) | Kết quả tổng hợp để đối chiếu |
| [`validation/`](validation/) | Tài liệu kiểm tra thủ công |
| [`docs/`](docs/) | Tài liệu phương pháp và dữ liệu |
| [`report/`](report/) | Báo cáo PDF, mã nguồn Typst, danh mục tham khảo |

## 5. Dataset và quy trình thu thập

Mẫu gồm **311 token**: 264 token mới và 47 token tham chiếu.

| Nhóm | Số token | Vai trò |
|---|---:|---|
| A | 44 | Token mới có giá tại cutoff ít nhất gấp đôi giá đóng cửa của ngày giao dịch đủ đầu tiên |
| B | 220 | Token mới đủ điều kiện, lấy theo thứ tự ngẫu nhiên, không xét mức tăng giá |
| C | 47 | Meme coin lâu đời theo phân loại của CoinGecko; chỉ dùng để xem báo động nhầm, không dùng để huấn luyện |

264 token mới gồm 31 token trên Base, 78 trên Ethereum và 155 trên Solana.

**Các bước chọn mẫu**

1. Lấy pool từ bản ghi tạo pool thay vì từ danh sách token còn giao dịch, để giảm thiên lệch sống sót (survivorship bias).
2. Xáo ứng viên bằng seed cố định và sàng lọc theo thứ tự đó. Hợp đồng không quá 7 ngày tuổi khi pool được tạo (Ethereum, Base) hoặc token migrate từ pump.fun (Solana).
3. Đặt **cutoff** là lúc đóng cửa ngày giao dịch thứ 7. Yêu cầu volume trung bình ít nhất 1.000 USD/ngày trong 7 ngày lịch tới cutoff.
4. Gán nhãn **collapse** nếu có giá đóng cửa giảm ít nhất 80% so với giá tại cutoff trong 30 ngày sau đó.

**Chia theo thời gian (năm 2026, UTC)**, có khoảng đệm 30 ngày giữa các tập để cửa sổ nhãn không chồng lấn:

| Tập | Cutoff | Token | Có nhãn | Collapse |
|---|---|---:|---:|---:|
| Train | 09/06–13/07 | 123 | 120 | 37 |
| Validation | 13/08–30/08 | 48 | 48 | 11 |
| Test | 30/09–23/10 | 93 | 92 | 12 |

**Nguồn dữ liệu (chỉ đọc dữ liệu công khai)**

| Nguồn | Dùng cho |
|---|---|
| dRPC, Blockscout | Log tạo pool, swap, chuyển token, thanh khoản và creator trên Ethereum, Base |
| Helius, Solana Tracker | Migration, giao dịch và lịch sử số dư trên Solana |
| GeckoTerminal, CoinGecko | Nến giá và volume; danh mục meme coin cho nhóm C |

Chi tiết: [docs/DATA_CARD.md](docs/DATA_CARD.md). Lược đồ bảng: [docs/schema.sql](docs/schema.sql).

## 6. Phát hiện wash trading và LPI

Mỗi chỉ báo có hai bước. **Screen** đọc nến ngày để tìm ngày đáng nghi. **Swap check** đọc từng giao dịch của ngày đó để xác nhận hoặc bác bỏ. Chỉ ngày qua cả hai bước mới là tín hiệu đã xác minh.

| Chỉ báo | Screen | Swap check |
|---|---|---|
| Wash trading | Volume tăng trên 500% so với hôm trước và giá thay đổi dưới 5% | Đạt ít nhất một tiêu chí: (1) một địa chỉ mua và bán gần bằng nhau, lệch tối đa 2%; (2) ít nhất 99% volume ngày đến từ các địa chỉ vừa mua vừa bán; (3) cùng một địa chỉ lặp lại ở mọi ngày bị gắn cờ xác minh được, khi có từ hai ngày trở lên |
| LPI | Giá tăng trên 100%, đồng thời volume tăng tối đa 20% hoặc dưới 1.000 USD | Lệnh mua chiếm ít nhất 90% volume **và** có tối đa 10 địa chỉ giao dịch |

Ngưỡng nằm trong [configs/thresholds.yaml](configs/thresholds.yaml). Định nghĩa đầy đủ và các điểm khác với nghiên cứu gốc: [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## 7. Feature engineering và mô hình

Có 42 feature ứng viên, mọi feature chỉ dùng dữ liệu tới cutoff. Một feature luôn bằng 0 trên train và validation nên bị loại, còn 41.

| Nhóm | Số feature | Ví dụ |
|---|---:|---|
| Giá và volume | 12 | Lợi suất, mức sụt từ đỉnh, biến động, số ngày bị screen gắn cờ |
| Hoạt động giao dịch | 10 | Mức tập trung volume theo địa chỉ, giao dịch hai chiều |
| Tập trung sở hữu (holder) | 8 | Tỷ lệ cung của các holder lớn nhất |
| Thanh khoản | 4 | Volume trên thanh khoản, tác động giá của lệnh mua 100 USD |
| Hành vi creator | 8 | Lịch sử tạo token, chuyển và bán token |

Sáu phương pháp được so sánh:

1. **Doubling rule:** cảnh báo khi giá tăng trên 100%.
2. **Return ranking:** xếp hạng theo chính lợi suất quá khứ.
3. **Weighted rules:** điểm 0–100 từ 11 cờ có trọng số cố định.
4. **Scorecard:** điểm 0–100 có trọng số học từ dữ liệu trước test.
5. **Logistic Regression (LR).**
6. **Gradient Boosting (GB).**

Chi tiết: [docs/FEATURES.md](docs/FEATURES.md), [docs/MODEL.md](docs/MODEL.md).

## 8. Cài đặt môi trường

Cần Python 3.11 và [`uv`](https://docs.astral.sh/uv/). Chạy mọi lệnh từ thư mục gốc của repo.

```bash
git clone https://github.com/UIT24521892/NT547_memecoin-.git
cd NT547_memecoin-
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

Các lệnh trong tài liệu này viết cho macOS và Linux. Trên Windows, thay `.venv/bin/python` bằng `.venv\Scripts\python`.

**API key chỉ cần khi thu lại dữ liệu.** Sao chép [`.env.example`](.env.example) thành `.env` rồi điền key vào `.env`. Tệp `.env` đã được Git bỏ qua.

```bash
cp .env.example .env
```

| Biến | Dùng cho |
|---|---|
| `BLOCKSCOUT_API_KEY` | Log và lịch sử ví Ethereum, Base |
| `DRPC_API_KEY` | Log tạo pool trên Base; đối chiếu số dư Ethereum, Base |
| `HELIUS_API_KEY` | Giao dịch, holder, creator Solana |
| `SOLANATRACKER_API_KEY` | Nguồn bổ sung cho holder Solana |
| `COINGECKO_DEMO_API_KEY` | Thu nến nhanh hơn; không có key vẫn dùng được GeckoTerminal công khai |

## 9. Chạy từng bước pipeline

> **Đọc trước khi chạy.**
>
> - Thu lại toàn bộ dữ liệu cần API key, nhiều GB ổ đĩa và nhiều ngày. Để kiểm chứng kết quả đã công bố, dùng [Mục 10](#10-kiểm-chứng-kết-quả-không-cần-thu-dữ-liệu).
> - Dịch vụ nến chỉ giữ khoảng 180 ngày lịch sử. Vì vậy lần thu mới có thể không lấy lại được giai đoạn đầu của mẫu, và số liệu có thể khác báo cáo.
> - **Test chính thức đã chạy một lần và đã khoá. Không chạy lại `run_test_once.py --run`.**

Các bước 1–5 gọi mạng và lưu phản hồi vào cache, nên chạy lại cùng lệnh sẽ tiếp tục phần còn thiếu. Bước 6 trở đi chỉ đọc dữ liệu đã thu. Thêm `--help` vào bất kỳ lệnh nào để xem đủ tuỳ chọn.

**Bước 1. Phát hiện pool mới**

```bash
.venv/bin/python scripts/collect.py discover-window --chain ethereum --output data/interim/task2/candidates/ethereum
.venv/bin/python scripts/collect.py discover-window --chain base --output data/interim/task2/candidates/base
.venv/bin/python scripts/collect.py discover-window --chain solana --output data/interim/task2/candidates/solana
```

**Bước 2. Sàng lọc và chọn mẫu**

```bash
# Nhóm A và B; lặp lại với --chain base và --chain solana
.venv/bin/python scripts/screen_sample.py --chain ethereum

# Mở rộng mẫu; --dry-run chỉ in số lượng, bỏ đi để ghi tệp. Lặp lại với base và solana
.venv/bin/python scripts/extend_sample.py --chain ethereum --dry-run

# Nhóm C
.venv/bin/python scripts/select_group_c.py --chain all
```

Trên Solana, phần mở rộng của nghiên cứu còn lấy thêm token nhóm A từ một lượt sàng lọc nối tiếp, qua tuỳ chọn `--add-a-from` của `extend_sample.py`.

**Bước 3. Thu nến của mẫu**

```bash
.venv/bin/python scripts/collect_sample_ohlcv.py --round 1 --dry-run   # chỉ xem kế hoạch
.venv/bin/python scripts/collect_sample_ohlcv.py --round 1
.venv/bin/python scripts/collect_sample_ohlcv.py --round 2
.venv/bin/python scripts/collect_sample_ohlcv.py --round 2 --merge     # gộp hai đợt
```

**Bước 4. Thu swap**

```bash
# Thử với 2 pool trước, rồi bỏ --limit-tokens; lặp lại với --chain ethereum
.venv/bin/python scripts/collect_evm_swaps.py --chain base --limit-tokens 2
.venv/bin/python scripts/collect_evm_swaps.py --chain base

# Solana: script tự dừng khi chạm --max-requests hoặc --credit-stop
.venv/bin/python scripts/collect_solana_swaps.py --splits train validation test --limit 200

# Nhóm C: thêm --group-c vào hai script trên (EVM: lặp lại với --chain ethereum)
.venv/bin/python scripts/collect_evm_swaps.py --chain base --group-c
.venv/bin/python scripts/collect_solana_swaps.py --group-c
```

**Bước 5. Thu holder, thanh khoản và creator**

```bash
# Ethereum và Base (lặp lại với --chain ethereum)
.venv/bin/python scripts/collect_evm_onchain.py --chain base --splits train,validation,test \
    --transfer-cap 50000 --sync-cap 20000 --lp-cap 20000 --top-holders 20
.venv/bin/python scripts/collect_evm_wallets.py --chain base

# Solana: đếm giao dịch trước để ước tính chi phí, rồi mới dựng số dư
.venv/bin/python scripts/collect_solana_holders.py --phase count
.venv/bin/python scripts/collect_solana_holders.py --phase build
.venv/bin/python scripts/collect_solana_creator.py
```

**Bước 6. Tính chỉ báo và kết cục trên train và validation**

```bash
.venv/bin/python scripts/run_wash_trading.py
.venv/bin/python scripts/run_lpi.py
.venv/bin/python scripts/run_wash_trading.py --group-c
.venv/bin/python scripts/run_lpi.py --group-c
.venv/bin/python scripts/run_outcome_rules.py
```

**Bước 7. Dựng feature và huấn luyện**

```bash
.venv/bin/python scripts/build_features.py
.venv/bin/python scripts/run_model.py
```

`run_model.py` học trên train và đánh giá trên validation. Script này từ chối tập test.

**Bước 8. Tập test (đã hoàn tất, chỉ để tham khảo)**

Trước lần chạy chính thức, chỉ báo và feature của tập test được chuẩn bị bằng tuỳ chọn `--test-prep` của `run_wash_trading.py`, `run_lpi.py` và `build_features.py`. Tuỳ chọn này chỉ dùng dữ liệu tới cutoff và không tính nhãn. Sau đó `run_test_once.py --check` đóng băng mã băm SHA-256 của mã nguồn, cấu hình và đầu vào, rồi `--run` chạy đúng một lần. Quy trình: [docs/TEST_PROTOCOL.md](docs/TEST_PROTOCOL.md).

[`measure_timing.py`](scripts/measure_timing.py) tính số ngày từ cutoff tới lúc sụp giá từ kết quả đã khoá. Script cần bộ dữ liệu gốc và dừng nếu tệp nào khác với bản đã đóng băng.

**Bước 9. Kiểm tra thủ công**

| Script | Việc làm |
|---|---|
| [`make_validation_sample.py`](scripts/make_validation_sample.py) | Tạo mẫu phân tầng và tệp gán nhãn mù cho từng người |
| [`make_dossiers.py`](scripts/make_dossiers.py) | Tạo hồ sơ bằng chứng trung lập cho từng ca |
| [`compute_kappa.py`](scripts/compute_kappa.py) | Tính Cohen's kappa và precision theo người gán, sau khi đủ nhãn. Cần bảng mẫu của người phân tích, chưa công khai trong lúc gán nhãn |

Mẫu và hồ sơ đã chốt. Không chạy lại hai script đầu khi việc gán nhãn đang diễn ra, vì có thể làm mất nhãn đã điền.

## 10. Kiểm chứng kết quả không cần thu dữ liệu

**1. Chạy unit test.** Test dùng dữ liệu giả lập nhỏ, không cần API key. Một số test cần dữ liệu đã thu sẽ tự bỏ qua (`skipped`).

```bash
.venv/bin/python -m pytest
```

**2. In lại bảng kết quả test** từ [results/test/metrics.json](results/test/metrics.json):

```bash
.venv/bin/python - <<'PY'
import json

ket_qua = json.load(open("results/test/metrics.json", encoding="utf-8"))["primary_fit_train_validation"]
print("Token:", ket_qua["n_eval"], "| Collapse:", ket_qua["pos_eval"])
for ten, chi_so in ket_qua["methods"].items():
    thap, cao = chi_so["ci95"]["pr_auc"]
    print(f"{ten:15s} AP = {chi_so['pr_auc']:.3f}   khoảng tin cậy 95%: [{thap:.3f}; {cao:.3f}]")
print("LR so với return ranking:", ket_qua["paired_pr_auc_vs_ret_continuous"]["lr"])
PY
```

Tên trong tệp ứng với tên trong báo cáo như sau: `naive` là doubling rule, `ret_continuous` là return ranking, `rule_v1` là weighted rules, `rule_v2` là scorecard, `lr` và `gb` là hai mô hình. Trường `pr_auc` chính là AP.

**3. Đối chiếu từng phần**

| Muốn kiểm tra | Tệp kết quả | So với |
|---|---|---|
| Xếp hạng và cảnh báo trên test (RQ2, RQ4) | [results/test/metrics.json](results/test/metrics.json) | [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md); báo cáo, Bảng 4 và 6 |
| Đóng góp của từng nhóm feature (RQ3) | [results/test/ablation.csv](results/test/ablation.csv) | Báo cáo, Bảng 5 |
| Test chỉ chạy một lần | [results/test/LOCK.json](results/test/LOCK.json), [results/test/freeze.json](results/test/freeze.json), [results/test/run.json](results/test/run.json) | [docs/TEST_PROTOCOL.md](docs/TEST_PROTOCOL.md) |
| Độ phủ dữ liệu của tập test | [results/test/check.json](results/test/check.json) | [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md), mục "Phạm vi và dữ liệu" |
| Kết quả validation | [results/model/](results/model/) | Báo cáo, Bảng 4 |
| Số ngày bị gắn cờ và xác minh (RQ1) | [results/indicators/](results/indicators/) | Báo cáo, Bảng 3 |

`freeze.json` ghi mã băm của 23 tệp lúc đóng băng. 14 tệp trong đó là mã, cấu hình và giao thức có trong repo này, được giữ nguyên từng byte nên mã băm khớp; 9 tệp còn lại là dữ liệu không nằm trong repo. Vì giữ nguyên văn, 14 tệp này (ví dụ `configs/thresholds.yaml`, `docs/TEST_PROTOCOL.md`) còn vài chú thích nhắc tài liệu làm việc nội bộ như kế hoạch và nhật ký, không kèm trong repo.

## 11. Kết quả chính

### Dấu hiệu trước cutoff (RQ1)

| | Wash trading | LPI |
|---|---:|---:|
| Ngày bị screen gắn cờ | 20 | 29 |
| Ngày đủ dữ liệu swap để xác minh | 19 | 29 |
| **Ngày đạt swap check** | **11** (10 token) | **0** |

### Xếp hạng token sụp giá trên tập test (RQ2)

92 token có nhãn, 12 ca sụp giá (13,0%). AP càng cao thì các ca sụp giá càng dồn về đầu danh sách. KTC là khoảng tin cậy, tính bằng 1.000 lần bootstrap theo token.

| Phương pháp | AP | KTC 95% | Hiệu AP so với return ranking [KTC 95% theo cặp] |
|---|---:|---:|---:|
| Doubling rule | 0,324 | [0,133; 0,548] | −0,154 [−0,345; −0,027] |
| Return ranking | 0,478 | [0,244; 0,754] | — |
| Weighted rules | 0,171 | [0,082; 0,397] | −0,307 [−0,552; −0,074] |
| Scorecard | 0,304 | [0,121; 0,553] | −0,175 [−0,420; +0,041] |
| **LR** | **0,680** | [0,414; 0,890] | +0,202 [−0,004; +0,367] |
| GB | 0,550 | [0,334; 0,867] | +0,072 [−0,124; +0,289] |

```mermaid
xychart-beta
    title "Average precision trên tập test (92 token, 12 ca sụp giá)"
    x-axis ["Doubling", "Return", "Weighted", "Scorecard", "LR", "GB"]
    y-axis "AP" 0 --> 0.8
    bar [0.324, 0.478, 0.171, 0.304, 0.680, 0.550]
```

Cách đọc:

- LR có AP cao nhất, nhưng khoảng tin cậy của hiệu so với return ranking chứa 0. Theo tiêu chí đặt trước khi chạy test, **chưa thể nói LR tốt hơn**.
- Return ranking hơn doubling rule 0,154 [0,027; 0,345]. Nếu chỉ so mô hình với quy tắc nhị phân thì lợi ích của mô hình sẽ bị thổi phồng.

### Cảnh báo tại ngưỡng chốt trước test (RQ4)

| Phương pháp | Số cảnh báo | Bắt đúng (trên 12 ca) | Precision |
|---|---:|---:|---:|
| Doubling rule | 19 | 8 | 42,1% |
| Weighted rules | 48 | 5 | 10,4% |
| Scorecard | 0 | 0 | Không xác định |
| LR | 25 | 11 | 44,0% |
| GB | 17 | 9 | 52,9% |

Precision ở đây đo theo kết cục giá, không phải theo hành vi thao túng. Hai risk score không tạo được cảnh báo hữu ích; nguyên nhân được phân tích trong phần Discussion của báo cáo.

Toàn bộ kết quả test, gồm ablation và phân tích độ nhạy: [docs/TEST_RESULTS.md](docs/TEST_RESULTS.md).

## 12. Kiểm tra thủ công

> **Trạng thái: chưa hoàn tất.** Chưa có Cohen's kappa và chưa có precision của chỉ báo theo người gán nhãn.

Quy trình:

1. Lấy 73 ca phân tầng từ train và validation: ca bị gắn cờ, ca gần ngưỡng và ca đối chứng.
2. Hai người gán nhãn độc lập, mỗi người 51 ca, trong đó 29 ca chung để đo mức đồng thuận bằng Cohen's kappa.
3. Tệp gán nhãn không hiển thị điểm mô hình hay kết luận của chỉ báo.
4. Mỗi ca được xem swap, thay đổi thanh khoản và các giải thích hợp lệ như arbitrage hay niêm yết công khai. Nhãn là một trong bốn mức: `clear` (dấu hiệu rõ), `possible` (có khả năng), `legit` (hợp lệ), `unclear` (không rõ).
5. Mỗi người gán lại 10 ca sau ít nhất 3 ngày để đo tính nhất quán.

Tiêu chí: [docs/ANNOTATION_CODEBOOK.md](docs/ANNOTATION_CODEBOOK.md). Tài liệu làm việc: [validation/](validation/). Tổng hợp trạng thái: [results/validation/](results/validation/).

## 13. Hạn chế và hướng phát triển

**Hạn chế**

- **Nhãn chưa đầy đủ.** Chỉ 16/92 token test có đủ 30 giá đóng cửa sau cutoff. Nhãn âm nghĩa là *chưa quan sát thấy* sụp giá.
- **Ít ca dương.** Tập test có 12 ca sụp giá, nên khoảng tin cậy rộng và không kết luận được theo từng chuỗi.
- **Mẫu không đại diện cho toàn thị trường.** Token sớm ngừng giao dịch hoặc có volume thấp nằm ngoài mẫu. Mẫu được mở rộng một lần sau khi đã xem kết quả validation, nên so sánh trên validation chỉ mang tính thăm dò.
- **Chưa xác minh từng token là meme coin.** Token mới được chọn bằng tiêu chí gián tiếp: hợp đồng không quá 7 ngày tuổi (Ethereum, Base) hoặc migrate từ pump.fun (Solana).
- **Kết quả LPI có thể do cách chọn mẫu.** Sàn hoạt động 1.000 USD/ngày loại các token có volume thấp, trong khi gần như mọi ngày LPI đã xác minh của nghiên cứu gốc có volume dưới mức này. Không nên hiểu kết quả 0 ngày là LPI hiếm.
- **Địa chỉ không phải là người.** Một người có thể dùng nhiều địa chỉ, và một địa chỉ có thể là router.
- **Kiểm tra thủ công chưa xong**, nên chưa biết độ chính xác của chỉ báo so với phán đoán của người.

**Hướng phát triển**

- Hoàn tất kiểm tra thủ công, báo cáo kappa và precision của chỉ báo.
- Kéo dài thời gian quan sát sau ngày thứ 7 và thu đủ giá trong cửa sổ kết cục.
- Kiểm tra giả thuyết về nhóm holder trên dữ liệu mới.
- Liên kết các địa chỉ có cùng nguồn cấp vốn để tìm wash trading qua nhiều ví.

## 14. Đạo đức và việc dùng AI

- Đồ án chỉ đọc dữ liệu công khai, không giao dịch, không gửi transaction và không gắn địa chỉ ví với danh tính ngoài đời.
- Báo cáo chỉ nêu kết quả tổng hợp, không nêu tên token. Giao dịch hai chiều cũng có thể đến từ market making hoặc arbitrage.
- Mọi kết quả là **dấu hiệu rủi ro nhất quán với thao túng**, không phải kết luận gian lận và không phải lời khuyên đầu tư.
- Công cụ AI hỗ trợ lập trình, sắp xếp bằng chứng và soạn thảo. Phán đoán trong kiểm tra thủ công do người thực hiện.

## 15. Tài liệu tham khảo

Nghiên cứu được tái lập:

- A. M. Mongardini, A. Mei. [A Midsummer Meme's Dream: Investigating Market Manipulations in the Meme Coin Ecosystem](https://www.usenix.org/conference/usenixsecurity26/presentation/mongardini). USENIX Security, 2026. [Mã nguồn và dữ liệu của tác giả](https://doi.org/10.5281/zenodo.17830943).

Các công trình chính khác:

- F. Victor, A. M. Weintraud. [Detecting and Quantifying Wash Trading on Decentralized Cryptocurrency Exchanges](https://doi.org/10.1145/3442381.3449824). The Web Conference, 2021.
- M. La Morgia và cộng sự. [A Game of NFTs: Characterizing NFT Wash Trading in the Ethereum Blockchain](https://arxiv.org/abs/2212.01225). IEEE ICDCS, 2023.
- R. Gan và cộng sự. [Exposing Stealthy Wash Trading on Automated Market Maker Exchanges](https://doi.org/10.1145/3689631). ACM Transactions on Internet Technology, 2024.
- J. Xu, B. Livshits. [The Anatomy of a Cryptocurrency Pump-and-Dump Scheme](https://www.usenix.org/conference/usenixsecurity19/presentation/xu-jiahua). USENIX Security, 2019.
- F. Cernera và cộng sự. [Token Spammers, Rug Pulls, and Sniper Bots](https://www.usenix.org/conference/usenixsecurity23/presentation/cernera). USENIX Security, 2023.
- B. Mazorra, V. Adan, V. Daza. [Do Not Rug on Me: Leveraging Machine Learning Techniques for Automated Scam Detection](https://doi.org/10.3390/math10060949). Mathematics, 2022.
- Y. Zhou và cộng sự. [Stop Pulling my Rug: Exposing Rug Pull Risks in Crypto Token to Investors](https://doi.org/10.1145/3639477.3639722). ICSE-SEIP, 2024.
- D. Arp và cộng sự. [Dos and Don'ts of Machine Learning in Computer Security](https://www.usenix.org/conference/usenixsecurity22/presentation/arp). USENIX Security, 2022.
- H. Adams và cộng sự. [Uniswap v2 Core](https://app.uniswap.org/whitepaper.pdf), 2020; [Uniswap v3 Core](https://uniswap.org/whitepaper-v3.pdf), 2021.

Danh mục đầy đủ có trong [báo cáo](report/paper.pdf) và [report/references.bib](report/references.bib). Mã nguồn của báo cáo: [report/paper.typ](report/paper.typ).

## 16. Lời cảm ơn

Nhóm cảm ơn Blockscout đã cấp miễn phí hai tháng Builder access để thu dữ liệu Ethereum và Base.
