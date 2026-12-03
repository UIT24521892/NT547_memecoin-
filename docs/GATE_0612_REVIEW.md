# Rà soát lại ✋ 06/12 (feature + indicator), sau khi đã duyệt

> Viết 2026-12-03 chiều [claude, phiên thứ hai]. **Chỉ đọc**: không sửa `src/`, `scripts/`, `configs/`, `tests/` hay `data/`. Sinh viên đã duyệt ✋ 06/12 và đóng ✋ 29/11 trong ngày 03/12; file này là lượt kiểm tra lại sau duyệt, không mở lại quyết định.
>
> **Phạm vi:** `src/memecoin/indicators/` (wash, LPI, rug pull, pump & dump), `src/memecoin/amm/`, `src/memecoin/features/` (10 module), `scripts/build_features.py`, phần lọc cutoff của `scripts/run_wash_trading.py` và `scripts/run_lpi.py`, `tests/test_no_leakage.py`, `configs/thresholds.yaml`, bảng `data/processed/features/features.csv` (dựng 2026-12-02 20:50 +07). Xem lướt `src/memecoin/model/labels.py` vì nó định nghĩa target. **Ngoài phạm vi:** phần còn lại của `src/memecoin/model/` và `scripts/run_model.py` (phiên kia đang viết, chưa ổn định).
>
> **pytest (03/12, chạy không ghi cache):** `466 passed, 12 subtests passed`. Con số này gồm cả test phiên kia đang thêm.

## 1. Kết luận ngắn

- **Không thấy rò rỉ tương lai (data leakage)** trong code feature và indicator. Mỗi hàm feature tự lọc theo cutoff rồi `assert_as_of` lại. Số ngày wash/LPI đưa vào bảng lấy từ kết quả indicator đã cắt theo cutoff. Bảng `features.csv` có 127/127 dòng `max_input_ts` < hết ngày cutoff.
- **Không có lỗi nặng.** Có 1 vấn đề mức trung bình về cách định nghĩa nhãn (F1) và 1 chốt chặn còn thiếu trong bộ wash (F2) chưa ảnh hưởng số liệu hiện tại. Phần còn lại là lưu ý phương pháp cho bước model và các việc nhỏ.
- F1 và F3–F5 cần phiên làm model biết trước khi chạy tập test. **Không lỗi nào đòi chạy lại indicator.**

Mức độ: **trung bình** = có thể làm lệch kết luận nếu không xử lý hoặc không báo cáo; **thấp** = chốt chặn hoặc test còn thiếu, chưa ảnh hưởng số hiện tại; **nhỏ** = nhất quán, trình bày.

## 2. Các phát hiện

| # | Mức | Vị trí | Tóm tắt |
|---|---|---|---|
| F1 | Trung bình | `src/memecoin/model/labels.py:23-33` | Token ngừng giao dịch sau cutoff bị gán nhãn âm |
| F2 | Thấp | `src/memecoin/indicators/wash_trading.py:128-146` | Wash cộng lượng quote mà không chặn trường hợp nhiều đồng quote |
| F3 | Thấp | `src/memecoin/features/creator.py:126` | `cr_via_factory` và `cr_deploy_to_pool_hours` gần như chỉ phân biệt chuỗi |
| F4 | Thấp | `configs/thresholds.yaml:152-153, 170-174` | Một số feature/cờ hằng số trên train + validation |
| F5 | Thấp | `scripts/build_features.py:294`, `thresholds.yaml:141` | `vp_ret_total` trùng tiêu chí nhóm A nên baseline ngây thơ = nhãn nhóm |
| F6 | Nhỏ | `tests/test_no_leakage.py` | Hai yêu cầu ở FEATURES.md Mục 5 và hai hàm chưa có test rò rỉ riêng |
| F7 | Nhỏ | `src/memecoin/indicators/pump_dump.py:149-160` | Cửa sổ dump/volume sau dump bị cắt ở mép cutoff mà không đánh dấu |
| F8 | Nhỏ | `scripts/run_wash_trading.py:132` | Wash chỉ đọc `ranges[0]` của pool EVM |
| F9 | Nhỏ | `src/memecoin/features/holder.py:82-84` | `hc_gini` trả NaN, còn top-k/HHI trả 0, khi không còn holder sau loại trừ |
| F10 | Lưu ý (ngoài phạm vi) | `configs/thresholds.yaml:192-193` | `risk_score_v2` thiết kế sau khi đã xem validation của bản 1 |

Số dòng của `configs/thresholds.yaml` tính theo bản lúc khoảng 16 giờ 03/12; phiên kia đang sửa file này.

### F1 (trung bình): token ngừng giao dịch sau cutoff bị gán nhãn âm

- **Code:** `window_stats` lấy giá đóng cửa thấp nhất **trong các nến còn có** ở (cutoff, cutoff + 30]. GeckoTerminal không trả nến cho ngày không giao dịch. Vì vậy một token ngừng giao dịch ngay sau cutoff, với vài nến cuối gần giá cutoff, có nhãn 0 dù trên thực tế đã "chết". Code đúng với chữ của PLAN Mục 5.2 ("giá đóng cửa thấp nhất"), nên đây là chỗ hở của **định nghĩa**, không phải lỗi lập trình.
- **Đo trên mẫu thật (92 token A + B có nhãn, cutoff trước T2; file `data/interim/task2/gate_2911/final_2026-11-30/labels_pre_t2.csv`, cột `silent_tail_days`):**
  - 9/67 token nhãn âm im lặng ≥ 7 ngày ở cuối cửa sổ nhãn (Base 4, Ethereum 2, Solana 3).
  - 3/67 token im lặng ≥ 21 ngày, cả 3 là Base B train/validation, chỉ có 1–3 nến trong cửa sổ.
  - Một trong ba (Base, train, B; dòng có `last_close_vs_cutoff` = 111.990) có giá nến cuối gấp khoảng 112.000 lần giá tại cutoff. Gần như chắc là nến lỗi hoặc pool bị rút cạn. Cần xem tay trên explorer.
- **Đề xuất (chờ sinh viên, không tự đổi target):** (a) báo số token "im lặng" trong báo cáo; (b) thêm một biến thể nhãn làm **độ nhạy**: im lặng ≥ 14 ngày tính là dương, hoặc là "không rõ" (NaN). Chỉ đo trên train + validation và chốt trước khi chạy test; (c) đưa 3 token Base im lặng ≥ 21 ngày vào mẫu kiểm tra thủ công.

### F2 (thấp): bộ wash thiếu chốt chặn nhiều đồng quote

- **Code:** `maker_daily` cộng `amount_quote` theo (pool, ngày, maker) mà không xem `quote_mint`/`quote_token`. LPI có chặn (`lpi.py:113`, `lpi.py:127`: ngày lẫn quote không được xác nhận). Trading graph cũng có chặn (`trading_graph.py:62-65`). LOG 02/12 ghi bộ đọc Raydium từng làm lệch `quote_mint` ở 94 dòng nhóm C, nên khả năng lẫn quote là có thật.
- **Ảnh hưởng hiện tại: không có.** Mình đã kiểm cả 5 ngày wash xác minh được của A + B và 4 ngày sự kiện của nhóm C. Mỗi ngày chỉ có một đồng quote (SOL; EVM là WETH của pool).
- **Đề xuất:** thêm cờ `mixed_quote` cho mỗi (pool, ngày) trong `verify_days`; ngày lẫn quote thì không xác nhận, giống LPI. Kèm 1 test dương/âm. Việc này thuộc phiên giữ `src/`.

### F3 (thấp): hai feature creator gần như chỉ phân biệt chuỗi

- `cr_via_factory` trên A + B train + validation: Solana 42/42 = 1 (code chỉ ghi 1 hoặc NaN, `creator.py:126`); Ethereum 25 = 0 / 5 = 1; Base 9 = 0 / 13 = 1.
- `cr_deploy_to_pool_hours` có hai định nghĩa: Solana là thời gian nằm trên bonding curve (trung vị 0,37 giờ, lớn nhất 19.862 giờ); EVM là giờ từ lúc tạo contract tới lệnh chuyển đầu tiên vào pool. FEATURES.md Mục 3.5 đã ghi điều này.
- **Hệ quả:** trong mô hình gộp 3 chuỗi, hai cột này một phần đóng vai biến giả chuỗi. Ablation nhóm `cr` ở RQ3 có thể đo "khác biệt chuỗi" thay vì "hành vi creator".
- **Đề xuất cho phiên model:** chạy thêm ablation có biến chuỗi riêng, hoặc chỉ dùng hai cột này trong mô hình theo từng chuỗi. Ghi rõ trong báo cáo.

### F4 (thấp): feature và cờ hằng số trên train + validation (89–94 token A + B)

| Cột | Số giá trị khác nhau |
|---|---:|
| `tg_n_lpi_event_days` | 1 (toàn 0) |
| `tg_n_wash_event_days`, `vp_n_wash_screen_days`, `vp_n_pump_dump_before` | 2 |

- Cờ `lpi_event` (trọng số 10/100 ở `thresholds.yaml:152`) vì vậy không bật được trên train + validation. Thang rule score bản 1 thực tế chỉ còn tối đa 90. Bản 2 (`risk_score_v2`, `min_flagged_train: 5`) tự loại cờ này.
- **Không phải lỗi.** LPI cho 0 ngày xác nhận vì 9 ngày kiểm được có buy ratio chỉ 0,50–0,64 và 19–2.335 trader (xem `data/interim/indicators/lpi/events.csv`).
- **Đề xuất:** phiên model báo rõ cột nào bị bỏ vì phương sai 0. **Không** chỉnh trọng số cờ dựa trên tập test.

### F5 (thấp): `vp_ret_total` trùng tiêu chí nhóm A

- FEATURES.md Mục 4 đã xác nhận `vp_ret_total + 1` khớp `price_ratio` của bảng chọn mẫu ở 94/94 token. Baseline ngây thơ (`naive_ret_gt: 1.0`) vì vậy gần như bằng "token thuộc nhóm A".
- Ở cổng 20/11, tỷ lệ ca dương nhóm A là 11/18 (61%), nhóm B 14/74 (19%). Precision và PR-AUC trên A + B **phụ thuộc tỷ lệ A:B do thiết kế chọn mẫu**, không phải tỷ lệ của thị trường. Mô hình có `vp_ret_total` cũng học được "thuộc nhóm A".
- **Đề xuất cho phiên model:** báo thêm chỉ số trên riêng nhóm B (mẫu ngẫu nhiên) và ghi rõ trong báo cáo rằng con số trên A + B không phải ước lượng cho toàn thị trường.

### F6 (nhỏ): test rò rỉ còn thiếu vài mục

- FEATURES.md Mục 5 điểm 2 (`max_input_ts` ≤ mốc as-of trên **bảng đầu ra**) và điểm 5 (không có cột từ GoPlus/DexScreener) chưa có test tự động. Điểm 2 đã được chặn lúc dựng bảng (`build_features.py:347` ném `LeakageError`). Mình kiểm tay bảng hiện tại: 127/127 dòng đạt; không có cột nào tên chứa goplus/dexscreener.
- `quote_usd_price` (`liquidity.py:41-42`) và `creator_swap_features` (`creator.py:91-92`) có lọc cutoff nhưng chưa có ca "thêm dữ liệu sau cutoff thì kết quả không đổi" trong `test_no_leakage.py`.
- **Đề xuất:** phiên kia đang sửa `tests/test_no_leakage.py`, nên gom các test này vào lượt của họ.

### F7 (nhỏ): cửa sổ dump và volume sau dump bị cắt ở mép

- `detect_pump_dumps` nhận chuỗi nến đã cắt ở cutoff (feature) hoặc ở cutoff + H (nhãn). Khi đó cửa sổ tìm dump 48 giờ và `post = vol[d_end+1 : d_end+1+dur]` có thể ngắn hơn thiết kế. Sự kiện vẫn được nhận nếu còn ít nhất 1 nến sau dump.
- **Không rò rỉ** (chỉ dùng dữ liệu được phép), nhưng có thể đếm hoặc bỏ sót sự kiện sát mép. **Đề xuất:** thêm cột `post_window_short` để báo số sự kiện bị ảnh hưởng.

### F8 (nhỏ): wash chỉ đọc khoảng đầu tiên của pool EVM

- `run_wash_trading.py:132` lấy ngày kiểm được từ `meta["ranges"][0]`; `build_features.py:113` nhận bất kỳ khoảng nào. Hiện 0/74 pool EVM có hơn 1 khoảng nên không ảnh hưởng. Nên thống nhất nếu sau này thu bù swap.

### F9 (nhỏ): giá trị khi không còn holder sau loại trừ

- Khi `ranked` rỗng, top-k và HHI trả 0,0, còn Gini trả NaN (`concentration.gini`). Chưa gặp trong dữ liệu. Chỉ cần thống nhất quy ước.

### F10 (lưu ý, ngoài phạm vi ✋ 06/12): validation của rule score bản 2 không còn là tập "chưa nhìn"

- Chú thích ở `thresholds.yaml:192-193` ghi rõ `risk_score_v2` được thiết kế **sau khi** đã xem kết quả validation của bản 1, và các lựa chọn chỉ dùng train. Quy tắc dự án cho phép chỉnh trên train/validation, nên đây **không** vi phạm (tập test vẫn chưa chạm).
- Tuy vậy, số validation của bản 2 không còn là ước lượng ngoài mẫu sạch, vì lựa chọn thiết kế đã chịu ảnh hưởng của validation bản 1.
- **Đề xuất:** khi trình bày ngày 05/12 và trong báo cáo, ghi "validation đã được nhìn khi thiết kế bản 2"; chỉ con số test (chạy một lần) mới là đánh giá ngoài mẫu.

## 3. Đã kiểm và đạt

| Hạng mục | Bằng chứng |
|---|---|
| Lọc as-of trong từng hàm feature | `volume_price.py:32-37`, `trading_graph.py:53-55`, `holder.py:69,108-109`, `liquidity.py:41-42,95-96,113-114`, `creator.py:48,55-56,91-92`, `fresh_wallet.py:65-66,79-83` |
| Số ngày wash/LPI đưa vào bảng là as-of | Wash: `run_wash_trading.py:80` và `:139` (`apply_cutoffs` cho nến và swap). LPI: `run_lpi.py:119` (`lpi_asof`), thống kê swap chỉ ghép vào ngày ≤ cutoff |
| `vp_n_pump_dump_before` chỉ thấy nến ≤ cutoff | `volume_price.py:87,112` |
| LP summary chụp tại cutoff | `scripts/collect_evm_onchain.py:283` (`lp_shares(..., cutoff_ts=snap_ts)`) |
| Đáy pump lùi 23 nến khớp mã tác giả | `pump_dump.py:74`: `range(peak, max(peak-23, 1)-1, -1)` tương đương `range(i, max(0, i-24), -1)` |
| Ví dụ AMM của paper (+300%) | `tests/test_amm.py:7`; công thức price impact feature trùng `price_change_for_quote_in` |
| Ngưỡng không hard-code trong `src/` | Ngưỡng indicator, feature và dung sai holder đều ở `configs/thresholds.yaml` / `chains.yaml` |
| Bảng feature không có tập test | `build_features.py:357-358` từ chối `--splits test`; bảng hiện tại: train 90, validation 37 |
| Indicator có test dương/âm và biên | wash 22, LPI 17, rug 13, P&D 14 test |

## 4. Việc chuyển cho phiên kia

1. F1: báo sinh viên, đề xuất biến thể nhãn "im lặng" làm độ nhạy (chốt trên train + validation trước khi chạy test); đưa 3 token Base vào mẫu kiểm tay.
2. F3, F5: thêm vào kế hoạch đánh giá của model (ablation có biến chuỗi; chỉ số riêng nhóm B).
3. F2, F6: thêm khi sửa `src/`/`tests/` lần tới; không cần chạy lại indicator vì số hiện tại không đổi.
4. F10: ghi chú cách đọc số validation của rule score bản 2 khi trình bày 05/12.
5. Fable review file này cùng các phát hiện trong `src/` (theo lời sinh viên).
