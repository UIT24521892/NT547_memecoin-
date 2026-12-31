# Phương pháp nghiên cứu

Tài liệu này mô tả thiết kế cuối cùng của nghiên cứu: câu hỏi, cutoff, nhãn, cách chia thời gian, hai chỉ báo thao túng và quy tắc chống rò rỉ tương lai. Dữ liệu được mô tả ở [DATA_CARD.md](DATA_CARD.md), đặc trưng ở [FEATURES.md](FEATURES.md), mô hình ở [MODEL.md](MODEL.md), kết quả test ở [TEST_RESULTS.md](TEST_RESULTS.md).

## Mục lục

1. [Câu hỏi nghiên cứu](#1-câu-hỏi-nghiên-cứu)
2. [Cutoff, nhãn và chia thời gian](#2-cutoff-nhãn-và-chia-thời-gian)
3. [Cơ sở: giá trong pool thanh khoản](#3-cơ-sở-giá-trong-pool-thanh-khoản)
4. [Hai chỉ báo thao túng](#4-hai-chỉ-báo-thao-túng)
5. [Kết quả chỉ báo và độ nhạy](#5-kết-quả-chỉ-báo-và-độ-nhạy)
6. [Điểm lệch so với bản gốc](#6-điểm-lệch-so-với-bản-gốc)
7. [Quy tắc chống rò rỉ tương lai](#7-quy-tắc-chống-rò-rỉ-tương-lai)
8. [Đánh giá và đo thời gian](#8-đánh-giá-và-đo-thời-gian)
9. [Giới hạn của phương pháp](#9-giới-hạn-của-phương-pháp)
10. [Tài liệu tham khảo](#10-tài-liệu-tham-khảo)

**Quy ước.** "Bài gốc" là Mongardini và Mei, USENIX Security 2026 [1]; số trang là số trang in của kỷ yếu (3931–3949). "Artifact" là mã và dữ liệu công khai của họ [2]. Mọi ngày theo UTC.

## 1. Câu hỏi nghiên cứu

Bài gốc nhìn lại: chọn token theo mức tăng đã đạt được, rồi xem bao nhiêu token bị rút lợi nhuận từng có tín hiệu trước đó. Người cần cảnh báo ở vị trí ngược lại: phải quyết định sớm, khi chưa biết token nào sẽ tăng hay giảm. Nghiên cứu này dừng quan sát mỗi token tại ngày giao dịch thứ bảy rồi mới hỏi về tương lai.

| | Câu hỏi |
|---|---|
| **RQ1 — Tái lập** | Bao nhiêu ngày bị bộ sàng lọc nến ngày gắn cờ wash trading và LPI được swap xác nhận, và kết quả so với bài gốc ra sao? |
| **RQ2 — Tiền dấu hiệu** | Quan sát có sẵn tại cutoff xếp hạng các token sụp giá trong 30 ngày tốt đến đâu, và từ cutoff đến lúc sụp giá cách bao lâu? |
| **RQ3 — Nhóm đặc trưng** | Nhóm nào trong năm nhóm đặc trưng đóng góp vào xếp hạng đó? |
| **RQ4 — Báo nhầm** | Cảnh báo dựa trên giá chỉ vào token không có sụp giá quan sát được thường xuyên đến mức nào? |

Hai khái niệm được tách riêng trong toàn bộ nghiên cứu:

- **Tín hiệu thao túng** dựa trên hành vi giao dịch (địa chỉ, chiều mua bán, volume).
- **Sụp giá (collapse)** là một kết cục về giá, không phải bằng chứng thao túng. Trong pool mỏng, một lệnh mua rồi một lệnh bán bình thường cũng đủ tạo ra tăng vọt và sụp giá.

Vì vậy, "giá tăng mạnh" không bao giờ được dùng làm nhãn.

## 2. Cutoff, nhãn và chia thời gian

### 2.1 Cutoff

Cutoff $t$ là lúc đóng cửa của ngày giao dịch thứ bảy sau ngày tạo pool. Mọi dự báo được đưa ra tại thời điểm này. Cách đếm ngày và sàn hoạt động nằm ở [DATA_CARD.md, Mục 5](DATA_CARD.md#5-sàng-lọc-cutoff-và-sàn-hoạt-động).

### 2.2 Nhãn collapse

Gọi $P_d$ là giá đóng cửa ngày $d$ và $D_t$ là các ngày trong $(t, t+30]$ có nến. Token được gán nhãn collapse nếu

$$\min_{d \in D_t} P_d \le 0{,}20 \cdot P_t,$$

tức có ít nhất một giá đóng cửa thấp hơn giá tại cutoff từ 80% trở lên.

- Hồi phục về sau không xoá nhãn. Cú sụp và hồi phục trong cùng một ngày không được ghi nhận.
- Ngưỡng và cửa sổ được đặt trước khi thu mẫu. Trên dữ liệu giá của artifact, cửa sổ 14 ngày cho quá ít ca; cửa sổ 60 ngày kèm hai khoảng đệm cùng độ dài thì không vừa 180 ngày lịch sử của nguồn giá.

**Proxy rug pull.** Nhãn cũng dương nếu proxy của bài gốc (tr. 3942) và artifact được xác nhận: giá đóng cửa giảm hơn 99% trong một ngày, và mỗi ngày trong hai ngày kế tiếp có volume dưới 1% volume của ngày giảm. Thiếu một trong hai ngày đó thì proxy không được xác nhận. Trong dữ liệu này proxy không thêm ca dương nào, vì mọi ca dương đều đã đạt điều kiện giá.

**Độ nhạy của ngưỡng**, số collapse trên số token có nhãn:

| Ngưỡng giảm | Train | Validation | Test |
|---|---:|---:|---:|
| 70% | 45/120 | 14/48 | 18/92 |
| **80% (chính)** | **37/120** | **11/48** | **12/92** |
| 90% | 20/120 | 6/48 | 9/92 |

Các số này chỉ được xem sau lần chạy test và không dẫn tới thay đổi nào. Một kiểm tra khác, định trước, coi 14 ngày liên tiếp không có nến cũng là collapse; kết quả ở [TEST_RESULTS.md](TEST_RESULTS.md).

### 2.3 Chia theo thời gian, có khoảng đệm

| Tập | Ngày cutoff (2026) | Nhãn muộn nhất |
|---|---|---|
| Train | 09/06 – 13/07 | 12/08 |
| *Khoảng đệm* | 14/07 – 12/08 | |
| Validation | 13/08 – 30/08 | 29/09 |
| *Khoảng đệm* | 31/08 – 29/09 | |
| Test | 30/09 – 23/10 | 22/11 |

Khoảng đệm 30 ngày bằng đúng cửa sổ nhãn, nên không cửa sổ nhãn nào của một tập chồng lên cutoff của tập sau. Không dùng chia ngẫu nhiên, vì cách đó cho phép mô hình học từ các token cùng thời kỳ với token được đánh giá. Tập phát triển (development set) là train cộng validation. Tập test được chạy đúng một lần theo [TEST_PROTOCOL.md](TEST_PROTOCOL.md). Tham số nằm ở [`configs/split.yaml`](../configs/split.yaml).

## 3. Cơ sở: giá trong pool thanh khoản

Trong pool tích hằng số (constant product) kiểu Uniswap V2 [3], giá phản ánh **tỷ lệ hai dự trữ**, không phản ánh lượng tiền đã đổi chủ. Gọi $x$ là dự trữ quote và $y$ là dự trữ token:

$$x \cdot y = k, \qquad p = \frac{x}{y}.$$

Mua $\Delta y$ token với mức phí $f$ cần nạp

$$\Delta x = \frac{x \, \Delta y}{(y - \Delta y)(1 - f)}.$$

**Ví dụ** (bài gốc, tr. 3941; bỏ qua phí). Pool có 0,01 ETH và 100 token; một người mua 50 token.

| | Trước | Sau |
|---|---:|---:|
| Dự trữ ETH | 0,01 | 0,02 |
| Dự trữ token | 100 | 50 |
| Giá tức thời (ETH/token) | 0,0001 | 0,0004 |

Người mua trả 0,01 ETH, trung bình 0,0002 ETH/token, nhưng giá niêm yết sau đó **gấp 4 lần** ban đầu (+300%). Một lệnh nhỏ duy nhất đủ tạo ra mức tăng này, nên giá tăng vọt không tự nó cho thấy có nhu cầu.

Công thức áp dụng trực tiếp cho pool V2 và PumpSwap. Với pool thanh khoản tập trung (V3 [4], V4), lập luận chỉ đúng trong khoảng giá hiện tại: đồ án dùng dự trữ ảo $L/\sqrt{P}$ và $L\sqrt{P}$, và giá trị tính được chỉ đúng khi lệnh không vượt khỏi khoảng đó. Mã: [`constant_product.py`](../src/memecoin/amm/constant_product.py), [`reserves.py`](../src/memecoin/features/reserves.py); kiểm thử: [`test_amm.py`](../tests/test_amm.py).

## 4. Hai chỉ báo thao túng

### 4.1 Quy trình hai tầng

1. **Sàng lọc (screen)** trên nến ngày. Ngày thoả điều kiện là *ngày bị gắn cờ* (flagged day): một ứng viên, chưa phải tín hiệu.
2. **Kiểm tra swap (swap check).** Ngày bị gắn cờ và đạt kiểm tra là *tín hiệu được xác minh* (verified signal).

**Quy ước tính thay đổi theo ngày.** Lợi suất và mức tăng volume so với đúng ngày UTC liền trước.

- Ngày liền trước không có nến: bỏ qua phép so sánh.
- Ngày liền trước có nến với volume 0: volume dương hôm nay được coi là tăng vô hạn.
- Nến của ngày tạo pool vẫn được dùng làm mốc cho ngày kế tiếp, dù ngày đó không được đếm vào bảy ngày giao dịch.

**Khi nào một ngày bị gắn cờ là "xác minh được" (verifiable)?** Khi đủ cả ba điều kiện:

1. nằm trong cửa sổ bảy ngày kết thúc ở cutoff;
2. swap được thu trọn ngày UTC đó;
3. trên Ethereum và Base, tối đa 5% log `Swap` của pool không giải mã được.

Ngày không xác minh được được đếm riêng, không bị coi là âm tính.

### 4.2 Wash trading

**Sàng lọc** (tr. 3939): volume tăng hơn 500% so với hôm trước, tức hơn 6 lần, **và** giá thay đổi dưới 5% theo trị tuyệt đối.

**Kiểm tra swap.** Đạt khi có ít nhất một trong ba tiêu chí (tr. 3939):

| Tiêu chí | Tên trong bài gốc | Điều kiện |
|---|---|---|
| Chênh lệch mua–bán (imbalance) | Zero-risk position | Có địa chỉ giao dịch cả hai chiều với $\lvert B-S\rvert/(B+S) \le 0{,}02$ |
| Volume hai chiều (two-sided volume) | Circular volume | Các địa chỉ giao dịch cả hai chiều chiếm ít nhất 99% volume của ngày |
| Lặp lại (recurrence) | Coordinated network | Có địa chỉ xuất hiện ở **mọi** ngày bị gắn cờ xác minh được của token; chỉ xét token có ít nhất hai ngày như vậy |

$B$ và $S$ là tổng tài sản quote mà một địa chỉ chi để mua và nhận khi bán trong ngày. Địa chỉ chi 51 và nhận 49 đơn vị nằm đúng trên biên: $2/100 = 0{,}02$.

Ba điều cần nhớ khi đọc các tiêu chí này:

- Hoà vốn theo tài sản quote không có nghĩa là không có rủi ro: còn phí và lượng token địa chỉ vẫn giữ.
- "Circular volume" chỉ đo tỷ trọng của địa chỉ hai chiều. Nó không truy vết token đi qua một chu trình ví. Đồ án dùng tên "volume hai chiều" để tránh hiểu nhầm.
- Bài gốc chỉ nêu mức chênh 2% mà không cho công thức. Công thức chuẩn hoá theo $B+S$ và số ngày tối thiểu là hai của tiêu chí lặp lại đều lấy từ mã trong artifact.

Mã: [`wash_trading.py`](../src/memecoin/indicators/wash_trading.py); kiểm thử: [`test_wash_trading.py`](../tests/test_wash_trading.py).

### 4.3 Liquidity-pool price inflation (LPI)

**Sàng lọc** (tr. 3941): giá tăng hơn 100% so với hôm trước, **và** volume tăng không quá 20% **hoặc** volume dưới 1.000 USD.

**Kiểm tra swap** (tr. 3941), phải đạt **cả hai**:

- lệnh mua chiếm ít nhất 90% volume swap của ngày;
- tối đa 10 địa chỉ khác nhau giao dịch trong ngày.

Ý tưởng: trong pool mỏng, vài địa chỉ chủ yếu mua có thể đẩy giá niêm yết lên cao với rất ít tiền, đúng như ví dụ ở [Mục 3](#3-cơ-sở-giá-trong-pool-thanh-khoản).

Mã: [`lpi.py`](../src/memecoin/indicators/lpi.py); kiểm thử: [`test_lpi.py`](../tests/test_lpi.py).

### 4.4 Bảng ngưỡng và nguồn

| Tham số | Giá trị | Nguồn |
|---|---|---|
| Wash: tăng volume | > 500% | Bài gốc, tr. 3939 |
| Wash: thay đổi giá | < 5% | Bài gốc, tr. 3939 |
| Wash: chênh lệch mua–bán | ≤ 2% | Bài gốc, tr. 3939; công thức từ artifact |
| Wash: volume hai chiều | ≥ 99% | Bài gốc, tr. 3939 |
| Wash: số ngày tối thiểu cho lặp lại | 2 | Artifact |
| LPI: tăng giá | > 100% | Bài gốc, tr. 3941 |
| LPI: tăng volume / volume thấp | ≤ 20% / < 1.000 USD | Bài gốc, tr. 3941 |
| LPI: tỷ trọng mua | ≥ 90% | Bài gốc, tr. 3941 |
| LPI: số địa chỉ | ≤ 10 | Bài gốc, tr. 3941 |
| Proxy rug pull: giảm giá, giảm volume | > 99%, > 99% | Bài gốc, tr. 3942 |
| Proxy rug pull: hai ngày sau, so với volume ngày giảm | 2 ngày, < 1% | Artifact |
| Top-10 holder (cờ của risk score) | > 30% tổng cung | Bài gốc, tr. 3938–3939 |
| Collapse | ≥ 80% trong 30 ngày | Lựa chọn của đồ án |
| Sàn hoạt động | ≥ 1.000 USD/ngày | Lựa chọn của đồ án |
| Log `Swap` không giải mã được | ≤ 5% | Lựa chọn của đồ án |

Mọi ngưỡng được đọc từ [`configs/thresholds.yaml`](../configs/thresholds.yaml), nơi mỗi mục ghi rõ nguồn là bài gốc, artifact hay lựa chọn của đồ án. Trong cấu hình, ba tiêu chí wash giữ tên theo bài gốc: `zero_risk`, `circular_volume`, `coordinated_network`.

## 5. Kết quả chỉ báo và độ nhạy

### 5.1 Số ngày qua từng tầng

Trên 264 token mới:

| | Wash, phát triển | Wash, test | **Wash, tổng** | LPI, phát triển | LPI, test | **LPI, tổng** |
|---|---:|---:|---:|---:|---:|---:|
| Token có ngày bị gắn cờ | 12 | 7 | **19** | 20 | 6 | **26** |
| Ngày bị gắn cờ | 13 | 7 | **20** | 23 | 6 | **29** |
| Ngày xác minh được | 12 | 7 | **19** | 23 | 6 | **29** |
| Ngày đạt kiểm tra swap | 6 | 5 | **11** | 0 | 0 | **0** |
| Token có tín hiệu được xác minh | 5 | 5 | **10** | 0 | 0 | **0** |

- **Wash trading.** Trong 19 ngày xác minh được, 11 đạt và 8 trượt. Ngày còn lại, trên Base, nằm ngoài phần swap đã thu nên chưa rõ. Tập phát triển có 4 ngày đạt tiêu chí chênh lệch và 2 ngày đạt tiêu chí lặp lại; tập test có 3 ngày đạt chênh lệch và 3 ngày đạt volume hai chiều, trong đó một ngày đạt cả hai.
- **LPI.** Không ngày nào đến gần ngưỡng. Tỷ trọng mua cao nhất là 68,9% (cần 90%), và ngày ít địa chỉ nhất có 18 địa chỉ (cần tối đa 10). Bảy ngày dùng nến của ngày tạo pool làm mốc; bỏ chúng thì còn 22 ngày bị gắn cờ và vẫn không ngày nào đạt.

Bộ sàng lọc nến ngày vì thế phóng đại số tín hiệu. Tỷ lệ 11/19 đo mức khớp với tiêu chí swap, **không** phải độ chính xác so với đánh giá của con người.

### 5.2 Độ nhạy theo ngưỡng

Mỗi dòng đổi một ngưỡng và giữ nguyên các ngưỡng khác; số liệu gộp tập phát triển và tập test. Độ nhạy chỉ để mô tả, không dùng để chọn lại ngưỡng.

| Wash trading | Ngày bị gắn cờ | Ngày đạt | Token có tín hiệu |
|---|---:|---:|---:|
| **Mặc định** | **20** | **11** | **10** |
| Tăng volume > 300% | 27 | 16 | 15 |
| Tăng volume > 1.000% | 11 | 6 | 6 |
| Thay đổi giá < 2% | 11 | 3 | 3 |
| Thay đổi giá < 10% | 37 | 17 | 16 |
| Chênh lệch ≤ 1% | 20 | 10 | 9 |
| Chênh lệch ≤ 5% | 20 | 11 | 10 |
| Volume hai chiều ≥ 95% | 20 | 11 | 10 |
| Bật bộ lọc tối đa 50 địa chỉ/ngày của artifact | 20 | 9 | 8 |

| LPI | Ngày bị gắn cờ | Ngày đạt |
|---|---:|---:|
| **Mặc định** | **29** | **0** |
| Tăng giá > 50% | 68 | 0 |
| Tăng giá > 200% | 9 | 0 |
| Tỷ trọng mua ≥ 80% hoặc ≥ 95% | 29 | 0 |
| Tối đa 5 hoặc 20 địa chỉ | 29 | 0 |

Kết quả wash nhạy nhất với hai ngưỡng sàng lọc. Kết quả LPI bằng 0 ở mọi mức đã thử.

### 5.3 So với bài gốc

Bài gốc báo cáo tín hiệu wash ở 287 và LPI ở 40 trong 707 token tăng giá mạnh, 12 token có cả hai (tr. 3942). Không nên đọc khoảng cách với kết quả ở đây như một thay đổi của thị trường, vì hai thiết kế khác nhau:

- **Tuổi token.** Bài gốc thấy LPI chủ yếu ở token đã lâu: trung vị 209 ngày sau khi tạo, chỉ 2 token trong tháng đầu (tr. 3941). Đồ án dừng ở ngày giao dịch thứ bảy.
- **Mức hoạt động.** 71 trong 72 ngày LPI được xác minh trong artifact có volume dưới 1.000 USD. Sàn hoạt động của đồ án đòi trung bình ít nhất 1.000 USD/ngày, và chỉ 1 trong 29 ngày LPI bị gắn cờ có volume dưới mức đó.
- **Cách chọn.** Bài gốc chọn theo mức tăng cuối cùng; đồ án chọn theo thông tin đến cutoff.

Việc không có ngày LPI nào được xác minh vì vậy **không** phải bằng chứng rằng LPI hiếm.

## 6. Điểm lệch so với bản gốc

| | Bản gốc | Đồ án | Lý do |
|---|---|---|---|
| Dấu ở biên tỷ trọng | Bài viết "ít nhất" 99% và 90%; mã dùng dấu lớn hơn chặt | `≥` | Theo văn bản của bài gốc |
| Lọc số địa chỉ | Truy vấn trong artifact bỏ ngày có hơn 50 địa chỉ | Không áp dụng; chỉ chạy ở độ nhạy | Bài gốc không mô tả bộ lọc này |
| Đơn vị lượng swap | USD | Tài sản quote của pool (ETH, SOL) | Trọng số USD có thể làm lệch tỷ trọng khi giá tài sản quote đổi trong ngày |

Đổi dấu `≥` thành `>` ở tiêu chí volume hai chiều không làm thay đổi kết quả. Ngoài ra, mã gốc so hai nến kề nhau theo vị trí, còn đồ án chỉ so khi nến trước thuộc đúng ngày UTC liền trước.

## 7. Quy tắc chống rò rỉ tương lai

Rò rỉ tương lai (data leakage) xảy ra khi mô hình dùng thông tin chỉ có sau thời điểm ra quyết định. Arp và cộng sự [12] thảo luận nguồn thiên lệch thời gian này trong nghiên cứu bảo mật.

1. **Đặc trưng** chỉ dùng bản ghi không muộn hơn cutoff, gồm trọn ngày cutoff.
2. **Nhãn** chỉ dùng giá trong $(t, t+30]$.
3. **Xếp nhóm A/B và sàn hoạt động** chỉ dùng nến không muộn hơn cutoff.
4. **Holder** được dựng lại tại cutoff, không lấy danh sách holder hiện tại.
5. **Trạng thái hiện tại** từ các API không được dùng làm đặc trưng. Nhóm C, vốn chọn theo trạng thái lúc thu, không tham gia huấn luyện.
6. **Tiền xử lý** (điền giá trị thiếu, chặn trên, chuẩn hoá) và **ngưỡng cảnh báo** chỉ học từ dữ liệu khớp mô hình.
7. **Khoảng đệm 30 ngày** tách các tập.
8. **Tập test** chỉ được mở sau khi đóng băng cấu hình, mã và dữ liệu đầu vào.

Quy tắc được kiểm tra tự động ở [`tests/test_no_leakage.py`](../tests/test_no_leakage.py). Các bài kiểm thử làm hỏng có chủ ý dữ liệu sau cutoff rồi khẳng định đặc trưng không đổi; hàm tính đặc trưng ném lỗi khi gặp bản ghi muộn hơn cutoff.

Ngoại lệ được ghi rõ: mẫu được mở rộng một lần sau khi đã xem kết quả validation ([DATA_CARD.md, Mục 6.2](DATA_CARD.md#62-mở-rộng-mẫu)). So sánh trên validation vì thế chỉ có giá trị thăm dò.

## 8. Đánh giá và đo thời gian

### 8.1 So sánh phương pháp

Sáu phương pháp được so sánh, tất cả chỉ dùng thông tin tại cutoff:

- **Hai baseline giá.** *Doubling rule* cảnh báo khi giá đã tăng hơn 100% từ ngày giao dịch đầu tiên; *return ranking* xếp token theo chính mức tăng đó.
- **Hai risk score giải thích được.** *Weighted rules* dùng trọng số đặt trước; *scorecard* học điểm từ dữ liệu.
- **Hai mô hình học máy.** Logistic regression (LR) và gradient boosting (GB), trên 42 đặc trưng ứng viên thuộc năm nhóm.

Thước đo chính là average precision (AP). Khoảng tin cậy 95% lấy từ 1.000 lần lấy mẫu lại token (bootstrap), dùng chung các lần lấy cho mọi phương pháp. Quy tắc định trước: chỉ kết luận một phương pháp hơn return ranking khi **toàn bộ** khoảng tin cậy của hiệu AP theo cặp nằm trên 0. Chi tiết ở [MODEL.md](MODEL.md).

### 8.2 Hai khoảng thời gian

| Khoảng | Từ | Đến | Ý nghĩa |
|---|---|---|---|
| Từ cutoff | Cutoff | Giá đóng cửa đầu tiên chạm ngưỡng collapse | Thời gian còn lại để rà soát |
| Từ tín hiệu | Tín hiệu được xác minh đầu tiên | Như trên | Gồm cả phần trước cutoff, khi chưa thể có cảnh báo |

Chỉ phần **sau cutoff** là thời gian người phân tích có thể hành động. Ngày được đếm theo lịch UTC. Vì chỉ có giá đóng cửa ngày và một số ngày thiếu nến, khoảng đo được có thể dài hơn thực tế.

**Từ cutoff đến collapse**

| Tập | Số collapse | Trung vị |
|---|---:|---:|
| Phát triển | 48 | 9 ngày |
| Test | 12 | 4,5 ngày |

Trên tập test, 9 trong 12 ca xảy ra trong 6 ngày đầu; ba ca còn lại vào ngày 17, 20 và 25.

**Từ tín hiệu wash đến collapse.** Câu hỏi "tiền dấu hiệu" có hai chiều, và cả hai đều cho câu trả lời yếu:

- trong 10 token có tín hiệu wash được xác minh, 1 token về sau sụp giá;
- trong 60 ca sụp giá quan sát được, 1 ca có tín hiệu wash trước đó.

Ở token duy nhất này, tín hiệu xuất hiện 3 ngày trước cutoff và 20 ngày trước khi sụp giá, tức còn 17 ngày sau cutoff. Một quan sát không đủ để ước lượng thời gian báo trước điển hình.

## 9. Giới hạn của phương pháp

- **Kết cục không phải là hành vi.** Dự báo sụp giá tốt không chứng minh phát hiện thao túng tốt. Mức tăng trước cutoff và nhãn cùng phụ thuộc vào giá tại cutoff, nên một cú đảo chiều bình thường cũng đủ khiến return ranking dự báo đúng.
- **Chưa có độ chính xác theo con người.** Kiểm tra thủ công 73 ca theo [ANNOTATION_CODEBOOK.md](ANNOTATION_CODEBOOK.md) chưa hoàn tất tại thời điểm viết báo cáo, nên chưa báo cáo độ chính xác của chỉ báo hay mức đồng thuận.
- **Không thấy không có nghĩa là không có.** Nhãn âm bị ảnh hưởng bởi ngày thiếu nến; chỉ báo chỉ nhìn một pool trong bảy ngày.
- **Không biết ai đứng sau địa chỉ.** Hai địa chỉ giao dịch qua lại có thể do một người kiểm soát, cũng có thể là hai bot độc lập.
- **Nến ngày che mất diễn biến trong ngày.** Bộ sàng lọc có thể bỏ sót wash trading không làm volume cả ngày tăng vọt.
- **Có lời giải thích hợp lệ.** Tạo lập thị trường và kinh doanh chênh lệch giá cũng sinh ra giao dịch hai chiều gần cân bằng.
- **Số ca nhỏ.** 12 collapse trên tập test và 10 token có tín hiệu wash chỉ đủ cho kết luận thận trọng.

## 10. Tài liệu tham khảo

Repo không chứa PDF hay bộ dữ liệu của tác giả khác; hãy dùng các liên kết chính thức dưới đây. Tệp trích dẫn: [`report/references.bib`](../report/references.bib).

**Bài gốc và artifact**

1. A. M. Mongardini, A. Mei. *A Midsummer Meme's Dream: Investigating Market Manipulations in the Meme Coin Ecosystem.* USENIX Security, tr. 3931–3949, 2026. <https://www.usenix.org/conference/usenixsecurity26/presentation/mongardini>
2. A. M. Mongardini, A. Mei. Mã và dữ liệu của [1]. Zenodo, 2025. <https://doi.org/10.5281/zenodo.17830943>

**Pool thanh khoản**

3. H. Adams, N. Zinsmeister, D. Robinson. *Uniswap v2 Core.* 2020. <https://app.uniswap.org/whitepaper.pdf>
4. H. Adams, N. Zinsmeister, M. Salem, R. Keefer, D. Robinson. *Uniswap v3 Core.* 2021. <https://uniswap.org/whitepaper-v3.pdf>

**Wash trading**

5. F. Victor, A. M. Weintraud. *Detecting and Quantifying Wash Trading on Decentralized Cryptocurrency Exchanges.* The Web Conference, 2021. <https://doi.org/10.1145/3442381.3449824>
6. M. La Morgia, A. Mei, A. M. Mongardini, E. N. Nemmi. *A Game of NFTs: Characterizing NFT Wash Trading in the Ethereum Blockchain.* IEEE ICDCS, 2023. <https://arxiv.org/abs/2212.01225>
7. R. Gan, L. Wang, L. Xue, X. Lin. *Exposing Stealthy Wash Trading on Automated Market Maker Exchanges.* ACM Transactions on Internet Technology 24(4), 2024. <https://doi.org/10.1145/3689631>

**Pump-and-dump, rug pull và đánh giá theo thời gian**

8. J. Xu, B. Livshits. *The Anatomy of a Cryptocurrency Pump-and-Dump Scheme.* USENIX Security, 2019. <https://www.usenix.org/conference/usenixsecurity19/presentation/xu-jiahua>
9. F. Cernera, M. La Morgia, A. Mei, F. Sassi. *Token Spammers, Rug Pulls, and Sniper Bots.* USENIX Security, 2023. <https://www.usenix.org/conference/usenixsecurity23/presentation/cernera>
10. B. Mazorra, V. Adan, V. Daza. *Do Not Rug on Me: Leveraging Machine Learning Techniques for Automated Scam Detection.* Mathematics 10(6), 949, 2022. <https://doi.org/10.3390/math10060949>
11. Y. Zhou, J. Sun, F. Ma, Y. Chen, Z. Yan, Y. Jiang. *Stop Pulling my Rug: Exposing Rug Pull Risks in Crypto Token to Investors.* ICSE-SEIP, 2024. <https://doi.org/10.1145/3639477.3639722>
12. D. Arp và cộng sự. *Dos and Don'ts of Machine Learning in Computer Security.* USENIX Security, 2022. <https://www.usenix.org/conference/usenixsecurity22/presentation/arp>

**Tài liệu của nguồn dữ liệu**

13. dRPC. <https://drpc.org/>
14. Blockscout. <https://docs.blockscout.com/>
15. pump.fun, tài liệu PumpSwap. <https://github.com/pump-fun/pump-public-docs>
16. GeckoTerminal DEX API. <https://www.geckoterminal.com/dex-api>
17. CoinGecko API. <https://www.coingecko.com/en/api>
18. Helius. <https://www.helius.dev/docs>
19. Solana Tracker. <https://docs.solanatracker.io/>
