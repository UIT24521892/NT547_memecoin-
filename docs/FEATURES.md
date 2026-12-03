# FEATURES: bảng feature của 5 nhóm (bản nháp 2026-12-01 [claude], chờ sinh viên duyệt)

> **Trạng thái code (2026-12-01):** đã viết và có test: `features/concentration.py` (top-k, HHI, Gini, Nakamoto), `features/volume_price.py` (Mục 3.1), `features/trading_graph.py` (Mục 3.2; hai dòng đếm ngày wash/LPI lấy từ kết quả indicator), `features/holder.py` (Mục 3.3, trừ `hc_launch_block_share`), `features/creator.py` (Mục 3.5, trừ `cr_creator_lp_removed`), `features/liquidity.py` (Mục 3.4), script `scripts/build_features.py`. Mới chạy thử trên train + validation ra thư mục tạm; bảng chính thức chờ swap Ethereum đủ 47 pool và ba indicator chạy lại.
>
> Dòng lịch 30/11–06/12 (PLAN Mục 8). File này là thiết kế; code trong `src/memecoin/features/` viết theo đúng bảng dưới. Các định nghĩa ghi "đề xuất" là do mình chọn, không lấy từ paper. Chỗ nào paper có ngưỡng thì dẫn `configs/thresholds.yaml`. Chưa có con số kết quả nào trong file này: bảng độ phủ ở Mục 2 đếm từ dữ liệu đã thu ngày 2026-12-01, phần còn lại là định nghĩa.

## 1. Feature là gì và quy tắc thời điểm

- **Như trẻ 5 tuổi:** trước khi đoán một bạn có bỏ chơi giữa chừng không, mình chỉ được nhìn những gì bạn đó đã làm cho tới hôm nay, không được nhìn trộm ngày mai.
- **Học thuật:** feature là một con số mô tả token, tính chỉ từ dữ liệu có thời điểm ≤ cutoff (as-of time). Nhãn tính từ dữ liệu trong (cutoff, cutoff + 30 ngày]. Hai khoảng không được chồng nhau, nếu không sẽ có rò rỉ tương lai (data leakage).
- **Đời thường:** giáo viên dự đoán điểm cuối kỳ từ bài kiểm tra giữa kỳ; không ai được dùng chính điểm cuối kỳ để "dự đoán" điểm cuối kỳ.

**Quy ước chung (đề xuất):**

| Quy ước | Giá trị | Lý do |
|---|---|---|
| Đơn vị | 1 dòng cho mỗi (chuỗi, token), ứng với 1 cutoff duy nhất của token | PLAN 5.3: mỗi token đúng 1 cutoff |
| Mốc as-of | Hết ngày cutoff theo UTC (23:59:59), dùng lại `cutoff_end()` của `wash_trading.py` | Đã có test cho mốc này |
| Cửa sổ ngắn | 7 ngày lịch kết thúc ở cutoff (gồm ngày cutoff) | PLAN 4.3 chỉ thu swap 7 ngày trước cutoff; trùng `sampling.active_window_days` |
| Cửa sổ dài | Từ nến đầu tiên của pool đến cutoff | Token mới nên lịch sử chỉ khoảng 7–14 ngày |
| Cửa sổ gần đây | 3 ngày (`features.recent_days`) | Đo 2026-12-01 trên 94 token train + validation: cutoff cách ngày tạo pool đúng 7 ngày ở ít nhất 75% token của mỗi chuỗi (lớn nhất 12). Mốc "7 ngày trước cutoff" vì vậy chính là ngày ra mắt, nên so với 7 ngày trước không cho thêm thông tin ngoài `vp_ret_total` |
| Ngày không có nến | Volume = 0, giá giữ giá đóng cửa gần nhất trước đó; tỷ lệ ngày thiếu là một feature riêng. Riêng bộ lọc wash/LPI giữ quy ước của indicator: thiếu nến hôm trước thì không gắn cờ | Trùng quy tắc "còn hoạt động" ở PLAN 4.1; không có giao dịch thì giá không đổi |
| Thiếu dữ liệu | Để trống (NaN), **không** điền 0; mỗi nhóm có cột `<nhóm>_available` | 0 là một giá trị thật (ví dụ creator nắm 0%), khác với "không đo được" |
| Dữ liệu chưa đủ | Bộ thu chạm trần swap trước khi đọc tới đầu cửa sổ 7 ngày thì mọi feature theo swap để trống (PLAN 4.3) | Tỷ lệ tính trên một phần cửa sổ sẽ lệch về các ngày sát cutoff |
| Ngưỡng | Đọc từ `configs/thresholds.yaml`; tham số riêng của feature thêm vào mục `features` của file đó | Không hard-code trong `src/` |

## 2. Dữ liệu nào có cho chuỗi nào (đếm ngày 2026-12-01)

Mẫu A + B: 139 token (Ethereum 47, Base 27, Solana 65). Theo tập: train 67, validation 27, test 45. Nhóm C: 47 token (Ethereum 20, Base 7, Solana 20), chỉ dùng đo false positive.

| Nhóm feature | Nguồn | Ethereum (47) | Base (27) | Solana (65) | Nhóm C (47) |
|---|---|---:|---:|---:|---:|
| Volume–price | Nến ngày + giờ GeckoTerminal | 47 | 27 | 65 | 47 |
| Trading graph | Swap có địa chỉ ví, 7 ngày trước cutoff | 47 (đang thu nốt 2 pool; 2 pool còn log chưa giải mã) | 27 | 65 | **40** (sửa 02/12: Solana 20, Ethereum 20, Base 0 vì Blockscout Base 503; 1 pool Solana `swaps_partial`) |
| Holder concentration | Holder snapshot dựng từ log `Transfer` (EVM) / lịch sử giao dịch Helius (Solana, sửa 02/12), `quality ∈ {exact, approx}` | 42 | 25 | **40** (sửa 02/12: exact 39, approx 1, reject 25) | 0 |
| Pool liquidity (dự trữ; LP chỉ V2) | V2: log `Sync`; V3/V4: dự trữ ảo trong log `Swap`; PumpSwap: số dư kho + dự trữ ảo (sửa 01/12, sinh viên đồng ý) | 28 (train + val, 30) | 21 (train + val, 22) | 41 (train + val, 42) | 0 |
| Creator behavior | EVM: tx tạo contract + log `Transfer`; Solana: giao dịch `Create` pump.fun qua Helius (sửa 01/12) | 47 (riêng phần cần holder: 42) | 27 (25) | 65 (phần thời gian + volume creator) | 0 |

Ba hệ quả phải ghi trong báo cáo:

1. **Solana có 4/5 nhóm** (cập nhật 01/12 khuya): thêm liquidity (PumpSwap) và creator (thời gian, volume creator). Holder Solana mới có bài thử 3 token (`docs/LOG.md` 01/12 khuya), chưa đưa vào bảng. **Sửa 02/12:** holder Solana đã thu cho 65 token và đưa vào bảng (40 dùng được), nên Solana có đủ 5/5 nhóm; ví mới và serial deployer vẫn chỉ có EVM. 17/25 token bị loại vì lịch sử vượt trần 60.000 giao dịch (token sôi động nhất) → thiếu không ngẫu nhiên, xem hệ quả 3.
2. **Thanh khoản phủ 90/94 token A + B của train + validation** (đo 2026-12-01) sau khi thêm dự trữ ảo V3/V4 và PumpSwap; 4 token thiếu vì swap chưa đủ cửa sổ. Phần LP (đốt, creator giữ) và số lần thêm/rút thanh khoản vẫn chỉ có cho 25 pool V2.
3. **Thiếu không ngẫu nhiên.** Token không dựng được holder snapshot là token giao dịch dày nhất hoặc có contract đặc biệt (`docs/EVM_ONCHAIN.md` Mục 5). Vì vậy cột `<nhóm>_available` tự nó mang thông tin, và mô hình phải được báo cáo cả khi có lẫn khi không có các cột này.

### Cập nhật 2026-12-03: nâng trần lịch sử holder Solana (17 token `history_over_cap`)

Sinh viên đồng ý dùng credit Helius còn lại. Đếm lại lịch sử bằng chế độ chỉ chữ ký (trần đếm 400.000/1.500.000; kết quả cũ 61.000 chỉ là "đã vượt trần") rồi dựng lại với `--max-history-tx 450000` (train/validation, 6 token test) và `900000` (2 token test lớn: 579.246 và 868.305 giao dịch). Không đổi mặc định cũ của script. Quy mô: 64.040 đến 868.305 giao dịch/token; chi phí đo thực tế ≈ 0,1 credit/giao dịch (10 credit/100 tx full) + ~0,3 nghìn credit đối chiếu 150 tài khoản; tổng ước tính ≈ 352.000 credit cho đếm + dựng (sổ `ledger.json`, ước tính, chưa đối chiếu dashboard). Kết quả 17 token: 11 exact, 3 approx (AKotzk1d, B4pLeAps, BZFYNPEQ), 3 reject thật sự do lệch cung/số dư sau khi đọc đủ lịch sử (zhwJrHht, 46vV3ZpF, FpzZHtp5) -- không sửa số dư bằng số dư đối chiếu (quyết định 02/12). Holder Solana A/B dùng được trong bảng train + validation: train 17 → 19, validation 9 → 13 (thiếu còn lại là token SPL cổ điển hoặc lệch số dư). Test: exact+approx 14 → 22 (chỉ thu, chưa phân tích). Vì 17 token này là token giao dịch dày nhất, độ lệch chọn lọc của cột `hc_available` Solana giảm nhưng chưa hết.

### Cập nhật 2026-12-02: độ phủ trong bảng train + validation (127 token; `data/processed/features/features.csv`)

Đã gắn vào `scripts/build_features.py`: holder Solana (`solana_holders/`, `quality` exact/approx; `hc_holder_growth` Solana để NaN vì không có `transfers.csv`), ví mới EVM, serial deployer EVM, swap nhóm C cho trading graph (Solana + Ethereum; Base C chưa có swap nên `no_swap_file`). Nhóm C **không** tính thanh khoản (`lq_source = group_c_not_supported`) và không có holder/creator. Số wash/LPI của C lấy từ `indicators/group_c/`, pool chưa có swap để NaN (không phải 0). Số token có feature (vp / tg / hc / hc_fresh / cr / cr_deploys / lq):

| Chuỗi / nhóm | Token | vp | tg | hc | hc_fresh | cr | cr_deploys | lq |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ethereum A | 4 | 4 | 3 | 3 | 3 | 4 | 4 | 3 |
| Ethereum B | 26 | 26 | 24 | 22 | 22 | 26 | 26 | 25 |
| Ethereum C | 14 | 14 | **14** (tối 02/12, đủ 20/20 pool) | 0 | 0 | 0 | 0 | 0 |
| Base B | 22 | 22 | 21 | 20 | 0 | 22 | 0 | 21 |
| Base C | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Solana A | 15 | 15 | 15 | **9** | 0 | 15 | 0 | 15 |
| Solana B | 27 | 27 | 26 | **17** | 0 | 27 | 0 | 26 |
| Solana C | 14 | 14 | 13 | 0 | 0 | 0 | 0 | 0 |

Ghi chú: ví mới và serial deployer của Base chưa có (chưa có thư mục `evm_wallets/base/`); Solana không có hai nhóm này. Holder Solana: 42 token A + B (train + validation) có xếp loại, 26 dùng được (exact 25, approx 1), 16 `reject`. Pool C thiếu `tg`: Base 5 (chưa có swap), Solana 1 (`window_not_covered`: `triplet` chạm `page_limit`).

## 3. Bảng feature

Ký hiệu: `c` = cutoff; `W7` = 7 ngày lịch kết thúc ở `c`; "quote" = đồng đối ứng của pool (WETH, SOL, USDC…).

### 3.1 Volume–price pattern (tiền tố `vp_`, cả 3 chuỗi và nhóm C)

Nguồn (kiểm 2026-12-01):

- **Nến ngày tới cutoff:** `data/interim/task2/screening/<chuỗi>/ohlcv_day.csv` cho A + B (đủ 139/139 pool) và `task2/screening/group_c/ohlcv_day.csv` cho C. File gộp `ohlcv_sample/merged/ohlcv.csv` chỉ có nến ngày từ 12/11 trở đi (đợt 2), tức là sau mọi cutoff, nên chỉ dùng cho nhãn.
- **Nến giờ:** `data/interim/ohlcv_sample/merged/ohlcv.csv`, bắt đầu từ cutoff − 14 ngày (139/139 pool A + B, 47/47 pool C). Vì vậy mọi feature theo nến giờ chỉ nhìn được tối đa 14 ngày trước cutoff.

| Tên | Công thức | Vì sao liên quan thao túng |
|---|---|---|
| `vp_ret_total` | close(c) / close(ngày giao dịch đầy đủ đầu tiên) − 1. A + B lấy cột `first_close` của bảng chọn mẫu; nhóm C lấy nến sớm nhất trong cửa sổ 180 ngày vì ngày đầu thật nằm ngoài cửa sổ | Chính là tiêu chí nhóm A. **Chỉ là bối cảnh** và là baseline ngây thơ của RQ4, không phải bằng chứng |
| `vp_ret_1d`, `vp_ret_3d` | close(c) / close(c − 1 ngày hoặc − 3 ngày) − 1 | Đà giá ngay trước cutoff |
| `vp_log_volume_7d` | log(1 + trung bình volume USD mỗi ngày trong W7) | Quy mô giao dịch |
| `vp_volume_change_max` | max theo ngày của volume(t) / volume(t − 1) − 1, từ đầu đến `c` | Volume tăng vọt là một nửa của bộ lọc wash trading |
| `vp_volatility_1h_7d` | Độ lệch chuẩn của log return theo nến giờ trong W7 | Giá giật mạnh |
| `vp_max_drawdown` | Mức giảm sâu nhất từ đỉnh, theo close nến ngày, từ nến đầu đến `c` | Token đã từng bị xả trước cutoff |
| `vp_rsi_at_cutoff` | RSI Wilder trên nến giờ tại `c`, chu kỳ lấy từ `thresholds.yaml` (dùng `rsi_wilder` đã có) | Paper dùng RSI > 80 để tìm đỉnh pump |
| `vp_amihud_7d` | Trung bình trong W7 của \|return ngày\| / volume USD ngày | Giá đổi nhiều trên mỗi đô la giao dịch = thị trường mỏng. Thay được một phần cho price impact ở pool V3/V4/Solana |
| `vp_n_wash_screen_days` | Số ngày ≤ `c` đạt bộ lọc wash: volume tăng > 500% và \|Δgiá\| < 5% (`screen_daily`) | Paper §5.2, pha sàng lọc |
| `vp_n_lpi_screen_days` | Số ngày ≤ `c` đạt LPI pha 1 (`lpi_asof`) | Paper §5.3 |
| `vp_n_pump_dump_before` | Số sự kiện pump & dump có **điểm kết thúc ≤ c** | Thao túng lặp lại. Sự kiện kết thúc sau `c` thuộc về nhãn, không được đếm ở đây |
| `vp_missing_day_share` | Số ngày không có nến / số ngày lịch từ nến đầu đến `c` | Token ngắt quãng giao dịch |

### 3.2 Trading graph (tiền tố `tg_`, cả 3 chuỗi, chỉ A + B)

Nguồn: `data/interim/evm_swaps/<chuỗi>/swaps.csv` và `data/interim/solana_swaps/*.csv`. Lượng tính bằng **quote** (quyết định 30/11); USD chỉ dùng cho độ nhạy.

Lưu ý về chữ "graph": một swap trên DEX là ví ↔ pool, không phải ví ↔ ví. Vì vậy các số đo dưới đây theo đúng cách paper làm, tức là theo từng ví giao dịch (maker) trong từng ngày. Các số đo đồ thị ví ↔ ví thật sự nằm ở bảng "chưa làm" bên dưới.

| Tên | Công thức | Vì sao liên quan thao túng |
|---|---|---|
| `tg_n_swaps_7d`, `tg_n_traders_7d` | Số swap và số ví khác nhau trong W7 | Quy mô và độ rộng người tham gia |
| `tg_traders_per_kusd` | Số ví trong W7 / (volume USD theo nến ngày trong W7 / 1.000). Dùng USD của nến vì lượng quote không so được giữa pool WETH, SOL, USDC | Volume lớn mà ít ví là dấu hiệu volume tự tạo |
| `tg_buy_ratio_7d` | Lượng quote của lệnh mua / tổng lượng quote trong W7 | LPI pha 2 dùng buy ratio ≥ 90% |
| `tg_top1_volume_share`, `tg_top5_volume_share` | Phần volume W7 của 1 và 5 ví giao dịch nhiều nhất | Một nhóm nhỏ chi phối giao dịch |
| `tg_trader_hhi` | Σ (phần volume của từng ví)² trong W7 | Cùng ý trên, tính trên mọi ví |
| `tg_two_sided_volume_share` | Phần volume W7 đến từ ví vừa mua vừa bán **trong cùng một ngày** | Tử số của tiêu chí circular volume (paper: ≥ 99% trong ngày) |
| `tg_zero_risk_volume_share` | Phần volume W7 đến từ ví có \|mua − bán\| ≤ 2% trong ngày (`zero_risk_makers`) | Tiêu chí zero-risk position của paper |
| `tg_n_wash_event_days` | Số ngày ≤ `c` được xác minh là wash trading (`wash_features_as_of`) | IND-1 |
| `tg_n_lpi_event_days` | Số ngày ≤ `c` đạt LPI pha 2 | IND-2 |
| `tg_window_incomplete` | 1 nếu bộ thu chạm trần 50.000 swap trước khi đọc tới đầu W7 | Khi = 1 thì mọi số đo ở trên để trống |
| `tg_mixed_quote` | 1 nếu swap trong W7 dùng hơn một đồng quote | Khi = 1 thì các tỷ lệ theo lượng để trống vì không cộng được hai đơn vị |

**Chưa làm, cần sinh viên quyết định (Mục 6):**

| Feature ở AGENTS Mục 7 | Tình trạng |
|---|---|
| Reciprocity, chu trình độ dài 2–3, SCC lớn nhất | Cần đồ thị chuyển token ví → ví. EVM dựng được từ `transfers.csv` đã thu (bỏ pool, burn, router); Solana chưa có dữ liệu chuyển token. **Đề xuất: làm cho EVM nếu còn thời gian sau 5 nhóm chính** |
| Tuổi ví của trader | Cần tx đầu tiên của từng ví: chưa thu. **Đề xuất: không làm** |
| Cụm cùng nguồn cấp vốn | Là hướng mở rộng (a) của AGENTS Mục 4, ngoài phạm vi PLAN Mục 2 |

### 3.3 Holder concentration (tiền tố `hc_`, EVM + Solana (sửa 02/12) có `quality ∈ {exact, approx}`)

Nguồn: `data/interim/evm_onchain/<chuỗi>/holder_snapshots.csv` (đã là ảnh chụp tại cutoff) và `tokens/<token>/transfers.csv`.

Cách tính tỷ trọng (đề xuất): xếp hạng các địa chỉ **sau khi bỏ** pool, hook, địa chỉ đốt và CEX đã biết; mẫu số là tổng cung tại cutoff. Lý do: pool và địa chỉ đốt không phải "người nắm giữ" có thể bán. Chạy thêm biến thể mẫu số = tổng cung trừ phần đã đốt làm độ nhạy.

| Tên | Công thức | Vì sao liên quan thao túng |
|---|---|---|
| `hc_n_holders` | Số địa chỉ có số dư > 0 tại `c`, không đếm pool, địa chỉ đốt, CEX đã biết | Độ rộng cộng đồng |
| `hc_top1_share`, `hc_top10_share` | Phần tổng cung của 1 và 10 địa chỉ lớn nhất | Paper §5.1.1: top-10 > 30% là dấu hiệu rủi ro |
| `hc_top10_gt_threshold` | 1 nếu `hc_top10_share` > ngưỡng `holder_concentration` trong `thresholds.yaml` | Cờ theo đúng paper |
| `hc_hhi` | Σ (tỷ trọng)² | Tập trung trên mọi holder |
| `hc_gini` | Hệ số Gini của số dư | Bất bình đẳng phân bổ |
| `hc_nakamoto` | Số địa chỉ ít nhất cộng lại nắm > 50% tổng cung | Bao nhiêu ví đủ để chi phối |
| `hc_pool_share`, `hc_burn_share` | Phần tổng cung nằm trong các pool của token và ở địa chỉ đốt | Lượng token có sẵn để mua |
| `hc_holder_growth_3d` | `hc_n_holders`(c) / `hc_n_holders`(c − 3 ngày) − 1, dựng lại từ `transfers.csv` | Tăng trưởng người nắm giữ thật |
| `hc_launch_block_share` | Phần tổng cung tại `c` của các địa chỉ đã nhận token **trong cùng block** với lần thêm thanh khoản đầu tiên, không kể pool và creator (định nghĩa đề xuất) | Gần với "bundle buy" của paper: gom hàng ngay block mở bán |
| `hc_quality_approx` | 1 nếu snapshot là `approx` (lệch ≤ 0,01% tổng cung) | Để kiểm tra kết quả có đổi khi chỉ dùng `exact` |
| `hc_fresh_top10_share` | Phần **tổng cung** tại `c` nằm ở các ví "mới" trong 10 holder lớn nhất (sau khi loại pool, hook, burn, creator, factory và địa chỉ đã là contract tại `c`). Ví mới (đề xuất 02/12, `thresholds.yaml` `features.fresh_wallet`): hoạt động đầu tiên của ví không sớm hơn 7 ngày trước lần đầu ví nhận token này. Nguồn: Blockscout `txlist`/`txlistinternal`/`tokentx` sắp tăng dần, 1 dòng mỗi loại (`scripts/collect_evm_wallets.py`) + `transfers.csv`. As-of: hoạt động đầu = min(bản ghi sớm nhất, lần nhận token ≤ `c`); bản ghi sau `c` không dùng; contract tạo sau `c` vẫn là ví thường. Có ví trong 10 chưa biết thời điểm đầu thì NaN. Code: `features/fresh_wallet.py` | Paper §5.1.1 (trang 3938, PDF 9): creator rải token ra ví "không có lịch sử trên chuỗi" để giả phân tán; > 30% cung ở ví mới là bất thường |
| `hc_fresh_top10_n`, `hc_fresh_gt_threshold` | Số ví mới trong 10; 1 nếu `hc_fresh_top10_share` > 30% (`holder_concentration.bundle_fresh_airdrop_share_pct_gt`, theo paper) | Như trên |
| `hc_fresh_available`, `hc_fresh_resolved` | 1 nếu tính được; số ví trong 10 đã biết thời điểm đầu | Phân biệt "0 ví mới" với "không đo được" |

**Ví mới: định nghĩa và hạn chế.** Paper chỉ viết "wallets with no prior blockchain history" và ngưỡng > 30% (§5.1.1, trang 3938, PDF 9), không nói mốc so sánh hay số ngày, cũng dựa vào API ngoài (GoPlus, De.Fi, Soul Scanner). Mốc "lần đầu nhận token" và 7 ngày là đề xuất của nhóm; độ nhạy 1 / 30 ngày và mốc `cutoff` (`sensitivity` trong `thresholds.yaml`). Hạn chế: (1) chỉ xét 10 holder lớn nhất, không phải mọi ví; (2) chưa xét lịch sử NFT nên ví chỉ có NFT bị coi là mới hơn thực tế; (3) Blockscout Ethereum trả "Some internal transactions … have not yet been processed" cho `txlistinternal` (ghi ở cột `notes` của `address_first_activity.csv`), nên ví chỉ được nạp ETH qua giao dịch nội bộ có thể bị coi là mới hơn thực tế.

**Lưu ý:** cột `is_known_cex` của holder snapshot hiện toàn `False` vì đồ án chưa có danh sách ví CEX đã xác minh. Trên thực tế chỉ pool, hook và địa chỉ đốt bị loại khỏi xếp hạng; ví CEX (nếu có) vẫn được tính như một holder thường.

**Chưa làm:** ví mới cho Solana (holder Solana đã có từ 02/12, nhưng chưa thu thời điểm hoạt động đầu tiên của ví Solana; `hc_holder_growth` Solana cũng để trống vì không có bảng chuyển token theo thời gian). Tỷ lệ nhận qua airdrop tách riêng khỏi bundle cũng chưa có định nghĩa đo được; `hc_launch_block_share` chỉ là số đo gần đúng và báo cáo phải ghi như vậy.

### 3.4 Pool liquidity (tiền tố `lq_`)

**Ba nguồn dự trữ phía quote (`src/memecoin/features/reserves.py`, cột `lq_source`), đều đọc từ dữ liệu đã thu, không gọi API thêm:**

| Loại pool | Cách lấy dự trữ quote tại một thời điểm | Tự kiểm (cột `qa_lq_model_error`, đo 2026-12-01 trên train + validation) |
|---|---|---|
| V2 (`v2_sync`) | Log `Sync` cuối cùng | Phép kiểm `Sync` của bộ thu on-chain (`docs/EVM_ONCHAIN.md`) |
| V3/V4 (`concentrated_virtual`) | **Dự trữ ảo** trong khoảng giá hiện tại: L·√P nếu quote là token1, L/√P nếu là token0, với `sqrtPriceX96` và `liquidity` của log `Swap` cuối cùng (trạng thái sau swap). Với pool V2, L·√P đúng bằng dự trữ thật | Trung vị \|log(giá khớp / giá suy từ √P)\| trên 20 swap cuối: 24 pool, trung vị 0,007, lớn nhất 0,034 → đọc đúng chiều token0/token1 |
| PumpSwap (`pumpswap_vault`) | Số dư kho quote + **dự trữ quote ảo V** (`lq_virtual_quote`), số dư kho base. V ước lượng từ số dư trước/sau mỗi swap: V = (Q1·B1 − Q0·B0)/(B0 − B1), trung vị trên nửa lớn của 20 swap cuối | Kiểm **ngoài mẫu** trên 20 swap trước đó: trung vị \|log(k sau / k trước)\| ≤ 2 × 10⁻⁵ ở cả 41 pool |

- **Khái niệm dự trữ ảo.** Như trẻ 5 tuổi: không cần biết cả kho có bao nhiêu hàng, chỉ cần biết trên kệ đang bày bao nhiêu. Học thuật: pool V3/V4 không theo x·y = k trên cả đường giá, nhưng trong khoảng giá hiện tại nó hành xử như pool x·y = k với x = L/√P, y = L·√P. Đời thường: khách mua lẻ chỉ lấy hàng trên kệ, nên độ "mỏng" của chợ đo bằng hàng trên kệ.
- **Phát hiện về PumpSwap (01/12).** Tài liệu ghi `virtual_quote_reserves` "is 0 on all pools today", nhưng dữ liệu cho thấy 17/41 pool có V khác 0 rõ: 15/15 pool có cutoff tháng 8/2026 có V ≈ 17,4–17,9 SOL; tháng 6 không pool nào; 1 pool tháng 7 có V ≈ −38,9 SOL. Bỏ qua V thì độ sâu và price impact sai nhiều lần (bản đầu lệch giá tới ×9). Đây là quan sát từ dữ liệu, chưa có tài liệu giải thích.
- **Hạn chế.** V3/V4: price impact chỉ đúng khi lệnh 100 USD không vượt khoảng giá hiện tại (chưa có dữ liệu tick để kiểm); thanh khoản thêm/rút sau swap cuối mà trước cutoff thì không thấy. PumpSwap: bỏ qua phí 20–25 bps khi ước lượng V.

| Tên | Công thức | Phủ | Vì sao liên quan thao túng |
|---|---|---|---|
| `lq_pool_age_days` | `c` − ngày tạo pool | cả 3 chuỗi | Pool càng mới càng ít lịch sử. **Gần như hằng số (= 7) trên A + B do cách gán cutoff**, nên chỉ có ý nghĩa khi so với nhóm C; không đưa vào model train trên A + B. **Chưa tính trong bảng** |
| `lq_quote_usd` | Giá USD của 1 đơn vị quote, suy từ chính pool: với swap cuối cùng của mỗi giờ trong W7, giá đóng cửa nến giờ (USD) / giá khớp theo quote; lấy trung vị. Cột phụ, không đưa vào model. Đo 01/12: pool EVM 1.570–2.470 USD, pool Solana 70–96 USD (1 pool ghép USDC ra 0,99) | mọi pool có swap | Swap EVM chưa có USD. Chạy thử 2026-12-01: 24/25 pool cho 1.570–2.460 USD, các pool cùng thời kỳ ra số gần nhau (đây là giá ETH ngầm định theo GeckoTerminal, chưa đối chiếu nguồn ngoài) |
| `lq_liquidity_usd` | 2 × dự trữ quote (hiệu dụng) tại điểm cuối cùng ≤ `c` × `lq_quote_usd`. Tính theo **phía quote** | V2, V3/V4, PumpSwap | Độ sâu thanh khoản. Bản đầu định giá theo phía token bằng giá nến và ra 5.800–72.000 USD cho 2 pool đã bị rút sạch quote trong ngày cutoff; đã sửa |
| `lq_price_impact_buy` | (1 + 100 / giá trị phía quote)² − 1, tức mức tăng giá khi mua 100 USD; trùng `price_change_for_quote_in` với phí 0 (có test) | V2, V3/V4 (xấp xỉ), PumpSwap | Lõi của LPI: pool mỏng thì vài đô la đã đẩy giá |
| `lq_turnover_7d` | Volume USD theo nến ngày trong W7 / `lq_liquidity_usd` | V2, V3/V4, PumpSwap | Volume gấp nhiều lần thanh khoản gợi ý quay vòng |
| `lq_reserve_quote_change` | Dự trữ quote(c) / dự trữ quote(c − 3 ngày) − 1 | V2, V3/V4, PumpSwap | Thanh khoản đang bị rút |
| `lq_n_burn_events_7d`, `lq_n_mint_events_7d` | Số log `Burn` (rút) và `Mint` (thêm thanh khoản) trong W7 | V2 EVM | Rút thanh khoản là dấu hiệu sớm của rug pull |
| `lq_lp_burned_share` | Phần LP token nằm ở địa chỉ đốt tại `c` | V2 EVM, `lp_summary.sanity_status` đạt | LP đã đốt thì không rút được |
| `lq_lp_creator_share` | Phần LP token creator nắm tại `c` | như trên | Creator còn quyền rút thanh khoản |
| `lq_lp_top_holder_share` | Phần LP token của địa chỉ nắm nhiều nhất (cột `top_holder_share` của `lp_summary.csv`) | như trên | Tập trung quyền rút |
| `lq_lp_removed_over_minted` | Tổng LP đã đốt khi rút / tổng LP đã phát hành, đến `c` | như trên | Phần thanh khoản đã bị rút ra |

Không có cột "LP đã khoá": mình chưa có danh sách contract khoá (locker) đã xác minh, nên chỉ báo phần đã đốt và phần do một contract nắm, không gọi đó là khoá.

### 3.5 Creator behavior (tiền tố `cr_`)

Solana (sửa 01/12): creator = người ký đầu tiên của giao dịch tạo mint (lệnh `Create`/`CreateV2` của pump.fun, tìm bằng giao dịch sớm nhất có tham chiếu mint; `scripts/collect_solana_creator.py`). Ở Solana `cr_deploy_to_pool_hours` = giờ từ lúc tạo token tới lúc migration sang PumpSwap (thời gian trên bonding curve), khác định nghĩa EVM. Các tỷ trọng theo tổng cung (creator giữ/bán theo holder snapshot) chưa có cho Solana: holder Solana có từ 02/12 nhưng `solana_creator_features` chưa dùng snapshot.

Nguồn: `creator_history.csv` (ví tạo token, thời điểm tạo, factory), holder snapshot, `transfers.csv`.

| Tên | Công thức | Vì sao liên quan thao túng |
|---|---|---|
| `cr_via_factory` | 1 nếu token được tạo qua một contract factory/launchpad | Token từ launchpad có phân bổ ban đầu khác token tự deploy |
| `cr_deploy_to_pool_hours` | Thời điểm lệnh chuyển đầu tiên đưa token vào địa chỉ pool − thời điểm tạo contract (bảng chọn mẫu chỉ có ngày tạo pool, không có giờ) | Tạo xong mở bán ngay hay chuẩn bị lâu |
| `cr_creator_share` | Phần tổng cung creator nắm tại `c` | Paper §5.1.1 |
| `cr_creator_received_share` | Tổng token creator đã nhận đến `c` / tổng cung tại `c` | Creator được cấp bao nhiêu lúc đầu |
| `cr_creator_outflow_share` | Tổng token creator đã chuyển đi đến `c` / tổng cung tại `c`. Là lượng cộng dồn nên có thể > 1 khi creator mua lại rồi bán tiếp | Creator xả hàng hoặc phân phối cho ví khác |
| `cr_creator_sold_to_pool_share` | Phần trong số đó chuyển thẳng vào pool đã chọn | Creator bán trực tiếp |
| `cr_creator_trade_share_7d`, `cr_creator_sell_share_7d` | Phần volume W7 do ví creator mua/bán, và riêng phần bán. Cả 3 chuỗi; EVM là cận dưới vì `trader` là ví gửi giao dịch | Creator tự giao dịch hoặc xả hàng trước cutoff |
| `cr_creator_lp_removed` | 1 nếu creator có log `Burn` LP ≤ `c` (chỉ pool V2). **Chưa viết**, làm cùng nhóm liquidity | Creator đã rút thanh khoản |
| `cr_n_other_tokens` | Số token **khác** token này mà ví creator tạo với thời điểm < hết ngày `c` (cận dưới đã xác minh): contract creator tạo trực tiếp có xuất hiện trong lệnh chuyển ERC-20 của creator, cộng số lần creator gọi **cùng** launcher/factory với **cùng** hàm (4 byte đầu input) như giao dịch đã tạo token này. Nguồn: Blockscout `txlist` + `tokentx` của creator với `endblock` = block cuối ngày `c` (`scripts/collect_evm_wallets.py`, bảng `creator_deployments.csv`). As-of: lọc lại theo `timeStamp` < hết ngày `c`. Code: `creator_deploy_features` | Serial deployer / token spammer (Cernera et al. 2023 §6: 1% địa chỉ tạo ~20% token, phần lớn sống < 1 ngày) |
| `cr_n_other_contracts` | Như trên nhưng đếm **mọi** contract tạo trực tiếp (cận trên, gồm cả contract không phải token) | Giới hạn trên cho số trước |
| `cr_serial_deployer` | 1 nếu `cr_n_other_tokens` ≥ 1 (đề xuất, `features.creator_deploys.serial_min_other_tokens`; độ nhạy 5) | Cờ dễ đọc cho risk score |
| `cr_creator_launcher_like`, `cr_deploys_available` | `launcher_like` = 1 nếu ví creator là contract tại `c` hoặc có > 20 trang × 1.000 giao dịch trước `c` (`high_activity`): **không** đếm như serial deployer, các số đếm để trống. `available` = 1 nếu đếm được (creator là ví thường, đọc hết lịch sử, thấy giao dịch tạo token) | Launcher/ví thông minh tạo token hộ nhiều người, không phải một người tạo nhiều token |

**Chưa làm:**

| Feature ở AGENTS Mục 7 | Tình trạng |
|---|---|
| Số token creator đã deploy trước đó (serial deployer) | **Đã làm 02/12 cho EVM** (sinh viên quyết định 02/12): `cr_n_other_tokens` ở bảng trên. Solana chưa làm |
| Số phận các token trước đó | Cần nến của các token cũ, phần lớn nằm ngoài cửa sổ 180 ngày của GeckoTerminal. **Đề xuất: không làm**, ghi là hạn chế |
| Cờ contract (mint, owner, blacklist, thuế) | GoPlus chỉ phản ánh hiện tại nên không dùng (AGENTS Mục 9). Đọc mã nguồn verified chưa làm. **Đề xuất: không làm** |

## 4. Bảng đầu ra và cách dùng trong model

- File: `data/processed/features/features.csv`, 1 dòng mỗi token. Cột khoá: `chain, token_address, pool_address, split, selected_group, cutoff`.
- Cột kiểm chứng: `max_input_ts` (thời điểm lớn nhất của dữ liệu đã dùng, phải ≤ mốc as-of) và 5 cột `vp_available`, `tg_available`, `hc_available`, `lq_available`, `cr_available`.
- Kèm `run.json`: danh sách file đầu vào, số dòng, SHA-256, phiên bản `thresholds.yaml`, như các script indicator đang làm.
- Nhiều feature lệch đuôi rất nặng. Chạy thử 2026-12-01 trên 94 token A + B của train + validation (swap Ethereum chưa đủ, bảng ghi ở thư mục tạm): `vp_ret_total` có trung vị −0,15 nhưng lớn nhất 9.906 (token Ethereum `0x63e54047fa…`, giá từ 0,000015 lên 0,146 USD trong 7 ngày theo nến GeckoTerminal); `vp_volume_change_max` lớn nhất 104.328. Bước model phải biến đổi (log hoặc xếp hạng) trước khi đưa vào logistic regression, và phép biến đổi cũng chỉ học trên train.
- `vp_ret_total` + 1 khớp cột `price_ratio` của bảng chọn mẫu ở cả 94 token (lệch tương đối lớn nhất 1,8 × 10⁻⁴), tức là feature này đúng là tiêu chí nhóm A.
- Điền giá trị thiếu (imputation) và chuẩn hoá chỉ học trên **train**, rồi áp cho validation và test. Việc này thuộc bước model (07–13/12), không nằm trong bảng feature.

## 5. Kiểm tra rò rỉ (thêm vào `tests/test_no_leakage.py`)

1. Với mỗi nhóm feature: thêm dòng dữ liệu giả có thời điểm > cutoff vào đầu vào, kết quả phải **không đổi**.
2. `max_input_ts` ≤ mốc as-of với mọi dòng của bảng đầu ra.
3. `vp_n_pump_dump_before` không đếm sự kiện có điểm kết thúc sau cutoff.
4. Holder snapshot và LP dùng đúng `snapshot_time` = cutoff; cờ `is_contract` chỉ tính contract đã tồn tại tại cutoff (đã có `contract_at`).
5. Không cột nào đọc từ GoPlus, DexScreener hay trường `holders` hiện tại của GeckoTerminal.

Mỗi hàm feature còn có unit test với ca tính tay được (ví dụ 4 holder nắm 50/30/15/5 → top-1 = 0,5; HHI = 0,365; Nakamoto = 2).

## 6. Câu hỏi cần sinh viên quyết định

> **Trả lời 02/12 (sinh viên, qua câu hỏi của agent):** câu 1 → thu holder Solana cho token Token-2022, hạn 04/12 (đang chạy); nhóm nào của Solana vẫn thiếu sau đó thì model chính dùng nhóm có ở cả 3 chuỗi, model mở rộng chạy trên phần có đủ. Câu 2 → **thu swap 7 ngày cho 47 token C** (đang chạy; token chạm trần 50.000 ghi `swaps_partial`). Câu 3 → thu **cả** số token của creator **và** ví mới (đang chạy). Câu 4 → **không** làm đồ thị chuyển token ví → ví (sinh viên không chọn). Câu 5 → chưa hỏi lại; agent giữ 7 ngày / 3 ngày như đề xuất (ghi LOG 02/12), sinh viên vẫn đổi được trước ✋ 06/12.

1. **Solana thiếu 3 nhóm feature.** Đề xuất: model chính dùng 2 nhóm có ở cả 3 chuỗi (volume–price, trading graph); model mở rộng thêm holder, liquidity, creator chỉ chạy trên EVM và dùng cho RQ3 (bỏ lần lượt từng nhóm). Phương án khác là thu holder Solana, nhưng PLAN Mục 6 đã ghi là khó và chưa có đường thu đã thử.
2. **Nhóm C chưa có swap, holder, creator.** Token C giao dịch rất dày nên trần 50.000 swap có thể chỉ phủ được vài giờ. Đề xuất: chấm điểm nhóm C bằng model chỉ dùng nhóm volume–price (cùng model đó cũng chấm A + B để so sánh công bằng), và ghi rõ trong RQ4. Phương án khác: thu swap 7 ngày cho 47 token C, chấp nhận phần lớn sẽ `swaps_partial`.
3. **Thu thêm cho creator và ví mới.** Số token mỗi creator đã tạo trước cutoff cần khoảng 1 lượt gọi Blockscout cho mỗi creator (74 creator; số lượt thật phải đo). Tx đầu tiên của các holder lớn (để tính "ví mới") cần khoảng 10 holder × 67 token lượt gọi. Gói Blockscout Builder hết hạn 16/12. Đề xuất: thu số token của creator; không thu "ví mới". **Đã chốt 02/12 (sinh viên): thu cả hai** cho 74 token EVM A/B; đo thật ≈ 3 lần gọi/creator và 3 lần gọi/holder (bảng ở Mục 3.3 và 3.5).
4. **Đồ thị chuyển token ví → ví trên EVM** (reciprocity, chu trình, SCC): làm sau khi 5 nhóm chính xong, hay bỏ hẳn?
5. **Cửa sổ.** 7 ngày cho feature theo swap (bằng đúng phần đã thu) và 3 ngày cho các so sánh "gần đây": đồng ý, hay muốn con số khác? Hai con số này chưa được chỉnh theo kết quả nào.
