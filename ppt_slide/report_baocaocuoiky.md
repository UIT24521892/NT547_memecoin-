# Báo cáo trình bày đồ án NT547 — Meme Coin Manipulation

> Nhóm 13 · Viết 2026-12-03, cập nhật 2026-12-03 theo bộ slide mới 32 trang [claude]. File này là nội dung đầy đủ đi kèm `Slide_NT547_Nhom13.pptx` (32 slide) và `Poster_NT547_Nhom13.pptx` (A0, tiếng Anh). Mỗi mục dưới đây ứng với một slide (đánh số theo thứ tự 1–32 của bộ mới), gồm phần **nội dung** (chi tiết hơn chữ trên slide), **gợi ý nói** và **nguồn số liệu** để trả lời khi thầy hỏi. Các slide chuyển mục (4, 9, 15, 25) chỉ có tiêu đề.
>
> **Trạng thái số liệu (03/12/2026):** mọi kết quả là **tạm thời, chỉ trên train + validation** (cutoff 2026-06-09 → 2026-08-30). Đã có **mô hình và risk score trên validation** (27 token, 6 ca dương, mức nền PR-AUC 0,22; `docs/MODEL.md`), đã qua 2 vòng review độc lập. **Tập test chưa chạy** (chạy đúng 1 lần sau khi chốt cấu hình, dự kiến 09–10/12). **Kiểm tra thủ công đã chuẩn bị 65 ca** (hồ sơ bằng chứng, file mù cho 2 người) nhưng **chưa ai gán nhãn** (gán 07–15/12). **Holder Solana đã dựng lại** (03/12, `features.csv` dựng lại 17:27; A/B dùng được exact + approx: train 19, validation 13, test 22 theo manifest) và **mô hình đã chạy lại với số mới**; slide 19 vẫn là bảng độ phủ cũ cho tới khi slide được sửa. Mọi cảnh báo là **dấu hiệu / rủi ro**, không phải kết luận lừa đảo.
>
> **Quy tắc khi nói về kết quả mô hình (theo `docs/reviews/REVIEW_model_round2.md`, mục 5):** luôn đi kèm "27 token, 6 ca dương, nền 0,22, test chưa chạy". Không nói "mô hình vượt baseline giá" hay "feature hành vi giúp dự báo"; không nói "phát hiện thao túng"; không nói rule bản 2 là detector hành vi, không nói "rule bản 2 tốt hơn baseline" hay validation của bản 2 là "số ngoài mẫu"; không nêu số PR-AUC in-sample của train, số của một seed gradient boosting riêng lẻ, số của biến thể phân tích phụ; không nêu bất kỳ số nào của tập test; không kết luận theo từng chuỗi.
>
> Thành viên (điền 03/12 theo sinh viên): Anh Trường (24521892), Trung Đào (24521888), Trung Xuân (24521875); đã ghi ở slide 1 và slide 31. Còn trống: học hàm + họ tên GVHD (slide 1); poster chưa có dòng tên.

---

## Slide 1 — Trang bìa

- **Tên đề tài:** Phát hiện thao túng meme coin: wash trading, LPI và dấu hiệu báo trước rug pull.
- **Phụ đề:** Tái lập Mongardini & Mei (USENIX Security 2026) trên Base, Ethereum và Solana.
- Nhóm 13, đồ án môn NT547, báo cáo tiến độ tháng 12/2026.
- Thành viên: Anh Trường (24521892) · Trung Đào (24521888) · Trung Xuân (24521875). GVHD: ‹chưa điền›.

**Gợi ý nói (≈ 20 giây):** "Nhóm em làm đề tài phát hiện thao túng trên meme coin. Nhóm tái lập hai chỉ báo của một bài USENIX Security 2026, rồi hỏi thêm một câu bài báo chưa trả lời: các dấu hiệu đó có báo trước được việc token sụp giá không."

---

## Slide 2 — Đề tài trong một slide

- **Đề tài:** Meme Coin Manipulation: phát hiện wash trading, LPI (liquidity-pool price inflation) và dấu hiệu báo trước rug pull.
- **Bài báo gốc:** A. M. Mongardini, A. Mei, *A Midsummer Meme's Dream: Investigating Market Manipulations in the Meme Coin Ecosystem*, USENIX Security 2026. Artifact (dữ liệu + notebook): Zenodo, doi 10.5281/zenodo.17830943.
- **Phạm vi:** Base, Ethereum, Solana; chỉ dữ liệu công khai, chỉ đọc (không giao dịch, không gửi tx, không tương tác contract, không gắn ví với danh tính).
- **Mã nguồn:** github.com/UIT24521892/NT547_memecoin- (mã QR trên slide).

**Một câu tóm tắt (chữ trên slide):** tái lập wash trading và LPI của paper trên 186 token tự thu năm 2026, rồi kiểm tra hành vi quan sát được trước cutoff có báo trước sụp giá ≥ 80% trong 30 ngày không. **Đã xong:** dữ liệu, chỉ báo, 5 nhóm feature, mô hình trên validation. **Chưa làm:** tập test (chạy 1 lần), kiểm tra thủ công.

**Dải trạng thái (4 ô trên slide):**

| Ô | Trạng thái | Giải thích thêm |
|---|---|---|
| PLAN, feature | Đã duyệt | PLAN duyệt 12/11; `docs/FEATURES.md` duyệt 03/12 |
| Dữ liệu 3 chuỗi | Xong | A/B đủ; còn thiếu swap nhóm C Base và creator/ví mới Base (Blockscout Base 503); holder Solana đã dựng lại 03/12 |
| Chỉ báo + model | Xong (tạm) | 4 chỉ báo + công thức AMM có test; LR, gradient boosting, rule score chạy trên validation; mọi số chỉ là dấu hiệu (n nhỏ) |
| Kiểm tay 65 ca | Sẵn sàng | Hồ sơ và file mù đã sinh; gán nhãn 07–15/12 |
| Chạy test 1 lần | 09–10/12 | Chỉ chạy sau khi chốt cấu hình; cổng 13/12 yêu cầu test ≥ 10 ca dương |

**Gợi ý nói (≈ 30 giây):** "Đề tài tái lập hai chỉ báo của paper rồi hỏi thêm: hành vi trước cutoff có báo trước sụp giá không. Dữ liệu, chỉ báo và mô hình trên validation đã xong; test và kiểm tra thủ công chưa làm, em sẽ nói rõ ở các slide sau."

Nguồn: `docs/PLAN.md` Mục 7–8, `docs/MODEL.md`, `validation/README_manual_validation.md`.

---

## Slide 3 — Nội dung trình bày

Bốn phần: (1) Bối cảnh và vấn đề; (2) Dữ liệu và phương pháp; (3) Kết quả hiện có (train + validation); (4) Đánh giá và kế hoạch tiếp theo.

Khung bên phải là **tiến độ đến 03/12/2026** (✓ xong, ◐ đang làm, ○ chưa làm):

| Mục | Trạng thái | Chi tiết để trả lời khi hỏi |
|---|---|---|
| Thiết kế, PLAN, DATA_CARD | ✓ | PLAN duyệt 12/11 |
| Danh sách pool 3 chuỗi | ✓ | 173.135 pool ứng viên |
| Chọn mẫu 186 token | ✓ | A/B 139, C 47 (kế hoạch 300) |
| Swap, holder, thanh khoản | ✓ | Holder Solana đã dựng lại 03/12 17:27 |
| 4 chỉ báo + 5 nhóm feature | ✓ | Có test chống rò rỉ |
| Model trên validation (tạm) | ◐ | LR, gradient boosting, rule score bản 1 và 2; n nhỏ |
| Kiểm tay 65 ca (07–15/12) | ○ | Đã chuẩn bị hồ sơ, chưa gán nhãn |
| Chạy test 1 lần (09–10/12) | ○ | Chưa chạy |
| Báo cáo IEEE (14–25/12) | ○ | Tiếng Anh, hai cột |

---

## Slide 4 — Mục 01: Bối cảnh và vấn đề

(Slide chuyển mục.)

---

## Slide 5 — Vấn đề đồ án giải quyết

**Câu hỏi mở đầu:** một token meme tăng giá gấp đôi trong một tuần. Đó là cộng đồng thật, hay có người tự mua bán, bơm giá rồi rút?

**Bối cảnh.**
- Meme coin được tạo hàng loạt. Đo ngày 12/11/2026: riêng Base, mỗi ngày có **2.700–9.000 pool mới**, khoảng 90% là Uniswap V4.
- Giá của token do pool AMM (automated market maker) quyết định. Pool càng nông thì vài lệnh nhỏ đã đẩy giá rất mạnh (xem slide 7).
- Paper chính cho thấy phần lớn token bị pump & dump hoặc rug pull **trước đó** đã có wash trading hoặc LPI. Đây là ý tưởng "dấu hiệu báo trước" (rug-pull precursors) của đề tài.

**Khoảng trống của paper (lý do đồ án có đóng góp riêng).**
- Paper không đo dấu hiệu xuất hiện **sớm bao lâu** trước khi sụp (lead time).
- Paper không đo bộ lọc "giá tăng mạnh" **báo nhầm** token hợp lệ bao nhiêu (false positive).
- Dữ liệu của paper là 2024 → 03/2025, lấy qua Dune trả phí. Chưa rõ kết quả còn đúng ở 2026 và với nguồn miễn phí.
- Phần sàng lọc dùng nến ngày (OHLCV) dễ bị lách; kết luận cần bằng chứng ở mức ví và giao dịch.

---

## Slide 6 — Ba nhóm hành vi đồ án đo

Ngưỡng dưới đây lấy từ paper, đã đối chiếu ảnh trang PDF (trang in 3938–3942; `docs/THRESHOLD_AUDIT.md`) và lưu trong `configs/thresholds.yaml` (không hard-code trong mã).

**IND-1 · Wash trading** (tự mua tự bán để tạo volume giả).
- *Như trẻ 5 tuổi:* một bạn vừa mua vừa bán đúng bằng nhau, cuối ngày không lời không lỗ nhưng chợ vẫn thấy "có người mua bán".
- *Sàng lọc (nến ngày):* volume tăng > 500% so với hôm trước **và** |Δgiá| < 5%.
- *Xác minh (swap có địa chỉ ví):*
  - **Zero-risk position:** cùng một ví mua B và bán S trong ngày với |B − S| / (B + S) ≤ 2%.
  - **Circular volume:** ≥ 99% volume ngày đến từ các ví vừa mua vừa bán trong ngày (tên của paper; không phải dò chu trình chuyển token giữa ví).
  - **Coordinated network:** cùng các ví xuất hiện ở mọi ngày bị gắn cờ của một token (tối thiểu 2 ngày, theo notebook của tác giả).

**IND-2 · LPI** (bơm giá trên pool nông).
- *Đời thường:* sạp vắng khách, vài người mua liên tục làm giá trên bảng tăng vọt.
- *Pha 1 (nến ngày):* giá tăng > 100% **và** (volume tăng ≤ 20% **hoặc** volume < 1.000 USD).
- *Pha 2 (swap):* lệnh mua ≥ 90% volume ngày **và** ≤ 10 địa chỉ giao dịch.

**Nhãn kết cục (target).**
- **Rug pull:** giá giảm > 99% trong 1 ngày, volume 2 ngày sau đều < 1% volume ngày sập.
- **Pump & dump (nến giờ):** RSI(6) ≥ 80 tại đỉnh; đáy tìm lùi 23 nến như artifact; tăng ≥ 50% với volume pha pump tăng ≥ 500%; giảm ≥ 30% trong 48 giờ sau đỉnh; volume sau dump < 50% pha pump.
- **Target của mô hình:** token là dương tính nếu trong (cutoff, cutoff + 30 ngày] có rug pull **hoặc** giá đóng cửa thấp nhất giảm ≥ 80% so với giá tại cutoff. Độ nhạy 70% và 90%.
- Nhãn chỉ **mô tả kết cục**; giá có thể giảm do cả thị trường, nên nhãn không kết luận có thao túng.

---

## Slide 7 — Vì sao pool nông dễ bị bơm giá: AMM x·y = k

- *Như trẻ 5 tuổi:* thùng có hai loại bi; ai lấy bi MEME ra phải bỏ xu vào sao cho "số xu × số bi" không đổi, nên bi càng ít thì mỗi viên càng đắt.
- *Học thuật:* pool Uniswap V2 giữ x (quote) và y (token) với x·y = k; giá tức thời = x / y.
- *Ví dụ của paper (§5.3, trang in 3941), có unit test trong `tests/test_amm.py`:* pool 0,01 ETH / 100 MEME (k = 1). Mua 50 MEME phải nộp 0,01 ETH → pool còn 0,02 ETH / 50 MEME. Giá từ 0,0001 lên 0,0004 ETH, tức **+300%**.
- **Ý nghĩa:** một lượng tiền rất nhỏ đã làm giá gấp 4. Vì thế giá tăng mạnh tự nó **không** chứng minh thao túng, cũng không chứng minh tăng trưởng thật.
- **Phần đồ án mở rộng:** tính **price impact của lệnh mua 100 USD** cho mọi pool:
  - V2: dự trữ thật từ log `Sync`.
  - V3/V4: dự trữ ảo trong khoảng giá hiện tại (x = L/√P, y = L·√P) từ log `Swap` cuối cùng; tự kiểm: giá suy từ √P lệch giá khớp lệnh trung vị 0,7%, lớn nhất 3,4% trên 24 pool. Chỉ đúng khi lệnh không vượt khoảng giá hiện tại.
  - PumpSwap (Solana): số dư kho + dự trữ quote ảo V ước lượng từ số dư trước/sau swap; kiểm ngoài mẫu lệch k ≤ 2×10⁻⁵ ở 41 pool. Phát hiện: 17/41 pool có V ≠ 0, trái với tài liệu ghi "is 0 on all pools today".

---

## Slide 8 — Câu hỏi nghiên cứu và đóng góp

**Câu hỏi nghiên cứu.**
- **RQ1 · Tái lập:** tỷ lệ wash/LPI ở token tăng mạnh năm 2026 có giống paper không? (So để giải thích khác biệt do thời kỳ, chuỗi, cỡ mẫu, nguồn dữ liệu; không để phán paper đúng/sai.)
- **RQ2 · Báo trước:** feature quan sát trước cutoff có dự báo rug pull / sụp ≥ 80% trong 30 ngày sau không?
- **RQ3 · Nhóm feature:** holder, trading graph, thanh khoản, volume–giá, creator: nhóm nào quan trọng nhất? (Ablation: bỏ lần lượt từng nhóm.)
- **RQ4 · Báo nhầm:** luật ngây thơ "giá tăng > 100% = nguy hiểm" sai nhiều đến đâu? (Báo cáo riêng nhóm tăng mạnh nhưng hợp lệ.)

**Đóng góp dự kiến.**
1. Tái lập wash trading + LPI trên mẫu mới, 3 chuỗi, chỉ dữ liệu công khai, **gồm cả pool đã chết**.
2. Đo lead time và độ chính xác dự báo bằng **temporal split** (paper chưa làm).
3. Đo false positive của luật giá trên nhóm token tham chiếu (nhóm C).
4. Mở rộng price impact cho pool V3/V4 và PumpSwap bằng dự trữ ảo.

---

## Slide 9 — Mục 02: Dữ liệu và phương pháp

(Slide chuyển mục.)

---

## Slide 10 — Pipeline của đồ án

| Bước | Làm gì | Ghi chú |
|---|---|---|
| 1. Khám phá pool | EVM: log tạo pool của factory (Uniswap V2/V3/V4, Aerodrome classic). Solana: giao dịch `Migrate` của ví migration pump.fun, xác nhận bằng CPI `CreatePool` | Lấy được cả pool đã chết → giảm survivorship bias |
| 2. Chọn mẫu A/B/C | Xáo ngẫu nhiên ứng viên (seed cố định); cutoff = ngày giao dịch đầy đủ thứ 7; chỉ dùng dữ liệu ≤ cutoff để xếp nhóm | Chọn theo mức tăng sau cutoff là rò rỉ tương lai |
| 3. Thu dữ liệu | OHLCV ngày/giờ; swap có địa chỉ ví; `Transfer`; `Mint/Burn/Sync`; creator | Client có cache, retry (tenacity), giới hạn tốc độ; raw bất biến + SHA-256 |
| 4. Chỉ báo của paper | Wash trading, LPI; nhãn rug pull, pump & dump, sụp ≥ 80% | Tái lập |
| 5. 5 nhóm feature | Chỉ dữ liệu ≤ cutoff; `tests/test_no_leakage.py` | Đồ án làm thêm |
| 6. Risk score | Baseline, rule score có lý do, logistic regression + gradient boosting; temporal split; kiểm tay | Đồ án làm thêm |

**Ý tưởng cốt lõi:** giá tăng mạnh chỉ là bộ lọc sàng lọc, không bao giờ là nhãn. Mỗi cảnh báo phải có bằng chứng hành vi ở mức ví và giao dịch. Mỗi token đúng 1 cutoff: feature dùng dữ liệu ≤ cutoff, nhãn dùng (cutoff, cutoff + 30 ngày].

---

## Slide 11 — Nguồn dữ liệu công khai theo chuỗi

| Việc | Ethereum | Base | Solana |
|---|---|---|---|
| Danh sách pool (kể cả pool chết) | Blockscout `getLogs`: V2, V3, V4, đủ 98/98 ngày | dRPC: V2, V3, V4, Aerodrome classic, 20 ngày chọn ngẫu nhiên | Helius: `Migrate` pump.fun + CPI `CreatePool` |
| OHLCV ngày/giờ | GeckoTerminal (miễn phí chỉ 180 ngày gần nhất, đo được ≈ 10 lần/phút) | GeckoTerminal | GeckoTerminal |
| Swap có địa chỉ ví | Blockscout log `Swap`, trader = `tx.from` | Blockscout (gói Builder) | Helius `getTransactionsForAddress`, suy chiều mua/bán từ chênh lệch số dư token |
| Holder tại cutoff | Dựng lại từ log `Transfer` | Như Ethereum | Lịch sử giao dịch của mint (chỉ Token-2022) |
| Thanh khoản | `Sync` (V2); dự trữ ảo (V3/V4) | Như Ethereum | Kho PumpSwap + dự trữ ảo |
| Creator | Tx tạo contract, ví mới, serial deployer | Tx tạo contract (ví mới, serial deployer chờ Blockscout Base) | Lệnh `Create` của pump.fun |

**Không dùng:** Dune (bản free không chạy query/API, kiểm 2026-11-06); GoPlus, DexScreener và trường `holders` hiện tại của GeckoTerminal (chỉ phản ánh trạng thái hiện tại → rò rỉ tương lai nếu dùng làm feature cho quá khứ).

**Ghi công:** Blockscout cấp gói Builder miễn phí 2 tháng cho key của nhóm (email 17/11); báo cáo cuối phải ghi công và gửi bản báo cáo cho họ.

**Sự cố hiện tại:** Blockscout Base trả HTTP 503 từ 01/12; Blockscout xác nhận (02/12) họ chủ động tắt Base để đồng bộ DB, chưa có hạn khôi phục.

---

## Slide 12 — Phễu chọn mẫu: 186 token (kế hoạch 300)

| Bước | Ethereum | Base | Solana | Tổng |
|---|---:|---:|---:|---:|
| Pool ứng viên trong cửa sổ | 40.151 | 58.890 (20 ngày) | 74.094 | 173.135 |
| Pool đã sàng lọc (đến trần) | 10.638 | 30.259 | 5.000 | 45.897 |
| Nhóm B · ngẫu nhiên cùng kỳ | 39 | 27 | 40 | 106 |
| Nhóm A · tăng > 100% trước cutoff | 8 | 0 | 25 | 33 |
| **A + B (train / val / test)** | **47 (22/8/17)** | **27 (18/4/5)** | **65 (27/15/23)** | **139 (67/27/45)** |
| Nhóm C · tham chiếu, chỉ đo báo nhầm | 20 | 7 | 20 | 47 |

- Nhóm A: giá đóng cửa tại cutoff ≥ 2 lần giá ngày giao dịch đầy đủ đầu tiên (chỉ dùng dữ liệu ≤ cutoff).
- Nhóm C: meme token có vốn hoá ≥ 1 triệu USD, thanh khoản ≥ 50.000 USD, còn hoạt động; **không** dùng để train, không tính vào chỉ số chính.
- Trần sàng lọc (sinh viên đồng ý): Ethereum 10.000, Base 30.000, Solana 5.000 pool. Số "đã sàng lọc" là số dòng `screened.csv`.

**Vì sao thiếu so với 300:**
- EVM: phần lớn pool mới **không giao dịch đủ 7 ngày** (Base: 97% của 5.052 pool đầu tiên); Base không có token nào đạt nhóm A.
- Chỉ nhận token **còn hoạt động** tại cutoff: volume trung bình 7 ngày ≥ 1.000 USD (đề xuất của nhóm; lý do: đo 12/11 thấy 89% token Solana đã sụp ≥ 80% **trước** cutoff, nhãn sẽ đo token đã chết).
- Theo PLAN: chạm trần thì báo số thật, không nới ngưỡng ×2, không bù token khác.

Nguồn: `data/interim/task2/candidates/*/pool_candidates.csv`, `data/interim/task2/screening/{chain}/selected.csv`, `group_c/selected_c.csv`.

---

## Slide 13 — Chia theo thời gian (temporal split)

| Tập | Cutoff | Số ngày cutoff | Nhãn muộn nhất |
|---|---|---:|---|
| Train | T0 = 2026-06-09 → 2026-07-13 | 35 | 2026-08-12 |
| Khoảng đệm | 2026-07-14 → 2026-08-12 | 30 | |
| Validation | T1 = 2026-08-13 → 2026-08-30 | 18 | 2026-09-29 |
| Khoảng đệm | 2026-08-31 → 2026-09-29 | 30 | |
| Test | T2 = 2026-09-30 → T3 = 2026-10-23 | 24 | 2026-11-22 |

- Mỗi token có đúng 1 cutoff = ngày giao dịch đủ thứ 7 → không token nào nằm ở hai tập.
- Khoảng đệm dài đúng H = 30 ngày nên nhãn train không chồng lên validation, nhãn validation không chồng lên test.
- GeckoTerminal miễn phí chỉ lùi được 180 ngày, nên nến thu 2 đợt (12–20/11 và từ 23/11), ghi thêm, không sửa dữ liệu cũ.

**Quy tắc chống rò rỉ:**
- Ngưỡng, trọng số, siêu tham số chỉ chỉnh trên train/validation; tập test chạy đúng 1 lần ở cuối.
- Script feature và indicator từ chối chạy trên test; `tests/test_no_leakage.py` kiểm: thêm dữ liệu giả sau cutoff thì kết quả không đổi, `max_input_ts` ≤ mốc as-of.
- Không dùng trạng thái hiện tại (GoPlus/DexScreener) làm feature cho quá khứ.

---

## Slide 14 — Thiết lập thực nghiệm

| Thành phần | Trong đồ án |
|---|---|
| Dữ liệu | 186 token (A + B 139, C 47); 783.810 swap A/B có địa chỉ ví (Solana 604.506, Ethereum 103.649, Base 75.655) + 189.680 swap nhóm C; nến ngày + giờ 05–11/2026 |
| Target | Rug pull hoặc giá đóng cửa thấp nhất giảm ≥ 80% trong 30 ngày sau cutoff (độ nhạy 70%, 90%; thêm nhãn biến thể "im lặng ≥ 14 ngày") |
| Cách chia | Theo thời gian T0–T3, khoảng đệm 30 ngày; test chạy 1 lần |
| Baseline | Luật "giá > +100%" và mức tăng giá liên tục (không có mô hình); rule score bản 1 (11 cờ đặt trước) và bản 2 (cờ chọn trên train); logistic regression + gradient boosting (trung bình 20 seed cố định) |
| Thước đo | PR-AUC kèm bootstrap CI 95% (1.000 lần), precision@k, recall, Brier; báo riêng nhóm B (không bị chọn theo mức tăng giá) và nhóm C (chỉ đo báo nhầm) |
| Tái lập | Ngưỡng ở `configs/` có nguồn (trang PDF / notebook / lựa chọn của nhóm); raw bất biến + SHA-256; cache, replay offline; **489 unit test** (kiểm gần nhất 03/12 sau 2 vòng review) |

**Kiểm tra nhanh:** không chia ngẫu nhiên; không chỉ báo accuracy (lớp lệch: 27% dương); nhóm C không train, chỉ đo báo nhầm; báo khoảng tin cậy vì số ca nhỏ (validation 27 token, 6 ca dương, mức nền PR-AUC 0,22).

**Vì sao thêm baseline "mức tăng giá liên tục":** cờ nhị phân "giá > +100%" gần như là tiêu chí chọn nhóm A, nên so mô hình với cờ 0/1 là so điểm liên tục với một cờ cứng. Xếp hạng theo chính mức tăng giá là đối chứng công bằng hơn (xem slide 21).

Nguồn: `docs/MODEL.md` Mục 2–3; `data/processed/model/run.json`.

---

## Slide 15 — Mục 03: Kết quả hiện có

(Slide chuyển mục.) Nhắc lại: chỉ train + validation, tập test chưa chạy.

---

## Slide 16 — Nhãn đủ dùng: 27,2% token sụp ≥ 80%

Cổng 18/11 (tỷ lệ ca dương phải trong 5–50%), chốt 20/11; đo trên A + B có cutoff trước T2.

| Chuỗi | Ca dương / token có dữ liệu nhãn | Tỷ lệ |
|---|---:|---:|
| Ethereum | 7 / 29 | 24,1% |
| Base | 5 / 21 | 23,8% |
| Solana | 13 / 42 | 31,0% |
| **Gộp** | **25 / 92** | **27,2%** (Wilson 95%: 19,1–37,0%) |

- 2 token không có nến trong cửa sổ nhãn bị tách khỏi mẫu số.
- Độ nhạy: ngưỡng 70% → 35,9%; 90% → 15,2%; đều trong 5–50%.
- Nhóm A: 11/18 (61%) > 50%; nhóm B: 14/74 (19%). Ghi lại, không đổi target vì cổng tính trên A + B.
- Cổng 29/11 (≥ 20 ca dương trước T2) **đạt**: 25 ca → làm đủ logistic regression + gradient boosting.

Nguồn: `data/interim/task2/gate_1811/final_2026-11-20/summary.json`, `gate_2911/final_2026-11-30/`.

---

## Slide 17 — Wash trading: 6/749 ngày bị gắn cờ

| Chuỗi | Pool | Pool có swap | Ngày đã sàng | Ngày gắn cờ | Xác minh được | Ngày có dấu hiệu | Ví liên quan |
|---|---:|---:|---:|---:|---:|---:|---:|
| Base | 22 | 21 | 176 | 4 | 3 | 0 | 0 |
| Ethereum | 30 | 27 | 237 | 0 | 0 | 0 | 0 |
| Solana | 42 | 42 | 336 | 2 | 2 | 2 | 41 |
| **Tổng** | 94 | 90 | 749 | 6 | 5 | 2 | 41 |

- Cả 2 sự kiện là **zero-risk** trên Solana: pool `86Pnt2ML…` (2026-08-10) có 38/222 ví cân bằng ≤ 2%, chiếm 17,58% volume quote của ngày; pool `DNAsDHei…` (2026-07-04) có 3/16 ví, chiếm 16,45%. Circular 96,6% và 96,5% (< 99%). Không có coordinated (mỗi token chỉ 1 ngày xác minh được).
- 1 ngày Base không xác minh được vì nằm ngoài cửa sổ swap 7 ngày.
- **Độ nhạy:** volume > 300% → 8 ngày cờ, 3 sự kiện; > 1000% → 4 ngày, 2 sự kiện; |return| < 10% → 4 sự kiện; bật bộ lọc ≤ 50 ví/ngày (có trong SQL Dune của tác giả) → còn 1 sự kiện.
- **Nhóm C (đo báo nhầm):** 28/33 token C có swap; 8 token có ngày gắn cờ OHLCV; **3 token có dấu hiệu** xác nhận bằng swap. Một pool Solana có 233 ví liên quan, nghi bot arbitrage/market maker → phải kiểm tay ở bước 10–17/12.
- **Kết luận tạm:** quá ít ca để so tỷ lệ với paper (RQ1). Sau khi sửa bộ đọc swap Solana (slide 20) kết quả wash không đổi.

Đơn vị: zero-risk và circular tính bằng **lượng quote** (WETH/SOL) vì swap chưa có USD (quyết định 30/11); tỷ lệ không phụ thuộc thang đo nếu pool chỉ có một loại quote.

Nguồn: `data/interim/indicators/wash_trading/summary_by_chain.csv`, `sensitivity.csv`; `docs/INDICATORS_WASH.md`.

---

## Slide 18 — LPI và nhãn kết cục

| Chỉ số | Giá trị |
|---|---|
| Ngày gắn cờ LPI pha 1 | **11** ngày trên 10 token (1 ngày khác bị bỏ vì thiếu nến hôm trước) |
| Ngày kiểm được bằng swap | 9 / 11 (2 ngày Ethereum A: thu swap chưa xong) |
| Ngày xác nhận ở pha 2 | **0**: tỷ lệ lệnh mua chỉ 50–64%, số ví 19–2.335 (ngưỡng: ≥ 90% và ≤ 10 ví) |
| Độ nhạy LPI | return 50 / 100 / 200% → 28 / 11 / 3 ngày cờ; buy ratio 0,80–0,95 và 5–20 ví: vẫn 0 xác nhận |
| Rug pull (cửa sổ 30 ngày) | **1** token có nhãn xác nhận (Ethereum A); 3 token chỉ có sự kiện "chưa xác nhận" vì thiếu nến các ngày sau |
| Pump & dump | **17** đợt trên **15 token, tính cả 1 token nhóm C**; riêng A + B: **16 đợt / 14 token** (lùi 23 nến như artifact); theo 24 giờ (độ nhạy): 23 đợt, 19 token |
| Nhóm C | 0 token bị cờ LPI pha 1 ở mọi ngưỡng trong lưới độ nhạy |

- Ca rug "chưa xác nhận" không phải nhãn rug pull (quyết định 30/11), báo riêng. Hai trong số đó có volume ngày sập chỉ 0,05 và 0,81 USD: giao dịch bụi trên pool đã gần trống.
- 14/17 đợt P&D có khoảng thiếu nến giờ (giờ không có giao dịch thì GeckoTerminal không trả nến), ảnh hưởng RSI và trung bình volume.
- Nhãn kết cục mô tả hình dạng giá; không phân biệt được thao túng với sụp theo thị trường chung.

Nguồn: `data/interim/indicators/{lpi,rug_pull,pump_dump}/`; `docs/INDICATORS_LPI_OUTCOMES.md`.

---

## Slide 19 — 5 nhóm feature: độ phủ train + validation

| Nhóm feature | Ví dụ | ETH A+B (30) | Base B (22) | SOL A+B (42) | Nhóm C (33) |
|---|---|---:|---:|---:|---:|
| Volume–giá | `vp_ret_total`, RSI, Amihud, số ngày cờ wash/LPI | 30 | 22 | 42 | 33 |
| Trading graph | top-5 volume share, zero-risk share, buy ratio | 27 | 21 | 41 | 27 |
| Holder | top-10 share, HHI, Gini, Nakamoto, ví mới | 25 | 20 | 32 | — |
| Thanh khoản | price impact lệnh 100 USD, turnover | 28 | 21 | 41 | — |
| Creator | creator bán ra, serial deployer | 30 | 22 | 42 | — |

- **Thiếu không ngẫu nhiên:** token giao dịch dày nhất hay thiếu holder (Solana: 17 token có lịch sử > 60.000 giao dịch bị loại). Cột `<nhóm>_available` tự nó mang thông tin; model phải báo cả khi có và không có các cột này.
- **Lệch đuôi nặng:** `vp_ret_total` lớn nhất ×9.906; `vp_volume_change_max` tới 104.328 → model dùng log/xếp hạng, chỉ học trên train.
- Holder snapshot: chỉ dùng `quality ∈ {exact, approx}` (lệch ≤ 0,01% tổng cung). EVM: exact 62 / approx 5 / reject 7 trên 74 token. **Solana đã dựng lại 03/12 (17:27)**: A/B dùng được (exact + approx) train 19, validation 13, test 22 theo manifest (lượt trước ghi exact 39 / approx 1 / reject 25 trên 65 token; số mới thay thế). Bảng trên (train + validation, đếm lại từ `features.csv` dựng 03/12 17:27): holder Solana A+B 32/42 token (trước 26); model đã chạy lại với feature mới.
- Ví mới (fresh wallet): ví trong top 10 có hoạt động đầu tiên ≤ 7 ngày trước lần đầu nhận token (định nghĩa của nhóm, sinh viên duyệt 02/12; paper chỉ ghi "no prior blockchain history", ngưỡng > 30%).
- `docs/FEATURES.md` đã được duyệt 03/12 (chữ trên slide: "holder Solana đang được cập nhật" đã lỗi thời sau khi dựng lại 03/12 17:27).
- Nhóm C chỉ có volume–giá và trading graph, nên mô hình chấm nhóm C (slide 24) là bản chỉ dùng hai nhóm này.

Nguồn: `data/processed/features/features.csv` + `run.json` (127 token train + validation).

---

## Slide 20 — Kiểm chứng bộ đọc swap Solana

**Đối chiếu tự động (cổng 22/11, tiêu chí sửa 30/11):**
- 35 giao dịch ngày 29–30/11 trên 2 sàn (Raydium 8, PumpSwap 27), so với trades của GeckoTerminal (nguồn độc lập).
- Chiều + lượng: 33/35 trước khi sửa (2 giao dịch bị bỏ vì pool ghép meme với token khác SOL/USDC) → **35/35** sau khi sửa.
- Ví giao dịch trùng GeckoTerminal: 32/35.

**Kiểm tay 3 ca lệch ví (sinh viên xem Solscan 02/12):**
- 2 ca bộ đọc đúng: GeckoTerminal ghi ví trả phí hộ (relayer), còn người giao dịch thật là ví ký có số dư thay đổi.
- 1 ca bộ đọc sai: giao dịch arbitrage nhiều chặng, bộ đọc nhận nhầm **Meteora Pool Authority** (kho của pool khác) làm trader.
- Lỗi hệ thống: **2.951 swap / 30 pool** bị gán nhầm như vậy.

**Sửa và tác động:** nhận diện địa chỉ PDA (không nằm trên đường cong ed25519) → trader = ví ký. Giải mã lại từ cache (0 lần gọi mạng): trader đổi ở 13.718/604.506 swap A/B (2,3%); lượng và chiều không đổi; **wash trading giống từng byte**; LPI chỉ đổi số ví ở 3 ngày, vẫn 0 xác nhận.

**Bài học:** kiểm tay một mẫu nhỏ có thể lộ lỗi hệ thống lớn. Báo cáo ghi "đối chiếu tự động", không gọi là kiểm tra thủ công.

Nguồn: `validation/solana_swap_gate_gecko_2026-11-30*.csv`, `validation/solana_trader_manual_2026-12-02.csv`.

---

## Slide 21 — Mô hình trên validation: chưa vượt mức tăng giá

**Luôn nói kèm:** 27 token validation, 6 ca dương, mức nền PR-AUC 0,22, tập test chưa chạy. Mô hình dự đoán "sụp ≥ 80% trong 30 ngày", **không** phải "thao túng".

*Giải thích 3 tầng PR-AUC.* (1) Như trẻ 5 tuổi: xếp các bạn theo mức "nghi ngờ", xem các bạn thật sự có lỗi có đứng đầu hàng không. (2) Học thuật: diện tích dưới đường precision–recall; mức chuẩn ngẫu nhiên bằng tỷ lệ ca dương (6/27 = 0,22). (3) Đời thường: cô giáo xếp danh sách nghi vấn, điểm cao nếu người có lỗi nằm ở đầu danh sách.

**Cách làm:** logistic regression (L2, C = 0,3) và gradient boosting (100 cây, độ sâu 2) với siêu tham số cố định, không tinh chỉnh vì n quá nhỏ; gradient boosting lấy trung bình xác suất của 20 seed cố định (không chọn seed). Tiền xử lý chỉ fit trên train (log cho cột lệch đuôi, điền thiếu bằng trung vị, chuẩn hoá, cắt ±5, cột chỉ báo "thiếu cả nhóm"). Ngưỡng quyết định chọn bằng F1 trên dự đoán out-of-fold của train. Huấn luyện chỉ trên A + B của train (65 token, 19 ca dương).

**PR-AUC validation (CI bootstrap 95%):**

| Cách | PR-AUC |
|---|---|
| Cờ giá > +100% | 0,37 (0,12–0,68) |
| Mức tăng giá liên tục (không mô hình) | 0,75 (0,40–1,00) |
| Rule bản 1 | 0,19 (0,07–0,37) |
| Rule bản 2 | 0,52 (0,16–0,88) |
| Logistic regression | 0,80 (0,50–1,00) |
| Gradient boosting (trung bình 20 seed) | 0,69 (0,32–1,00) |

**Đọc thế nào (những câu được nói):**
- LR 0,80 so với mức tăng giá đứng một mình 0,75: chênh +0,06, CI −0,21 đến +0,30, tức **không phân biệt được**.
- LR hơn cờ nhị phân +0,43 (CI +0,20 đến +0,67) **chỉ vì so điểm liên tục với cờ 0/1**; nói ngay câu này cùng với con số.
- Kết luận: *chưa thấy 4 nhóm feature hành vi (trading graph, holder, thanh khoản, creator) thêm thông tin ngoài "giá đã tăng bao nhiêu". Mức tăng giá dự báo kết cục giá (sụp ≥ 80%), không phải bằng chứng thao túng.*
- Riêng nhóm B (token chọn ngẫu nhiên, không bị chọn theo mức tăng giá): validation 21 token, 4 ca dương; giá liên tục 0,76 (CI 0,25–1,00), LR 0,82 (CI 0,40–1,00); cùng hướng với toàn mẫu. Vì chỉ 4 ca dương nên chưa kết luận chắc.
- Ablation (RQ3): bỏ từng nhóm feature đều nằm trong nhiễu; chỉ nói được thận trọng rằng nhóm volume–giá (chứa mức tăng giá) mang nhiều tín hiệu nhất khi đứng một mình. Không xếp hạng các nhóm còn lại.
- Không tách chỉ số theo chuỗi (validation theo chuỗi: Base 1/4, Ethereum 1/8, Solana 4/15 ca dương).

**Cờ giá báo nhầm đến đâu (RQ4):** trên 92 token A + B có nhãn, luật giá > +100% gắn 27 token: 16 sụp thật, 11 không (≈ 41% báo nhầm); riêng validation 4/9.

**Hạn chế phải nói:** CI chỉ phản ánh sai số lấy mẫu của validation với mô hình cố định, không gồm dao động do train nhỏ (65 token); train có nhãn chồng lấn thời gian nên CV trong train không dùng làm bằng chứng ngoài mẫu; Base thiếu một số cột creator, Solana thiếu holder/thanh khoản nên mô hình có thể học "chuỗi nào" qua cột chỉ báo thiếu (thử riêng: chỉ ba biến giả chuỗi chỉ xếp hạng ngang mức nền, và bỏ hai cột creator gần như biến giả chuỗi không làm LR kém đi). Nhãn âm gồm cả token gần như ngừng giao dịch trong cửa sổ nhãn.

**Gợi ý nói (≈ 1 phút):** "Mô hình logistic regression đạt 0,80 trên validation, nhưng chỉ xếp token theo mức giá đã tăng bao nhiêu đã đạt 0,75, và hai số này không khác nhau về thống kê. Với 27 token và 6 ca dương em không dám kết luận feature hành vi giúp được. Test chưa chạy."

Nguồn: `docs/MODEL.md` Mục 4, 4.1, 5, 6; `data/processed/model/metrics.json`, `ablation.csv`, `predictions.csv`; review `docs/reviews/REVIEW_model_round2.md`.

---

## Slide 22 — Rule score: cờ theo trực giác bị ngược chiều

*Rule score 3 tầng.* (1) Như trẻ 5 tuổi: mỗi dấu hiệu đáng ngờ được cộng vài điểm, dấu hiệu "yên tâm" bị trừ điểm, cộng lại ra một con số. (2) Học thuật: logistic regression L2 trên các cờ nhị phân, hệ số quy ra điểm nguyên, điểm = tổng điểm cờ bật, kẹp [0, 100]. (3) Đời thường: bảng điểm xét vay ngân hàng ("có nợ xấu +30, thu nhập ổn định −20").

**Bản 1 (11 cờ đặt theo trực giác, trọng số tổng 100, đặt trước khi xem validation):** top-10 holder > 30%, ví mới > 30%, ngày wash/LPI xác minh bằng swap, ngày qua sàng lọc wash/LPI, giảm ≥ 80% từ đỉnh, price impact lệnh 100 USD > 10%, thanh khoản < 5.000 USD, creator bán ra, ... Kết quả validation **dưới mức nền**: PR-AUC 0,19 < 0,22 (train 0,25 so với nền 29%). Đây là **kết quả âm**, báo đúng như đo được. Lý do (giả thuyết, chưa kiểm chứng): token đã chết hoặc thanh khoản cạn thì không còn gì để giảm thêm 80%; trên train, các cờ "thanh khoản thấp", "price impact cao", "đã giảm ≥ 80% từ đỉnh", "top-10 tập trung" đều có tỷ lệ sụp **thấp hơn** nền (p từ 0,12 đến 0,40, chưa hiệu chỉnh đa phép thử). Cờ wash/LPI xác minh bằng swap gần như không bật (0–1 token), nên 25/100 điểm hầu như không bao giờ được cộng.

**Bản 2 (scorecard, cờ và điểm chọn chỉ trên train, 65 token, nền 29,2%):**

| Cờ | Loại | Token có cờ (sụp) | Lift | Điểm |
|---|---|---:|---:|---:|
| Giá > +100% trước cutoff | giá | 18 (12) | 2,15 | +72 |
| LPI pha 1 (sàng lọc theo nến) | giá | 6 (4) | 1,96 | +28 |
| Đã giảm ≥ 80% từ đỉnh | giá | 14 (2) | 0,55 | −27 |
| Thanh khoản < 5.000 USD | hành vi | 19 (3) | 0,58 | −20 |
| Top-10 holder > 30% | hành vi | 23 (5) | 0,76 | −18 |
| Price impact lệnh 100 USD > 10% | hành vi | 16 (2) | 0,49 | −16 |

Cách chọn: giữ cờ có ≥ 5 token mang cờ, |ln lift| ≥ ln 1,25, hướng lift không đảo giữa nửa sớm và nửa muộn của train, lift co về nền, tối đa 6 cờ; LR L2 (C = 0,5) → điểm nguyên; ngưỡng chọn trên điểm out-of-fold của train. Mã nguồn thiết kế: `src/memecoin/model/rule_score_v2.py`.

**Những câu được nói về bản 2:**
- PR-AUC validation 0,52 (CI 0,16–0,88), nền 0,22.
- **Thiết kế sau khi đã xem validation của bản 1**; cờ, điểm, ngưỡng chọn trên train; vì vậy số validation của bản 2 chỉ là dấu hiệu tham khảo, kết luận thuộc về tập test.
- **72/100 điểm đến từ cờ giá**; trên validation, "trung bình trở lên" trùng cờ giá ở 26/27 token. Bản 2 thực chất gần với baseline cờ giá, **không phải detector hành vi**.
- **Không còn cờ hành vi nào cộng điểm** (LPI pha 1 là bộ lọc từ nến, không phải bằng chứng ví/pool/giao dịch); ràng buộc "mức cao cần ≥ 1 cờ hành vi dương" không bao giờ thoả nên mức "cao" rỗng, chỉ mức "trung bình" mang thông tin.
- Điểm âm của cờ thanh khoản/holder/price impact chưa được kiểm tay; không diễn giải là "thanh khoản thấp làm giảm rủi ro".

**Gợi ý nói:** "Bản 1 theo trực giác tệ hơn đoán ngẫu nhiên, nên nhóm để lại làm kết quả âm. Bản 2 chọn cờ trên train thì khá hơn, nhưng em nói thẳng là 72 trên 100 điểm đến từ cờ giá nên nó chỉ là baseline giá được sắp xếp lại, không phải bằng chứng hành vi."

Nguồn: `docs/MODEL.md` Mục 3, 4, 9; `data/processed/model/rule_v2_flags.csv` (mọi cờ ứng viên và lý do giữ/loại), `metrics.json` khối `rule_score_v2`.

---

## Slide 23 — Dấu hiệu có báo trước việc sụp giá không?

*Lead time 3 tầng.* (1) Như trẻ 5 tuổi: trời có mây đen trước cơn mưa mấy ngày. (2) Học thuật: lead = ngày sụp − ngày xuất hiện dấu hiệu đầu tiên (≤ cutoff), tính theo ngày UTC. (3) Đời thường: tiệm nail vắng khách và đổi bảng giá bất thường vài tuần trước khi đóng cửa. *Kiểm định Fisher exact:* so tỷ lệ "có dấu hiệu" giữa ca sụp và ca không sụp mà không bị đánh lừa khi số ca quá ít (bảng 2×2, hai phía).

**Mẫu:** A + B, cutoff trong train + validation, có nhãn: 92 token, 25 ca dương (27,2%). Dấu hiệu chỉ lấy dữ liệu ≤ cutoff. Sự kiện sụp = ngày đầu tiên trong (cutoff, cutoff + 30] có giá đóng ≤ 20% giá cutoff (hoặc rug pull xác nhận nếu sớm hơn; 1 ca Ethereum có cả hai trong cùng ngày).

| Dấu hiệu (≤ cutoff) | Ca sụp: có / không | Ca không sụp: có / không | Fisher p |
|---|---|---|---|
| Wash: sàng lọc theo nến | 1 / 24 | 4 / 63 | 1,00 |
| LPI pha 1 (A + B) | 6 / 19 | 3 / 64 | 0,011 |
| – chỉ nhóm A (n = 18) | 4 / 7 | 1 / 6 | 0,60 |
| – chỉ nhóm B (n = 74) | 2 / 12 | 2 / 58 | 0,16 |
| Pump & dump trước cutoff (n = 90, 2 token thiếu nến giờ) | 7 / 18 | 14 / 51 | 0,58 |
| Top-10 holder > 30% (n = 69) | 6 / 8 | 23 / 32 | 1,00 |

Wash xác minh bằng swap: 0/25 ca sụp và 2/67 ca không sụp có sự kiện (p = 1,00). LPI xác nhận bằng swap (pha 2): 0 ca ở cả hai nhóm, không tính được p.

**Đọc thế nào:**
- **Từ cutoff đến sụp:** trung vị 9 ngày (khoảng 1–28); 10/25 ca sụp trong 7 ngày đầu, 18/25 trong 14 ngày đầu.
- **Dấu hiệu chỉ có trước cutoff 2–6 ngày** (LPI pha 1: trung vị 5; pump & dump: trung vị 3, khoảng 1–6), và **ca không sụp có cờ cũng cách cutoff 5–6 ngày (LPI) và 0–5 ngày (pump & dump)**: không khác ca sụp. Phần lớn "lead" 13–17 ngày là quãng cutoff → sụp, không phải dấu hiệu đến sớm; vì vậy không dùng con số "8–24 ngày" như thời gian báo trước.
- **LPI pha 1 mất ý nghĩa khi tách nhóm A/B**: bản thân việc thuộc nhóm A đã tách ca sụp/không sụp mạnh hơn (11/25 so với 7/67, p = 0,0008). Chưa tách được tín hiệu LPI khỏi "token đã tăng mạnh trước cutoff". Và cả 9 ngày gắn cờ LPI pha 1 đều bị pha 2 (swap) bác (lệnh mua 50–64%, 19–2.335 ví so với ngưỡng ≥ 90% và ≤ 10 ví): dấu hiệu duy nhất có p < 0,05 là cờ theo giá mà chính phép xác minh của paper đã bác.
- Chỉ 13/25 ca sụp có ít nhất một trong ba dấu hiệu giá/volume; 19/65 ca không sụp (xét được) cũng có.
- **Đa kiểm định:** 8 phép tính p không hiệu chỉnh (slide ghi 8; file nguồn liệt kê 7 phép chính + dòng gộp); Bonferroni cho LPI pha 1 là 0,011 × 7 = 0,078. Chỉ là gợi ý, không phải kiểm định có sức mạnh.
- **Thiên lệch cấu trúc:** cửa sổ nến bắt đầu 26/05 (giới hạn 180 ngày) và token cần ≥ 7 ngày giao dịch trước cutoff nên phần "dấu hiệu → cutoff" bị chặn trên.

**Claim viết lại (dùng trong báo cáo):** dữ liệu chưa cho thấy dấu hiệu nào báo trước sụp một cách phân biệt được; không đủ để khẳng định một lead time cụ thể. Dấu hiệu nhất quán với rủi ro nhưng không đủ để kết luận hành vi.

**Gợi ý nói:** "Trung vị 9 ngày từ cutoff đến sụp, nhưng dấu hiệu chỉ xuất hiện 2–6 ngày trước cutoff và cũng xuất hiện ở các token không sụp. LPI có p bằng 0,011 nhưng biến mất khi tách nhóm A và B, và pha 2 bác cả 9 ngày. Nên nhóm chỉ nói là gợi ý, không phải bằng chứng."

Nguồn: `docs/LEAD_TIME.md` Mục 3–4; `data/processed/lead_time/signals_2x2.csv`, `signals_2x2_by_group.csv`, `collapse_distribution.csv`, `lead_times.csv`, `run.json`.

---

## Slide 24 — Báo nhầm (RQ4) và độ nhạy

**Luật "giá > +100%" (baseline ngây thơ).**
- Gắn cờ 27 token A + B (train + validation): **16 sụp, 11 không sụp** (precision 59%, tức khoảng **41% báo nhầm**). Theo nhóm: A 18 cờ (11 sụp, 7 không); B 9 cờ (5 sụp, 4 không). Train 12/18 sụp; **validation 4/9**.
- Giá tăng chỉ là bối cảnh/bộ lọc sàng lọc, không phải nhãn (AGENTS Mục 12).

**Nhóm C (33 token tham chiếu train + validation, chỉ có volume–giá và trading graph).**
- **0/33 sụp ≥ 80%** trong 30 ngày sau cutoff.
- Mô hình LR (chỉ dùng vp + tg, fit trên A + B train) gắn mức "cao" **9/33** token C (27%); so với 8/27 trên A + B validation cùng bản mô hình. Baseline giá chỉ gắn 1/33 vì token lâu đời hiếm khi tăng > 100% trong 7 ngày.
- Wash: 3/28 token C có swap có dấu hiệu wash (xác nhận bằng swap).
- **Chưa kiểm tay** nên chưa gọi là "báo nhầm": token C bị gắn cao có thể là market maker hợp lệ hoặc có hành vi thật. Theo PLAN 4.1 (sửa 20/11): 9 token C này **bắt buộc** nằm trong mẫu kiểm tay (slide 28); hợp lệ thật mới tính false positive, có dấu hiệu thao túng thì ghi riêng. Bản rule score bản 2 không chấm được nhóm C ở mức "cao" (mức "cao" rỗng).

**Độ nhạy.**
- **Bộ lọc "còn hoạt động tại cutoff"** (volume trung bình 7 ngày, ngưỡng $100 / $1.000 / $10.000) trên tập sàng lọc 1.173 token có cutoff: tỷ lệ ca dương gộp **10% / 15% / 24%** (Ethereum 25,5% / 32,5% / 41,4%; Base 17,9% / 29,2% / 46,2%; Solana 7,7% / 11,3% / 19,1%). Số token đạt: 563 / 368 / 201 trên 1.173. Nhãn **phụ thuộc rõ vào ngưỡng lọc**; mọi kết quả mô hình phải ghi kèm ngưỡng $1.000. Trên chính mẫu A + B (tập con): $1.000 → 25/92 = 27,2%; $10.000 → 23/62 = 37,1% (không phải mẫu chọn lại).
- Hai cách giải thích chưa phân định: (i) ngưỡng thấp giữ token gần chết nên khó rơi thêm 80%; (ii) token volume thấp có ít nến trong cửa sổ nhãn (trung vị 6 nến ở dải < $100, 24 nến ở dải ≥ $10.000), nên ít cơ hội ghi nhận mức giảm.
- **Nhãn biến thể "im lặng ≥ 14 ngày"** (dương nếu nhãn chính dương hoặc có đoạn ≥ 14 ngày liên tiếp không có nến trong cửa sổ nhãn): **4/92 token đổi nhãn** (train 2, validation 2; Base 3, Solana 1; cả 4 đều nhóm B), tỷ lệ dương **27,2% → 31,5%**; chấm lại bằng nhãn biến thể thì thứ tự các cách không đổi (giá liên tục và LR cao nhất, rule bản 1 thấp nhất). Target chính giữ nguyên. 4 token này vào mẫu kiểm tay; im lặng có thể chỉ là token chết tự nhiên, không nói là rug pull.
- Độ nhạy target 70% / 90% (tỷ lệ dương 35,9% / 15,2%); độ nhạy ngưỡng wash/LPI xem slide 17–18.

**Gợi ý nói:** "Luật giá gắn nhầm khoảng 41% token. Nhóm C không có token nào sụp nhưng mô hình vẫn gắn cao 9 token; em chưa gọi đó là báo nhầm vì còn phải kiểm tay. Nhãn cũng nhạy với ngưỡng 'còn hoạt động', nên nhóm báo kèm ngưỡng."

Nguồn: `docs/MODEL.md` Mục 5, 7, 10; `docs/ACTIVE_FILTER_SENSITIVITY.md` Mục 2–4 (`data/processed/active_filter/`); `data/processed/model/group_c_scores.csv`, `label_silent14_flips.csv`.

---

## Slide 25 — Mục 04: Đánh giá và kế hoạch

(Slide chuyển mục.)

---

## Slide 26 — Khó khăn chính và cách đã xử lý

Slide rút gọn thành bảng 8 dòng; **chi tiết đủ 5 nhóm (A. nguồn dữ liệu, B. chọn mẫu, C. đọc on-chain, D. vận hành, E. phương pháp) ở mục "Khó khăn chính và cách nhóm đã xử lý" cuối file này.** Mọi thay đổi tham số đều do sinh viên duyệt và ghi trong PLAN/LOG.

| Khó khăn (đo được) | Nhóm đã đổi gì | Mục chi tiết |
|---|---|---|
| Dune free không chạy query/API | Tự viết bộ thu từ log on-chain, nguồn miễn phí, raw bất biến + SHA-256 | A1 |
| Base: mất gói free → Builder → 503 từ 01/12 | dRPC (100 block/lần, 20 ngày mẫu); phần Base còn thiếu để sau | A2, A3 |
| RPC Solana: ~33 ngày cho 1 triệu giao dịch | Chuyển sang Helius; dùng gần hết 1 triệu credit | A4 |
| 89% token Solana đã sụp trước cutoff | Chỉ nhận token còn hoạt động (sửa PLAN 13/11) | B2 |
| Phần lớn pool EVM không đủ 7 ngày giao dịch | Lọc trước bằng log Swap, nâng trần; mẫu 186/300, không nới ngưỡng | B3 |
| Bộ đọc Solana gán nhầm 2.951 swap | Kiểm tay 3 ca → tìm lỗi → sửa; kết quả wash không đổi | C2 |
| Tài liệu PumpSwap sai (dự trữ ảo ≠ 0 ở 17/41 pool) | Ước lượng dự trữ ảo từ số dư trước/sau swap | C5 |
| Ổ đĩa đầy giữa lượt thu (raw 41 GB) | Nén còn 5,8 GB, kiểm đúng SHA từng file | D1 |

**Gợi ý nói (≈ 30 giây, chỉ chọn 2–3 dòng):** nhấn mạnh hai dòng đổi kết quả: lọc token còn hoạt động (nếu không lọc, nhãn chỉ đo token đã chết) và lỗi bộ đọc Solana tìm ra từ việc kiểm tay 3 ca. Phần còn lại nhắc "có trong báo cáo".

---

## Slide 27 — Điểm mạnh và hạn chế hiện tại

**Điểm mạnh.**
- Mẫu gồm cả pool đã chết (khám phá từ log tạo pool) → giảm survivorship bias.
- Chống rò rỉ tương lai: cutoff từng token, temporal split, test tự động.
- Kiểm chứng độc lập: mỗi bước quan trọng được một agent khác tính lại số trước khi dùng (2 vòng review cho mô hình); raw bất biến + SHA-256; chạy lại offline cho kết quả giống từng byte.
- Báo cả kết quả âm: rule bản 1 dưới mức nền; mô hình chưa vượt mức tăng giá liên tục; wash/LPI hiếm.

**Hạn chế.**
- 186/300 token; Base không có nhóm A; validation chỉ 27 token, **6 ca dương** → CI rất rộng, không tách theo chuỗi.
- Wash/LPI hiếm (2 ngày wash, 0 LPI xác nhận); **feature hành vi chưa vượt mức tăng giá**.
- Swap chỉ 7 ngày trước cutoff, 1 pool/token (bỏ sót wash ở pool khác); swap chưa quy đổi USD; Solana chỉ gồm token tốt nghiệp pump.fun; EVM chưa đọc Slipstream; trader EVM là `tx.from`.
- Base thiếu creator/ví mới và swap nhóm C (Blockscout Base 503); holder thiếu không ngẫu nhiên; holder Solana đã dựng lại 03/12 (số mới, xem slide 19); ví CEX chưa được loại khỏi xếp hạng holder.
- Rule bản 2 thiết kế sau khi đã xem validation bản 1; nhãn âm lẫn token ngừng giao dịch.

**Mức tin cậy của kết luận (chữ trên slide).**
- *Chắc chắn:* pipeline và chỉ báo tái lập được, qua 2 vòng review.
- *Gợi ý:* kết quả validation (n nhỏ).
- *Chưa có:* kết quả test (chạy 1 lần sau khi chốt cấu hình) và precision thực tế (kiểm tay).

Nguồn: `docs/MODEL.md` Mục 8; `docs/INDICATORS_WASH.md`; `docs/INDICATORS_LPI_OUTCOMES.md`.

---

## Slide 28 — Kiểm tra thủ công: thiết kế

*Kiểm tra thủ công 3 tầng.* (1) Như trẻ 5 tuổi: máy báo "bạn này đáng ngờ", người thật ra xem lại bằng chứng rồi quyết định. (2) Học thuật: gán nhãn có phân tầng theo codebook, đo độ đồng thuận giữa hai người (Cohen's kappa) và độ nhất quán với chính mình, rồi tính precision thực tế của từng chỉ báo. (3) Đời thường: kiểm hàng ngẫu nhiên có chọn cả lô nghi ngờ lẫn lô "có vẻ sạch".

**Mẫu 65 ca (train + validation), 65 token, sinh lại 03/12 tối từ model mới (seed 2026), đã đóng băng** — các tầng (chỉ người phân tích thấy):

| Tầng | Số ca | Ý nghĩa |
|---|---:|---|
| Dương mạnh (`strong_positive`) | 13 | sự kiện chỉ báo xác nhận |
| Pha 2 bác (`phase2_rejected`) | 5 | qua pha 1, bị pha 2 bác |
| Gần ngưỡng (`near_threshold`) | 8 | chưa xác minh, gần ngưỡng, độ nhạy |
| Âm (`negative`) | 10 | A/B sạch, không tăng > 100% |
| Tăng mạnh nhưng không cờ (`rise_low_risk`) | 9 | tìm bỏ sót / token hợp lệ |
| Theo điểm LR (`lr_high_no_flag` 3 + `lr_low_flagged` 4) | 7 | LR và chỉ báo bất đồng |
| Token C bị LR gắn cao (`c_lr_high`) | 9 | **bắt buộc**, đo báo nhầm |
| Token đổi nhãn im lặng 14 ngày (`label_flip`) | 4 | **bắt buộc** |
| **Tổng** | **65** | |

Theo chuỗi: Solana 24, Ethereum 23, Base 18. Theo nhóm: A 12, B 40, C 13. Ca chung (25) gồm cả 4 ca wash xác nhận, ca rug xác nhận và 6/9 token C điểm cao.

**Cách gán nhãn (2 người).**
- Mỗi người **20 ca riêng + 25 ca chung** = 45 ca; hai người gán **độc lập** (file mù).
- **Cohen's kappa** tính trên 25 ca chung (nhãn lượt 1).
- **Gán lại 20% số ca** của mỗi người (9 ca) sau ≥ 3 ngày, không xem nhãn cũ, để đo nhất quán với chính mình.
- Nhãn: {clear, possible, legit, unclear} theo `docs/ANNOTATION_CODEBOOK.md`; ca chung bất đồng họp thống nhất vào `consensus.csv`.
- Ước lượng (review Fable): lượt 1 khoảng 8–11 giờ/người, tổng 10–14 giờ/người; lượt 1 phải xong trước 14/12. Gán lại 20% dùng file riêng sinh sau lượt 1 (`make_relabel_files.py`), không thấy nhãn cũ.

**Hồ sơ bằng chứng.** 65 hồ sơ trung lập (`validation/dossiers/<sample_id>.md`): nến ngày/giờ, ví giao dịch qua lại (top 10 ví, độ cân bằng mua/bán), thanh khoản (Mint/Burn), holder tại cutoff khi có, creator, link explorer. **Không ghi tầng, kết luận của rule hay điểm model**, và không suy đoán ai đứng sau ví. File mù chỉ có `sample_id, chain, token, pool, question, event_day, facts, links, dossier`. Hạn chế của hồ sơ: 46/65 hồ sơ có ít nhất một mục thiếu (Solana không có sự kiện LP, pool V3/V4 không có token LP, holder thiếu/không đạt ở 25 ca gồm 9 token C, swap không phủ cửa sổ ở 12 ca); hồ sơ đã sinh lại sau khi holder Solana dựng lại (03/12 tối) và **đã đóng băng** (sha256 đầu vào trong `dossiers_meta.json`); mục thanh khoản ghi rõ dữ liệu LP dừng ở cutoff.

**Báo cáo precision.** Precision từng chỉ báo báo **2 mức**: `strict` (chỉ clear) và `loose` (clear + possible), thêm mức `lower` (unclear tính là không có dấu hiệu); tách nhóm A/B và C. Chỉ báo dưới 5 ca ghi **"không ước lượng được"**: LPI xác nhận (0 ca), rug pull xác nhận (1 ca), wash A/B (4 ca). Lưu ý: điểm LR của train là in-sample, nên tầng theo LR chỉ là cách chọn ca để xem, không phải ước lượng hiệu năng. Đây là kiểm tra thủ công thật, khác "đối chiếu tự động" ở slide 20.

**Lịch:** gán nhãn **07–15/12**, trong dòng lịch 10–17/12 của PLAN (cổng ✋ 17/12).

**Gợi ý nói:** "Mẫu 65 ca chọn theo tầng, không chọn ngẫu nhiên: cả ca máy báo mạnh, ca gần ngưỡng, ca âm, token tăng mạnh nhưng máy bỏ sót, và bắt buộc 9 token hợp lệ bị mô hình gắn cao. Hai người gán độc lập 25 ca chung để tính kappa; hồ sơ không tiết lộ kết luận của máy."

Nguồn: `validation/README_manual_validation.md`; `validation/sample_meta.json` (`by_stratum`, `allocation_stratum_x_assigned`, `by_chain`, `by_group`, `relabel_count`); `docs/ANNOTATION_CODEBOOK.md`.

---

## Slide 29 — Kế hoạch đến 27/12 và câu hỏi xin ý kiến

**Kế hoạch còn lại (chữ trên slide):**

| Thời gian | Việc | Điểm dừng |
|---|---|---|
| 06–08/12 | Sửa theo góp ý; viết file chốt cấu hình (feature, model, ngưỡng, nhãn) để sinh viên duyệt | trước khi chạy test |
| 07–15/12 | Hai người gán nhãn 65 ca, tính kappa; gán lại 20% sau ≥ 3 ngày | ✋ 17/12 |
| 09–10/12 | Chạy test **1 lần** (cổng 13/12: test ≥ 10 ca dương) | ✋ 13/12 |
| 14–25/12 | Báo cáo tiếng Anh (IEEE hai cột), hình, slide | ✋ 25/12 |
| 26–27/12 | Dự phòng, nộp | |

Ghi chú: trước khi chạy test phải xong 3 việc: holder Solana (đã xong 03/12) kéo theo chạy lại hồ sơ kiểm tay; chốt cấu hình bằng văn bản; sinh viên duyệt. Nếu test có dưới 10 ca dương: không kết luận theo từng chuỗi, báo khoảng tin cậy và số ca thật. Nếu trễ: cắt theo thứ tự LPI pha 2 → hướng mở rộng → walk-forward; **không cắt** wash trading, temporal split, kiểm tra thủ công.

**Câu hỏi xin ý kiến thầy (chữ trên slide):**
1. Mẫu 186 token (dưới 300) có chấp nhận được nếu báo cáo rõ phễu và lý do?
2. Kết quả "feature hành vi chưa vượt mức tăng giá" có trình bày như một phát hiện được không?
3. Kiểm tay 65 ca, 2 người, 25 ca chung có đủ?
4. Báo cáo theo IEEE hai cột tiếng Anh có đúng yêu cầu?

Nguồn: `docs/PLAN.md` Mục 7–8; `validation/README_manual_validation.md`.

---

## Slide 30 — Tóm tắt

**3 điều cần nhớ về đề tài (chữ trên slide):**
1. Tái lập wash trading và LPI của Mongardini & Mei trên 186 token năm 2026 (Base, Ethereum, Solana), chỉ từ dữ liệu công khai, gồm cả pool đã chết.
2. Trên validation (27 token, 6 ca dương), mức tăng giá trước cutoff dự báo sụp gần bằng model (0,75 so với 0,80, không phân biệt được); feature hành vi chưa thêm thông tin; wash/LPI rất hiếm.
3. Còn lại: chạy test một lần sau khi chốt cấu hình và kiểm tay 65 ca để đo precision thực tế.

Mọi kết quả là dấu hiệu / rủi ro, không phải kết luận lừa đảo. "Giá tăng mạnh" không bao giờ là nhãn.

**Bổ sung để trả lời:**
- Nhãn sụp ≥ 80% có tỷ lệ 27,2% (25/92), đủ để học; nhưng ca dương ở validation chỉ 6 nên mọi so sánh nằm trong nhiễu.
- Ba phát hiện âm/thận trọng nên nói chủ động: (i) rule score bản 1 dưới mức nền; (ii) mức tăng giá đứng một mình ngang mô hình; (iii) LPI pha 1 không tách khỏi nhóm A và pha 2 bác 9/9 ngày.
- Mô hình chỉ dự báo kết cục giá, không kết luận thao túng; bằng chứng hành vi phải đến từ ví, pool, giao dịch (kiểm tay).

---

## Slide 31 — Xin cảm ơn

Câu hỏi và thảo luận. Mã nguồn: github.com/UIT24521892/NT547_memecoin-.

---

## Slide 32 — Tài liệu tham khảo

1. A. M. Mongardini, A. Mei. A Midsummer Meme's Dream: Investigating Market Manipulations in the Meme Coin Ecosystem. USENIX Security, 2026. Artifact: doi.org/10.5281/zenodo.17830943.
2. F. Victor, A. M. Weintraud. Detecting and Quantifying Wash Trading on Decentralized Cryptocurrency Exchanges. WWW, 2021.
3. M. La Morgia et al. A Game of NFTs: Characterizing NFT Wash Trading in the Ethereum Blockchain. ICDCS, 2023.
4. F. Cernera et al. Token Spammers, Rug Pulls, and Sniper Bots. USENIX Security, 2023.
5. J. Xu, B. Livshits. The Anatomy of a Cryptocurrency Pump-and-Dump Scheme. USENIX Security, 2019.
6. H. Adams, N. Zinsmeister, D. Robinson. Uniswap v2 Core (whitepaper), 2020.

Nguồn dữ liệu: GeckoTerminal, Blockscout (gói Builder do Blockscout tài trợ), Helius, dRPC; thu 11–12/2026.

---

## Khó khăn chính và cách nhóm đã xử lý (10/2026 → 03/12/2026)

> Tổng hợp từ `docs/LOG.md` và `MEMORY.md`, chỉ giữ những khó khăn làm **đổi kế hoạch hoặc đổi kết quả**. Mỗi dòng ghi: chuyện gì xảy ra (có số đo) → nhóm đã đổi gì → còn lại gì. Thay đổi nào đụng tới tham số của PLAN đều do sinh viên quyết định và được ghi ngày trong PLAN/LOG.

### A. Truy cập dữ liệu: nguồn miễn phí thay đổi liên tục

| # | Khó khăn (số đo, ngày) | Nhóm đã đổi gì | Còn lại |
|---|---|---|---|
| A1 | **Dune bản free không chạy được query hay API** (kiểm 06/11), trong khi paper dựa vào Dune để lấy swap có địa chỉ ví | Bỏ Dune, tự viết bộ thu (collector) đọc log on-chain từ Blockscout, dRPC, Helius và nến GeckoTerminal; mọi lời gọi có cache, retry, giới hạn tốc độ, lưu raw bất biến + SHA-256 | Khối lượng công việc thu dữ liệu lớn hơn nhiều so với dự tính |
| A2 | **Base bị Blockscout bỏ khỏi gói free từ 01/10** (HTTP 402); Blockscout không key bị Cloudflare chặn (403, 12/11) | Base chuyển sang dRPC: chỉ đọc được ~100 block/lần, ~1,9 lần/giây (12/11) → viết gộp truy vấn nhiều factory trong 1 lần gọi (HTTP 30 → 10 trên 1.000 block); Base chỉ quét **20 ngày chọn ngẫu nhiên** thay vì toàn kỳ | Danh sách Base là mẫu theo ngày, không phải toàn kỳ |
| A3 | Blockscout **tài trợ gói Builder 2 tháng** (17/11) rồi **tắt Base từ 01/12** (HTTP 503 "upstream", Blockscout xác nhận chủ động tắt để đồng bộ DB, chưa hẹn ngày; kiểm lại 03/12 vẫn 503) | Base chuyển hẳn sang Blockscout khi có Builder (18/11); khi Base 503 thì giữ dữ liệu A/B đã thu đủ, để phần thiếu vào báo cáo sau | Thiếu swap nhóm C Base (7 token) và creator/ví mới Base (27 token); phải ghi công Blockscout trong báo cáo |
| A4 | **Solana qua RPC công khai quá chậm:** đo 10 lần gọi / 28,42 giây (≈ 0,35 lần/giây) → 1 triệu giao dịch cần ~33 ngày | Chuyển sang Helius `getTransactionsForAddress` (lọc theo ngày, 100 giao dịch/lần), cổng Helius 15/11 đạt; Solana giữ mức 1 | Quota 1 triệu credit/tháng: đã dùng gần hết cho swap và holder |
| A5 | **GeckoTerminal:** chỉ trả 180 ngày gần nhất (401 khi hỏi xa hơn); thử 20 lần/phút thì 89/180 lần bị 429, thực tế chỉ ~10 lần/phút (13/11) | Thu nến **2 đợt** (12–20/11 và từ 23/11, ghi thêm, không sửa dữ liệu cũ); mọi tiến trình dùng chung một khoá nhịp để không vượt giới hạn | Cửa sổ thời gian của đồ án bị khoá trong 06–11/2026 |

### B. Sàng lọc và chọn mẫu: thực tế khác hẳn kế hoạch

| # | Khó khăn | Nhóm đã đổi gì | Còn lại |
|---|---|---|---|
| B1 | **Survivorship bias:** danh sách token "đang giao dịch" sẽ thiếu token đã rug | Khám phá pool từ **log tạo pool** (factory V2/V3/V4, Aerodrome; Solana: lệnh Migrate của pump.fun xác nhận bằng CPI) → 173.135 pool ứng viên, gồm cả pool đã chết | Solana chỉ phủ token tốt nghiệp pump.fun; EVM chưa đọc Slipstream |
| B2 | **Token Solana chết ngay sau khi ra mắt:** đo 12/11, **89% token đã sụp ≥ 80% từ đỉnh trước cutoff**, nên nhãn "sụp trong 30 ngày" thực chất đo token đã chết | Sinh viên chọn (13/11) **chỉ nhận token còn hoạt động tại cutoff** (volume TB 7 ngày ≥ $1.000; sửa PLAN 4.1). Bằng chứng: 62 token không còn hoạt động có 0 ca sụp, nghĩa là không lọc thì model chỉ học "token đã chết chưa". Tỷ lệ ca dương Solana mẫu sơ bộ từ 3/28 lên 6/28 | Kết quả chỉ áp cho "token đã sống qua tuần đầu"; độ nhạy $100/$10.000 cho thấy tỷ lệ nhãn phụ thuộc ngưỡng (10% / 15% / 24%) |
| B3 | **EVM: phần lớn pool mới không giao dịch đủ 7 ngày.** Ethereum chỉ ~0,7% token đủ điều kiện sau 925 pool; Base 5.052 pool đầu chỉ cho 7 token B, 0 token A (97% pool không đủ 7 ngày) | Viết **bộ lọc trước bằng log Swap** (0 loại nhầm / 175 pool kiểm tra, ~60 pool/phút) để không tốn lượt GeckoTerminal; nâng trần sàng lọc: Ethereum 5.000 → 10.000, Base → 30.000 pool (sinh viên đồng ý 13/11, 18/11) | Hết trần vẫn thiếu: **mẫu thật 186/300 token**, Base không có token nhóm A. Theo PLAN: báo số thật, **không nới ngưỡng ×2, không bù token khác** |
| B4 | **Lỗi rò rỉ tương lai bị test bắt được:** trường đếm ngày giao dịch tính cả ngày sau cutoff (12/11) | Sửa chỉ đếm tới cutoff; thêm test chống rò rỉ cho mọi bước chọn mẫu | Ý thức "mọi thứ ≤ cutoff" trở thành quy tắc kiểm tra tự động |

### C. Đọc dữ liệu on-chain: tài liệu và thực tế không khớp

| # | Khó khăn | Nhóm đã đổi gì | Còn lại |
|---|---|---|---|
| C1 | **Base ~82–90% pool mới là Uniswap V4** (dùng PoolManager chung, không có địa chỉ pool riêng), PLAN ban đầu chỉ có V2/V3 | Thêm đọc V4 (sự kiện `Initialize`, `Swap` của PoolManager, pool id 32 byte) cho cả danh sách pool lẫn swap | Pool V4 không có trang explorer riêng, khó kiểm tay |
| C2 | **Solana không có bảng swap sẵn;** bộ đọc thử đầu chỉ hiểu Raydium | Viết bộ đọc **so số dư trước/sau** không phụ thuộc sàn. Cổng 22/11 ("kiểm tay ≥ 20 giao dịch") không làm kịp → sửa tiêu chí (30/11, sinh viên đồng ý) thành đối chiếu tự động với GeckoTerminal: **35/35** về chiều và lượng. Kiểm tay 3 ca lệch ví tìm ra **lỗi hệ thống**: nhận nhầm kho của pool khác (Meteora Pool Authority) làm trader ở **2.951 swap / 30 pool** → sửa bằng nhận diện địa chỉ PDA, giải mã lại từ cache | Báo cáo ghi "đối chiếu tự động", không gọi là kiểm tra thủ công |
| C3 | **Token sôi động vượt trần 10.000 swap**, phần thiếu rơi đúng vào các ngày sát cutoff | Đổi cách đếm sang swap thật, **đọc từ cutoff lùi về**; đo lại vẫn thiếu → nâng trần lên **50.000** (20/11) | Còn 1–2 token chạm trần (`swaps_partial`) |
| C4 | **Dựng holder tại cutoff khó:** EVM có token số dư âm hoặc số dư đổi mà không có `Transfer` (cơ chế chưa xác minh); Solana: lệnh `Transfer` cổ điển không ghi mint nên sót chuyển ví → ví | Đặt chuẩn chung **lệch ≤ 0,01% tổng cung** (sinh viên quyết 01/12), token lệch thì để trống feature, không "sửa cho khớp"; Solana chỉ làm Token-2022; nâng trần lịch sử Helius 60.000 → 450.000 giao dịch (03/12, dùng hết credit) | Token thiếu holder **không ngẫu nhiên** (thường là token giao dịch dày nhất) |
| C5 | **Thanh khoản pool V3/V4/PumpSwap không theo x·y = k;** tài liệu PumpSwap ghi dự trữ ảo "= 0 trên mọi pool" nhưng dữ liệu cho thấy **17/41 pool khác 0**, bỏ qua thì lệch giá tới ×9 | Tính **dự trữ ảo** (V3/V4: L/√P, L·√P từ log Swap; PumpSwap: kho + dự trữ ảo ước lượng từ số dư trước/sau swap), tự kiểm: lệch giá trung vị 0,7% (V3/V4), lệch k ≤ 2×10⁻⁵ (PumpSwap) | Price impact V3/V4 chỉ đúng khi lệnh không vượt khoảng giá hiện tại |

### D. Vận hành và thời gian

| # | Khó khăn | Nhóm đã đổi gì |
|---|---|---|
| D1 | **Ổ đĩa đầy giữa lượt thu (01/12):** raw Helius ~35 GB chưa nén làm chết bộ thu swap Ethereum | Nén `data/raw/` (body → `.gz`, giữ SHA): **41 GB → 5,8 GB**, kiểm 268.099 file đúng SHA; kiểm dung lượng trước mỗi lượt thu lớn |
| D2 | **Máy ngủ làm đứt lượt thu** Blockscout (02/12) | Chạy thu dài kèm `caffeinate`, cắm sạc, không gập máy |
| D3 | **Nghỉ 9 ngày (21–30/11)** → trễ điểm dừng thu dữ liệu | Chia việc cho nhiều agent chạy song song; mỗi phần đều có **review độc lập** tính lại số trước khi dùng |
| D4 | **API key bị dán nhầm vào `.env.example`** (file có thể lên git) | Chuyển key sang `.env` (không commit), quy tắc không đọc/in key |
| D5 | **Ngưỡng trong PDF mơ hồ** (biên 2%, cửa sổ rug pull, RSI, cách lùi tìm đáy) | Đối chiếu notebook của tác giả, mỗi ngưỡng ghi nguồn (trang PDF / notebook / lựa chọn của nhóm) trong `configs/thresholds.yaml`; chỗ hai nguồn khác nhau thì chạy độ nhạy |

### E. Phương pháp: kết quả buộc phải đổi cách diễn giải

| # | Khó khăn | Nhóm đã đổi gì |
|---|---|---|
| E1 | **Rule score theo trực giác kém hơn đoán ngẫu nhiên** (PR-AUC validation 0,19 < nền 0,22): cờ "thanh khoản thấp", "đã giảm ≥ 80%" lại đi ngược nhãn | Giữ làm kết quả âm; làm **bản 2** chọn cờ và điểm chỉ trên train (0,52), và phân loại lại: cờ tính từ nến giá **không** được coi là bằng chứng hành vi |
| E2 | **Chỉ riêng mức tăng giá đã dự báo gần bằng model** (0,75 so với LR 0,80, chênh nằm trong nhiễu) | Đổi thông điệp: chưa thấy feature hành vi thêm thông tin; giá tăng dự báo **kết cục giá**, không phải bằng chứng thao túng |
| E3 | **Tín hiệu LPI tưởng có ý nghĩa** (p = 0,011) nhưng là do lẫn với nhóm A (token đã tăng mạnh) | Báo bảng phân tầng theo nhóm; không dùng LPI pha 1 làm bằng chứng |
| E4 | **Nhãn có kẽ hở:** token ngừng giao dịch sau cutoff bị tính là "không sụp" | Giữ target chính; thêm **nhãn biến thể** "im lặng ≥ 14 ngày" làm độ nhạy (4/92 token đổi nhãn) |
| E5 | **Wash trading và LPI rất hiếm** trong mẫu 2026 (2 ngày wash, 0 ngày LPI xác nhận) | Báo trung thực là chưa đủ để xác nhận hay bác bỏ kết quả paper; không nới ngưỡng để "có thêm ca" |

### Bài học rút ra

1. **Đo trước, rồi mới tin con số trong kế hoạch.** Nhiều ước tính ban đầu sai nhiều lần (Solana 69 giờ → 33 ngày; GeckoTerminal 30 → 10 lần/phút; tỷ lệ token đủ điều kiện EVM).
2. **Nguồn miễn phí không ổn định**, nên mọi bước phải chạy lại được từ cache và lưu raw bất biến.
3. **Kiểm tra độc lập tìm ra lỗi mà test không thấy** (bộ đọc Solana, cách diễn giải model): mỗi kết quả đều có người/agent khác tính lại trước khi trình bày.
4. **Không chỉnh tham số theo kết quả**: thiếu mẫu thì báo số thật; đổi gì cũng phải được sinh viên duyệt và ghi lại.

---

## Phụ lục — Poster (A0, tiếng Anh)

Poster dùng cùng số liệu, chia 6 khung: (1) Introduction & RQs, (2) Method (pipeline + định nghĩa chỉ báo), (3) Data & Temporal Split (bảng phễu + trục thời gian), (4) Preliminary Results (2 biểu đồ, 4 thẻ số, bảng độ phủ feature), (5) Data-Quality Checks & Limitations, (6) Conclusion & Next Steps (kèm QR tới repo). Poster viết tiếng Anh theo template và theo quyết định báo cáo cuối viết tiếng Anh; cần điền tên thành viên và GVHD ở dòng dưới tiêu đề.
