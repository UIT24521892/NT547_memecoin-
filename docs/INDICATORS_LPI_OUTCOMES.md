# AMM, LPI và hai quy tắc kết cục (rug pull, pump & dump)

Viết 2026-11-30 [claude]. Mã: `src/memecoin/amm/constant_product.py`, `src/memecoin/indicators/{lpi,rugpull,pump_dump}.py`; test: `tests/test_{amm,lpi,rugpull,pump_dump}.py`; chạy thật: `scripts/run_lpi.py`, `scripts/run_outcome_rules.py`. Ngưỡng nằm ở `configs/thresholds.yaml` (mục `lpi`, `rug_pull`, `pump_and_dump`, `sensitivity`); mã nhận dict ngưỡng, không hard-code. Định nghĩa gốc: `docs/THRESHOLD_AUDIT.md`, notebook tác giả `docs/references/dataset/meme_coin_anon-main/{LPI_detection,rug_pull_detection,pump_and_dumps_detection}.ipynb`.

Mọi kết quả dưới đây là **dấu hiệu / nhãn kết cục mô tả hình dạng giá và volume**, không phải kết luận thao túng. Giá tăng hay giảm mạnh tự nó không bao giờ là nhãn.

## 1. Khái niệm (3 tầng)

**Pool AMM x·y = k.** (a) Như trẻ 5 tuổi: một thùng chứa hai loại bi, đồng xu A và bi MEME; ai lấy bi MEME ra thì phải bỏ đồng xu vào sao cho "số xu × số bi" không đổi, nên bi càng ít thì mỗi viên càng đắt. (b) Định nghĩa: pool Uniswap V2 giữ x (quote) và y (token) với x·y = k; giá tức thời = x/y; mua `dy` token cần `dx = x·dy/((y−dy)(1−phí))`. (c) Đời thường: sạp chợ chỉ còn 100 cân gạo; mua 50 cân thì giá mỗi cân vọt lên vì sạp phải "giữ" lượng tiền × gạo cân bằng.
Ví dụ bắt buộc (paper §5.3, trang in 3941): pool 0,01 ETH / 100 MEME, mua 50 MEME cần 0,01 ETH, pool còn 0,02 ETH / 50 MEME, giá từ 0,0001 lên 0,0004 = **+300%** (test `test_paper_example_...`).

**Price impact (tác động giá).** (a) Một lệnh mua đẩy giá lên bao nhiêu. (b) `p'/p − 1` với `p'` là giá tức thời sau lệnh (`price_change_for_quote_in`); khác "trượt giá thực hiện" (giá trung bình mua được so với giá trước, `execution_price_impact`). (c) Một người mua cả xe hàng ở chợ nhỏ sẽ làm giá cả chợ nhảy.

**LPI (Liquidity Pool Price Inflation).** (a) Giá tăng vọt chỉ vì cái thùng quá nông, gần như không có ai khác mua. (b) Pha 1 (nến ngày): giá đóng cửa tăng > 100% so với ngày trước VÀ (volume tăng ≤ 20% HOẶC volume < 1.000 USD). Pha 2 (swap theo ngày): buy volume ≥ 90% volume ngày VÀ ≤ 10 địa chỉ trader (paper §5.3.1, trang in 3941). (c) Một sạp gần như không có khách, chỉ vài người mua liên tục làm giá "tăng" trên bảng.

**Rug pull (nhãn kết cục).** (a) Giá rơi gần như về 0 và không còn ai giao dịch. (b) Ngày D có giá đóng cửa giảm > 99% so với D−1 VÀ volume `window_days − 1 = 2` ngày sau đều < 1% volume ngày D. (c) Cửa hàng đóng cửa sau một ngày đại hạ giá cuối cùng.

**Pump & dump (nhãn kết cục).** (a) Giá bị đẩy lên rất nhanh rồi tuột xuống và hết người mua. (b) Nến giờ: RSI(6) ≥ 80 tại đỉnh; đáy cục bộ trong 23 nến giờ trước đỉnh (cách của artifact, sinh viên chọn 02/12; lùi 24 giờ theo timestamp là độ nhạy); tăng ≥ 50% đáy→đỉnh với volume trung bình pha pump lớn hơn pha trước cùng độ dài ≥ 500%; trong 48 giờ sau đỉnh giảm ≥ 30%; volume trung bình sau đáy dump < 50% volume pha pump. (c) Giá chợ đen cuối tuần tăng vù lên rồi sập sau khi người bán ôm lời.

**RSI (Relative Strength Index).** (a) Điểm "đã chạy quá nhanh chưa". (b) `RSI = 100·G/(G+L)`, G và L là trung bình tăng/giảm theo làm mượt Wilder: giá trị đầu = trung bình giản đơn của `n` mức đổi đầu, sau đó `avg = (avg_trước·(n−1)+x)/n`. (c) Điểm mệt của vận động viên sau khi chạy nước rút.

## 2. Thiết kế mã

- `amm/constant_product.py`: `spot_price`, `quote_in_for_token_out`, `token_out_for_quote_in`, `price_after_buy`, `price_change_for_quote_in/token_out`, `execution_price_impact`; tham số `fee` (phí tính trên đầu vào, reserve mới gồm cả phần phí như Uniswap V2). Đầu vào sai (reserve ≤ 0, mua ≥ toàn bộ reserve, fee ∉ [0,1)) ném `ValueError`. Chưa dùng trong LPI pha 1/2 (xem Mục 6): dành cho feature "price impact lệnh $100".
- `indicators/lpi.py`: `screen_daily`/`lpi_candidates` (pha 1), `daily_swap_stats` + `verify_days` (pha 2), `verifiable_days` (ngày nào có đủ swap để kiểm chứng), `lpi_asof` (chỉ nến ≤ ngày cutoff), `missed_by_gap`.
- `indicators/rugpull.py`: `detect_rug_pulls` (không có cửa sổ), `rug_pull_in_window` (nhãn trong (cutoff, cutoff+H]).
- `indicators/pump_dump.py`: `rsi_wilder`, `detect_pump_dumps`, `pump_dump_in_window`.
- Các hàm không biết "cutoff"; wrapper `*_asof` / `*_in_window` ép cửa sổ. Test rò rỉ: trong từng file test và tập trung ở `tests/test_no_leakage_outcomes.py` (phá dữ liệu sau cửa sổ thì kết quả không đổi; sự kiện trả về không vượt cửa sổ; cutoff naive = UTC). `tests/test_no_leakage.py` do agent khác phụ trách.
- Script ghi vào mỗi `run.json` dấu vân tay từng file đầu vào (số dòng CSV, byte, mtime, sha256) và bỏ pool có số dòng swap CSV lệch với manifest/JSON (lý do ghi ở `tokens.csv` cột `swap_status` và `swap_pools_skipped` trong `run.json`).

## 3. Quyết định ở chỗ định nghĩa mơ hồ

| Điểm | Quyết định | Lý do |
|---|---|---|
| Nến hôm trước bị thiếu (LPI) | Không gắn cờ, đặt `prev_day_missing`; đếm riêng `missed_by_gap` | Thiếu nến ≠ volume 0 (cùng nguyên tắc với rug pull). Mã tác giả dùng `pct_change` theo vị trí nên coi nến cách nhiều ngày là "hôm trước" |
| Volume hôm trước = 0, hôm nay > 0 | `prev_volume_zero: as_infinite` (config): tăng vô hạn (không thoả "≤ 20%"); vẫn có thể gắn cờ qua "volume < $1.000". `skip`: bỏ hẳn các ngày đó | Khớp pandas của tác giả (inf) |
| Pha 2 so sánh buy ratio | Dùng khoá `comparison` của config (`>=`, paper); mã tác giả dùng `>` | Config ghi cả hai; chọn PDF |
| Pha 2 "volume" | `lpi.verification.volume_unit: quote` (config): lượng **quote** (SOL/WETH), vì swap chưa có USD; `usd` được hỗ trợ nhưng ném lỗi nếu `amount_usd` chưa điền đủ; giá trị khác cũng ném lỗi. Cờ `mixed_quote` loại pool lẫn nhiều quote | Tỷ lệ mua không phụ thuộc đơn vị nếu một loại quote |
| Rug pull: ngày sau thiếu nến | Đọc `missing_candle_is_zero_volume`: `false` (hiện tại) → `status=unconfirmed_missing`; `true` → nến thiếu tính volume 0 (ngoại trừ ngày sau hết dữ liệu được phép dùng, luôn "chưa quan sát"). `volume_reference` khác `drop_day` ném lỗi. Nhãn token (`token_rug_label`) chỉ đúng khi có sự kiện `confirmed`; `unconfirmed_missing` KHÔNG phải nhãn rug pull (quyết định 2026-11-30), báo thành một loại riêng | Token chết hẳn không còn nến nên chỉ ở mức "chưa xác nhận" |
| Rug pull: ngày D−1 thiếu | Bỏ qua | Không có giá tham chiếu hôm trước |
| Rug pull: `window_days = 3` | ngày sập + 2 ngày sau | Theo mã (`iloc[1:]` của cửa sổ 3), docstring tác giả ghi "+3 ngày" |
| P&D: `>= 80`, `>= 50%`, `>= 500%`, `>= 30%` | Khoá `pump_and_dump.comparison` (`>=` mã tác giả, hiện tại; `>` chữ PDF) áp cho RSI, mức pump, tăng volume, mức dump. Volume sau dump luôn so `<` ngưỡng (đúng mã tác giả) | Chênh chỉ ở đúng biên |
| P&D: lookback | `lookback_basis: candles` (**mặc định từ 02/12, sinh viên chọn**): lùi `lookback_candles_artifact` = 23 nến theo vị trí như mã tác giả (không xét nến đầu chuỗi); `time` (độ nhạy): ≤ 24 giờ trước đỉnh theo timestamp (gồm cả mép) | Nến giờ GeckoTerminal bị thưa nên lùi theo vị trí có thể trải qua nhiều ngày |
| P&D: volume trước pump, sau dump | Trung bình theo **số nến** (như mã), cùng độ dài `pump_duration` nến; volume trước = 0 thì coi không đạt; sau dump không có nến thì không đạt | Đúng mã tác giả |
| P&D: dump 48 giờ | theo timestamp; lấy mức giảm sâu nhất | Mã lấy 48 nến kế |
| P&D: RSI trên chuỗi nến thưa | RSI tính trên chuỗi nến có thật như `talib.RSI` trên dữ liệu của tác giả; `has_gaps` đánh dấu sự kiện có khoảng thiếu nến | Giờ không có giao dịch không được GeckoTerminal trả nến |
| P&D: khử trùng và gộp | Theo `pump_start` giữ đỉnh sau cùng (như notebook; số này = "kiểu tác giả", file `events_unmerged.csv`). Sau đó `merge_overlapping_events: true` gộp các phát hiện có khoảng pump→dump chồng nhau thành một đợt (episode; đại diện = phát hiện pump lớn nhất, `n_detections` = số phát hiện đã gộp) | Mã tác giả đếm lặp một đợt vì lệnh nhảy chỉ số trong vòng `for` không có tác dụng |
| P&D trong cửa sổ nhãn | Giữ sự kiện có `pump_start` ≥ 00:00 UTC ngày cutoff+1 và `dump_end` < hết ngày cutoff+H. **Lưu ý:** với sự kiện ở đầu cửa sổ, RSI (làm nóng) và cửa sổ volume "trước pump" lấy dữ liệu từ trước cutoff. Đó là hàm của quá khứ, không phải rò rỉ feature (không dùng dữ liệu sau cutoff + H), nhưng nhãn vì thế không hoàn toàn chỉ dựa trên dữ liệu trong cửa sổ | Nhãn phải nằm hẳn trong (cutoff, cutoff+H]; RSI Wilder cần lịch sử |
| Cutoff không có múi giờ | Hiểu là UTC (cả ba wrapper); có test | Tránh `TypeError` |
| Ngày cutoff trong LPI as-of | Gồm nến của ngày cutoff (khớp PLAN: giá tại cutoff = close ngày cutoff) | PLAN Mục 5.2 |

### Kiểm tra RSI so với `talib.RSI`
Môi trường không có TA-Lib và không gọi mạng nên không so trực tiếp được. Cách đã làm (trong `tests/test_pump_dump.py`): (1) cài đặt đúng thuật toán đã tài liệu hoá của TA-Lib (khởi tạo bằng trung bình giản đơn `period` mức đổi đầu, làm mượt Wilder, NaN ở `period` vị trí đầu, trả 0 khi G+L = 0); (2) so khớp tới 1e-9 với một cài đặt độc lập bằng `pandas.ewm(alpha=1/period)` có hạt giống SMA; (3) so với bảng RSI-14 kinh điển của Wilder/StockCharts (70,53; 66,32; ...), lệch tối đa 0,07 vì bảng đó làm tròn lãi/lỗ 2 số lẻ (giá trị chính xác 70,46). **Chưa** so với đầu ra thật của `talib` trên dữ liệu thật; nếu có thể nên chạy một lần ở máy có TA-Lib.

## 4. Kết quả thật (train + validation, chưa chạy test)

Chạy lại 2026-11-30 (sau khi sửa theo rà soát độc lập). Nến ngày: `data/interim/task2/screening/{ethereum,base,solana}/ohlcv_day.csv` (đến 2026-11-11) và `group_c/ohlcv_day.csv` (đến 2026-11-18; thu 2026-11-12..20). Nến giờ: `data/interim/ohlcv_sample/round1/ohlcv.csv` (thu 2026-11-19, 2026-05-27..11-18). Token: `selected.csv` ba chuỗi + `selected_c.csv` (127 token A/B/C); cutoff train 2026-06-09..07-13, validation 2026-08-13..08-30; H = 30. Swap: Solana `data/interim/solana_swaps/` (manifest 49 dòng, đã lớn hơn lần chạy đầu), EVM `data/interim/evm_swaps/{base,ethereum}/pools/` (thu 2026-11-19..21; Ethereum đang thu lại). Dấu vân tay file và pool swap bị bỏ nằm trong `run.json` mỗi thư mục.

### 4.1 LPI (feature, chỉ dữ liệu ≤ cutoff) — `data/interim/indicators/lpi/`

> **Cập nhật 2026-12-03 (đọc lại `events.csv` hiện tại, sau khi thu đủ swap Ethereum và sửa bộ đọc Solana):** 11 ngày cờ pha 1 / 10 token; **9 ngày kiểm chứng được** bằng swap (2 ngày Ethereum A `collection_incomplete`); **0 xác nhận** (buy ratio 0,50–0,64; 19–2.335 trader). Bảng và đoạn dưới là số của lần chạy 2026-11-30, giữ để đối chiếu.

| Chuỗi | Nhóm | Token | Ngày cờ pha 1 | Token có cờ | Kiểm chứng được bằng swap | Xác nhận pha 2 |
|---|---|---:|---:|---:|---:|---:|
| Ethereum | A | 4 | 3 | 2 | 0 | 0 |
| Ethereum | B | 26 | 1 | 1 | 0 | 0 |
| Ethereum | C | 14 | 0 | 0 | 0 | 0 |
| Base | B | 22 | 2 | 2 | 1 | 0 |
| Base | C | 5 | 0 | 0 | 0 | 0 |
| Solana | A | 15 | 4 | 4 | 1 | 0 |
| Solana | B | 27 | 1 | 1 | 1 | 0 |
| Solana | C | 14 | 0 | 0 | 0 | 0 |
| **Tổng** | | 127 | **11** | **10** | **3** | **0** |

So với lần chạy đầu: 11 ngày cờ / 3 kiểm chứng được / 0 xác nhận, không đổi. Số token có swap dùng được tăng nhờ manifest Solana lớn thêm (train 20→23, validation 10→11 trên tổng 36/20), nhưng các pool mới thêm không chứa ngày bị cờ nào. Ba ngày kiểm chứng được đều bị pha 2 loại: Base B 2026-06-04 (buy ratio 0,52; 468 trader), Solana B 2026-06-14 (0,51; 287), Solana A 2026-08-12 (0,59; 291); cần ≥ 0,90 và ≤ 10 trader.

**Nút thắt là thu swap chưa đủ, không phải độ dài cửa sổ 7 ngày.** Đã kiểm tra cả 8 ngày chưa kiểm chứng được (cột `in_7d_window` và `unverifiable_reason` trong `events.csv`): cả 8 đều nằm TRONG 7 ngày đến cutoff, và đều có `unverifiable_reason = no_swap_source` (pool chưa có file swap/chưa vào manifest): Ethereum 4, Base 1, Solana 3. Toàn bộ 11 ngày cờ đều nằm trong cửa sổ 7 ngày. Vì vậy "0 xác nhận" chưa nói được gì về tỷ lệ LPI thật; khi thu thêm swap, số ngày kiểm chứng được có thể tăng lên tới 11. Lưu ý: swap chỉ phủ 7 ngày trước cutoff, nên các ngày cờ xa hơn 7 ngày (nếu có ở token khác) sẽ không kiểm chứng được. Ở 127 token: 58 pool có swap dùng được, 68 chưa có nguồn swap, 1 thu chưa xong.
1 ngày ở Ethereum A bị bỏ vì thiếu nến hôm trước (`missed_by_gap`).
Độ nhạy (`sensitivity.csv`): `return_pct_gt` 50 / 100 / 200 → 28 / 11 / 3 ngày cờ, 13 / 3 / 1 kiểm chứng được, 0 xác nhận ở cả ba; `min_buy_ratio` 0,80 / 0,90 / 0,95 và `max_unique_traders` 5 / 10 / 20 không đổi kết quả (0 xác nhận; các ngày kiểm chứng được cách ngưỡng rất xa).

### 4.2 Rug pull — `data/interim/indicators/rug_pull/`
Cửa sổ (cutoff, cutoff+30], nến ngày, 127 token. Quyết định 2026-11-30: ca `unconfirmed_missing` **không** phải nhãn rug pull, báo thành loại riêng.

Mức token: **1 token có nhãn rug pull** (`confirmed`); 3 token chỉ có sự kiện chưa xác nhận (báo riêng); 4 token có ít nhất một sự kiện nếu chấp nhận cả hai loại. 2 token (Ethereum 1, Base 1) không có nến ngày nào trong cửa sổ.
Mức sự kiện: 6 sự kiện trên 4 token (1 `confirmed`, 5 `unconfirmed_missing`). Một pool Ethereum có cả một sự kiện confirmed lẫn một sự kiện chưa xác nhận về sau; một pool Base có hai ngày sập liên tiếp đều chưa xác nhận:

| Chuỗi | Pool (rút gọn) | Ngày sập | Mức giảm | Volume ngày sập (USD) | Trạng thái |
|---|---|---|---:|---:|---|
| Ethereum A | 0xa960…79f1 | 2026-06-16 | −100,0% | **0,05** | chưa xác nhận (2 ngày sau không có nến) |
| Ethereum A | 0x6413…48b5 | 2026-07-08 | −99,37% | 99.191,59 | **confirmed** (2 ngày sau: 24 và 321 USD) |
| Ethereum A | 0x6413…48b5 | 2026-07-14 | −99,91% | **0,81** | chưa xác nhận |
| Base B | 0x40e5…c68d | 2026-08-21 | −100,0% | 341.799,58 | chưa xác nhận (không có nến sau) |
| Base B | 0x980f…9c35 | 2026-07-09 | −99,97% | 2.023,32 | chưa xác nhận (1 ngày sau 6,64 USD, 1 ngày thiếu) |
| Base B | 0x980f…9c35 | 2026-07-10 | −100,0% | **6,64** | chưa xác nhận |

Ba sự kiện chưa xác nhận có volume ngày sập chỉ khoảng 0,05, 0,81 và 6,64 USD: đó là giao dịch bụi trên pool đã gần như trống, mức giảm giá −100% của nến này không cho thấy một cú sập thanh khoản đáng kể. Hai ca còn lại (Base 341.799 USD không có nến sau; Base 2.023 USD) mới là ứng viên thực sự, nhưng thiếu dữ liệu những ngày sau nên chưa đủ điều kiện nhãn. Việc coi nến thiếu là volume 0 là một quyết định về định nghĩa nhãn (khoá `missing_candle_is_zero_volume`) cần sinh viên duyệt, không phải công tắc để đổi cho tiện.

### 4.3 Pump & dump — `data/interim/indicators/pump_dump/`
Cửa sổ (cutoff, cutoff+30], nến giờ round 1. Đo lại (không sao chép), `sensitivity.csv`:

| `lookback_basis` | `comparison` | Gộp chồng | Sự kiện/đợt | Token | Trong đó A+B | Có khoảng thiếu nến |
|---|---|---|---:|---:|---:|---:|
| time (hiện tại) | >= (hiện tại) | không (kiểu tác giả) | 26 | 19 | 24 | 21 |
| time | > | không | 26 | 19 | 24 | 21 |
| candles (23 nến) | >= | không | 17 | 15 | 16 | 14 |
| candles | > | không | 17 | 15 | 16 | 14 |
| **time** | **>=** | **có (cấu hình hiện tại)** | **23** | **19** | 22 | 20 |
| time | > | có | 23 | 19 | 22 | 20 |
| candles | >= | có | 17 | 15 | 16 | 14 |
| candles | > | có | 17 | 15 | 16 | 14 |

**Mặc định từ 02/12 (lùi 23 nến, gộp chồng): 17 đợt, 15 token, A+B 16, 14 đợt có khoảng thiếu nến:** Ethereum B 3 đợt/3 token, Base B 2/2, Solana A 8/7, Solana B 3/2, Solana C 1/1; nhóm C Ethereum/Base: 0. Theo 24 giờ (độ nhạy, trước đây là mặc định): 23 đợt, 19 token; 20 đợt có khoảng thiếu nến: Ethereum B 5 đợt/4 token, Base B 3/3, Solana A 9/7, Solana B 5/4, Solana C 1/1. Gộp chồng làm 26 phát hiện còn 23 đợt (Solana A 10→9, B 6→5, C 2→1). Đổi `>=` thành `>` không đổi kết quả trên dữ liệu này. Chênh lệch lớn nhất đến từ cách lùi tìm đáy: lùi theo 23 nến vị trí (cách của tác giả) cho 17/15 so với 26/19 theo 24 giờ. Chiều chênh theo hướng ít sự kiện hơn khi lùi theo nến, nên đếm theo giờ không so trực tiếp được với cách đếm của tác giả khi chuỗi thưa. Vì vậy báo cáo chính dùng 23 nến (so được với paper) và nêu số theo 24 giờ làm độ nhạy.
**Phần còn tính theo số nến:** RSI, cửa sổ volume "trước pump" (cùng số nến với pha pump) và cửa sổ volume "sau dump" đều đếm theo số nến, không theo giờ. Với nến giờ thưa (giờ không giao dịch không có nến), cửa sổ "độ dài bằng pha pump" trước pump có thể trải dài hơn nhiều giờ so với pha pump, nên so sánh volume trước/trong pump có thể không công bằng về thời gian. 14/17 đợt (mặc định) có khoảng thiếu nến.

## 5. Hạn chế
- **x·y = k chỉ đúng cho pool kiểu V2.** Pool Uniswap V3/V4 và bonding curve có thanh khoản tập trung nên price impact tính từ reserve tổng sẽ sai; không dùng module `amm` cho các pool đó (Base có ~90% pool mới là V4).
- Swap chưa có USD nên pha 2 dùng lượng quote; swap chỉ phủ 7 ngày đến cutoff.
- `swaps_partial=true` (1 token Solana) chỉ tin các ngày sau `covered_from`; EVM chỉ dùng pool `complete` và có số dòng khớp JSON.
- Mẫu nhỏ (11 ngày cờ LPI; 1 token rug pull có nhãn; 17 đợt P&D): chỉ mô tả, không suy luận thống kê.
- Nến giờ thưa ảnh hưởng RSI và trung bình volume P&D (xem 4.3). Nhãn P&D đầu cửa sổ dùng RSI và volume tham chiếu của giai đoạn trước cutoff (không phải rò rỉ).
- Nhãn kết cục không phân biệt thao túng với sụp giá theo thị trường chung; cần bằng chứng hành vi (AGENTS.md Mục 12).

## 6. Câu hỏi mở cho sinh viên
1. Rug pull: hai ca Base có volume ngày sập lớn mà thiếu nến sau (341.799 và 2.023 USD) có cần kiểm tay bằng explorer để phân loại không? (Quyết định hiện tại: không phải nhãn.)
2. ~~Cách lùi tìm đáy P&D~~ **Đã chốt 02/12 (sinh viên): 23 nến như artifact** (17 đợt); 24 giờ (23 đợt) báo làm độ nhạy.
3. Có cần chạy `talib.RSI` thật một lần để đối chiếu không?

## 7. Nhóm C (đo false positive cho LPI)

Chạy 2026-12-02: `.venv/bin/python scripts/run_lpi.py --group-c` (chỉ token C, swap `solana_swaps_c/` và `evm_swaps_c/`, ngưỡng giữ nguyên, chỉ train + validation, từ chối test). Ra: `data/interim/indicators/group_c/lpi/` (cùng schema; `tokens.csv` có `swaps_available` và `swap_status`, pool chưa có swap ghi `no_swap_source`, không nên đọc `n_confirmed = 0` của chúng là "đã kiểm chứng và không có"). Lưu ý: file `indicators/lpi/` của A/B vẫn chứa cả các dòng C (đọc từ nến) mà chưa có swap C; không đổi, nên số liệu nhóm C đáng tin là ở thư mục `group_c/`.

| Chuỗi | Split | Token C | Có swap | Có ngày gắn cờ pha 1 (OHLCV) | Xác nhận pha 2 (swap) |
|---|---|---:|---:|---:|---:|
| Base | train | 5 | 0 | 0 | 0 |
| Ethereum | train | 9 | 9 | 0 | 0 |
| Ethereum | validation | 5 | 5 | 0 | 0 |
| Solana | train | 9 | 9 | 0 | 0 |
| Solana | validation | 5 | 5 | 0 | 0 |
| Tổng | | 33 | 28 | 0 | 0 |

- Không token C nào bị gắn cờ LPI pha 1 (kể cả ở mọi giá trị trong lưới độ nhạy), nên pha 2 không có gì để xác nhận. Pool thiếu swap: Base 5/5 (Blockscout Base 503); chúng cũng không có ngày gắn cờ nên chưa làm mất ca nào. Ethereum đủ swap từ tối 02/12 (chạy lại, kết quả không đổi).
- Pha 1 dùng volume USD từ nến (không phụ thuộc quote); pha 2 dùng `buy_ratio` theo lượng quote và loại ngày lẫn nhiều quote (`mixed_quote`), nên không phụ thuộc SOL/USDC/WETH.
- Nhóm C không tính vào chỉ số chính; mẫu 33 token chỉ để đo false positive (RQ4). Dùng từ "dấu hiệu", không kết luận lừa đảo.
