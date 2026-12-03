# IND-1: Wash trading (tái lập từ Mongardini & Mei, USENIX Security 2026)

Viết 2026-11-30 [claude]. Mã: `src/memecoin/indicators/wash_trading.py`. Chạy: `scripts/run_wash_trading.py`. Test: `tests/test_wash_trading.py`, `tests/test_no_leakage.py`. Ngưỡng: `configs/thresholds.yaml` mục `wash_trading` (không hard-code trong `src/`). Mọi kết quả dưới đây chỉ là **dấu hiệu nhất quán với wash trading**, không phải kết luận về hành vi của ai.

## 1. Module làm gì

Hai pha, như paper (§5.2, PDF trang 10):
1. **Sàng lọc** trên nến ngày: ngày nào volume nhảy vọt mà giá gần như đứng yên thì nghi ngờ.
2. **Xác minh** trên swap có địa chỉ ví: xem trong ngày bị nghi, có ví nào mua bán qua lại không (3 tiêu chí: zero-risk, circular volume, coordinated network).

Ngày gắn cờ ở pha 1 mà không có swap thì **chưa xác minh được**, và được đếm riêng, không coi là âm tính.

## 2. Khái niệm (3 tầng)

**Sàng lọc volume tăng vọt, giá phẳng**
- Trẻ 5 tuổi: hôm nay chợ đông gấp nhiều lần hôm qua mà giá kẹo vẫn y nguyên, nghe lạ.
- Định nghĩa: `volume_change = (V_t / V_{t-1} - 1) * 100 > 500` và `|close_t / close_{t-1} - 1| * 100 < 5`. Hôm trước phải là nến thật của đúng ngày liền trước; thiếu nến cho ra "không xác định", không bằng volume 0. Volume hôm trước bằng 0: khoá `screening.prev_volume_zero` = `as_infinite` (mặc định, như `pct_change` của notebook: +inf nên gắn cờ nếu volume hôm nay > 0) hoặc `skip` (không xác định). Hai ngày liên tiếp đều 0 luôn là không xác định.
- Đời thường: quán trà sữa bán gấp 7 lần hôm qua nhưng không ai đổi giá ly trà.

**Zero-risk position**
- Trẻ 5 tuổi: một bạn vừa mua vừa bán đúng bằng nhau, nên cuối ngày bạn đó không thắng không thua mà chợ vẫn thấy "có người mua bán".
- Định nghĩa: với mỗi ví (maker) vừa mua B vừa bán S trong ngày, `|B - S| / (B + S) * 100 <= 2` (công thức từ notebook `wash_trading_detection.ipynb`, cell 18; PDF chỉ ghi "chênh 2%"). Biên 2% lấy dấu `<=`.
- Đời thường: người đổi 100 nghìn thành tiền lẻ rồi đổi lại ngay trong ngày, tiền không đổi nhưng quầy ghi hai giao dịch.

**Circular volume** (tên của paper; **không** phải dò chu trình chuyển token giữa ví)
- Trẻ 5 tuổi: gần như toàn bộ người chơi trong ngày đều vừa mua vừa bán.
- Định nghĩa: `sum(volume của ví có cả mua và bán) / volume ngày * 100 >= 99`. Notebook dùng `> 99`; mã chạy mặc định `>=` (PDF "at least 99%"), `comparison: ">"` chọn được và được chạy trong độ nhạy.
- Đời thường: cả khu chợ chỉ có vài người đứng bán qua bán lại cho nhau.

**Coordinated network**
- Trẻ 5 tuổi: cùng một nhóm bạn xuất hiện ở mọi ngày đáng ngờ.
- Định nghĩa: trong các ngày gắn cờ **và có swap đầy đủ** của một token (tối thiểu `min_days = 2`, theo notebook `total_days > 1`), maker có mặt ở **mọi** ngày đó (không đòi vừa mua vừa bán, như notebook).
- Đời thường: cùng vài gương mặt có mặt mỗi lần quán "đông bất thường".

Một ngày là **sự kiện** (event) nếu thoả ít nhất một trong ba tiêu chí. Bộ lọc `max_unique_makers_per_day` (≤ 50 maker/ngày, chỉ có ở SQL Dune của tác giả) mặc định tắt; khi bật, ngày có > 50 maker bị bỏ **trước** khi tìm maker phối hợp (như tác giả), có test thứ tự này.

## 3. Lựa chọn thiết kế của đồ án (cần nêu trong báo cáo)

1. **Đơn vị lượng cho zero-risk/circular: lượng token quote (WETH hoặc SOL) trong cùng pool và cùng ngày** (`zero_risk.unit: quote`, chốt 2026-11-30 là lựa chọn của đồ án). Lý do: swap đã thu chưa có USD (Solana `usd_method=not_computed`, EVM trống). Chữ trong PDF gợi ý so sánh lượng token, còn mã của tác giả (notebook cell 18) dùng volume USD; đồ án không theo hẳn bên nào và nói rõ như vậy. Tỷ lệ chênh lệch không đổi theo thang đo, nên khác biệt với bản USD chỉ phát sinh khi giá quote biến động giữa các lệnh trong ngày. Mã **đọc khoá này và không tự chuyển đơn vị**: giá trị khác `quote`/`usd` hoặc `usd` khi `amount_usd` chưa đủ thì báo lỗi.
2. **As-of.** Cutoff là một ngày UTC, bao gồm cả ngày đó: giữ dòng có thời điểm < 00:00 UTC ngày cutoff + 1. Script chạy thật cũng đi qua `apply_cutoffs` (lọc theo cutoff từng pool rồi assert lại); test nạp dữ liệu giả qua `load_ohlcv`/`load_swaps` của script và khẳng định không dòng nào sau cutoff lọt qua. Điểm vào `wash_features_as_of(ohlcv, swaps, verifiable, pool, cutoff, th)` lọc đầu vào, gọi `assert_as_of` (ném `LeakageError`) rồi mới tính, và trả `max_input_ts` để test khẳng định ≤ cutoff. `tests/test_no_leakage.py` kiểm tra: dữ liệu tương lai không đổi kết quả, giây cuối ngày cutoff được tính, dòng sau cutoff bị bắt.
3. **Ngày xác minh được.** Swap chỉ thu 7 ngày trước cutoff (PLAN §4.3). Pool EVM chưa hoàn tất bị bỏ hẳn; Solana `swaps_partial=true` chỉ tính các ngày nằm trọn trong phần đã phủ. Pool có số dòng CSV khác số trong manifest/JSON bị bỏ (trạng thái `row_count_mismatch`), vì collector có thể đang ghi thêm. Mỗi ngày gắn cờ ghi lý do không xác minh được ở cột `unverifiable_reason`.
4. **Nhóm.** Chỉ token A/B đã chọn; nhóm C chưa có swap nên không chạy. Tập test không chạy.

## 4. Kết quả thật (train + validation)

Nguồn: `data/interim/task2/screening/{ethereum,base,solana}/{selected,ohlcv_day}.csv` (nến ngày thu 2026-11-12), `data/interim/solana_swaps/` (thu 2026-11-19/20), `data/interim/evm_swaps/{base,ethereum}/pools/` (thu 2026-11-19/20; Ethereum đang thu lại nên số sẽ đổi). Khoảng ngày nến: 2026-06-02 đến 2026-08-30 (đã cắt ≤ cutoff từng token). Chạy lại 2026-11-30 sau khi sửa; số dòng, mtime và sha256 từng tệp đầu vào nằm trong `data/interim/indicators/wash_trading/run_meta.json`. Kết quả chuỗi: `summary_by_chain.csv`.

| Chuỗi | Pool | Pool có swap | Ngày đã sàng | Ngày gắn cờ | Gắn cờ và xác minh được | Ngày sự kiện | Token có sự kiện | Maker liên quan |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | 22 | 19 | 176 | 4 | 3 | 0 | 0 | 0 |
| Ethereum | 30 | 5 | 237 | 0 | 0 | 0 | 0 | 0 |
| Solana | 42 | 34 | 336 | 2 | 2 | 2 (zero-risk) | 2 | 41 |
| Tổng | 94 | 58 | 749 | 6 | 5 | 2 | 2 | 41 |

(So với lần chạy đầu cùng ngày: Solana từ 30 lên 34 pool có swap vì thu thêm; mọi số còn lại không đổi.)

- **Vì sao một ngày gắn cờ chưa xác minh được.** Đã kiểm tra cho cả 6 ngày gắn cờ (`flagged_days.csv`, cột `unverifiable_reason`): 5 ngày xác minh được; 1 ngày (Base, pool `0x0797…`, 2026-06-27) chưa xác minh được vì **nằm ngoài cửa sổ swap** (cửa sổ bắt đầu 2026-06-28), không phải vì thiếu tệp swap. Cả 6 ngày đều thuộc pool đã có swap đầy đủ. Mặt khác, 35 pool chưa có tệp swap (Ethereum 25/30, Solana 8, Base 2) là do thu chưa xong; các pool này hiện **không có ngày gắn cờ nào**, nên chưa làm mất ca nào, nhưng khi thu xong thì phải chạy lại. Mỗi pool A/B có trung vị 8 nến ngày đến cutoff (7–8), nên cửa sổ swap 7 ngày gần như phủ hết nến; số ngày xác minh được nhỏ chủ yếu vì có rất ít ngày gắn cờ (6/749), không phải vì cửa sổ ngắn.
  - **Cập nhật 2026-12-03 (đọc lại `summary_by_chain.csv` hiện tại):** 90/94 pool A/B đã có swap (Base 21/22, Ethereum 27/30, Solana 42/42); kết quả vẫn 6 ngày gắn cờ, 5 xác minh được, 2 ngày sự kiện (Solana, zero-risk). Câu "35 pool chưa có tệp swap" ở trên là tình trạng ngày 30/11.
- Sự kiện: cả hai là zero-risk trên Solana. Pool `86Pnt2ML…`, 2026-08-10: 38 trong 222 maker cân bằng ≤ 2%, họ chiếm **17,58%** volume quote của ngày (không phải đa số); circular 96,6% < 99%. Pool `DNAsDHei…`, 2026-07-04: 3 trong 16 maker, chiếm 16,45% volume ngày; circular 96,5%. Không có coordinated (mỗi token chỉ có 1 ngày gắn cờ xác minh được, dưới `min_days = 2`).
- **Phụ thuộc bộ lọc ≤ 50 maker:** sự kiện của `86Pnt2ML…` (222 maker) **chỉ tồn tại khi bộ lọc tắt** (mặc định). Bật bộ lọc: còn 1 sự kiện (`DNAsDHei…`, 16 maker), 3 maker liên quan.
- Tính lặp lại (`recurrence.csv`): 2 ngày sự kiện ở hai tuần khác nhau, mỗi tuần 1 token; quá ít để nói về xu hướng.
- Độ nhạy (`sensitivity.csv`, đổi từng ngưỡng): volume > 300%: 8 ngày gắn cờ, 3 sự kiện; > 1000%: 4 ngày gắn cờ, 2 sự kiện; |return| < 2%: 0 sự kiện; < 10%: 4 sự kiện; chênh 1% và 5% không đổi số ngày sự kiện (maker 22 và 68); circular ≥ 95%: 2 ngày circular; so sánh `>` thay `>=` không đổi gì; bộ lọc ≤ 50 maker bật: 1 sự kiện. Số ca quá nhỏ để kết luận gì hơn "kết quả nhạy với ngưỡng gắn cờ và bộ lọc maker".

## 5. Hạn chế

- **Mẫu xác minh rất nhỏ** (5 ngày gắn cờ xác minh được trên 749 ngày đã sàng). Không đủ để so tỷ lệ với paper (RQ1); coordinated gần như không thể phát hiện khi mỗi token chỉ có ≤ 1 ngày xác minh được.
- 35 pool chưa có swap (chủ yếu Ethereum); chạy lại khi thu xong.
- Đơn vị quote thay USD (mục 3.1); EVM `trader` là `tx.from` (bot, aggregator, router làm sai lệch "maker"); Solana trader là ví ký giao dịch.
- Chỉ 1 pool chính cho mỗi token; wash trading ở pool khác bị bỏ sót.
- Ngày volume cực nhỏ (vài USD, hoặc 0,001 quote) vẫn bị gắn cờ vì ngưỡng tương đối; đọc kèm `volume_usd`.
- Circular volume của paper không phải bằng chứng chu trình ví–ví; "không phát hiện" không chứng minh hợp lệ; zero-risk có giải thích hợp lệ (market maker, bot arbitrage).
- Chưa kiểm tra thủ công các sự kiện trên (giai đoạn 10–17/12).

## 6. Câu hỏi còn mở cho sinh viên

1. Có cần mở rộng cửa sổ swap cho các ngày gắn cờ ngoài 7 ngày cuối (như paper, PLAN §4.3)? Với mẫu hiện tại nến chỉ có ~8 ngày nên mở rộng ít giúp; điểm nghẽn là số ngày gắn cờ.
2. Nhóm C có cần xác minh swap để đo false positive cho RQ4 không (hiện chưa có swap)?
3. Chạy lại sau khi thu xong Ethereum/Base/Solana.

## 7. Nhóm C (đo false positive)

Chạy 2026-12-02: `.venv/bin/python scripts/run_wash_trading.py --group-c` (đọc `selected_c.csv`, nến `group_c/ohlcv_day.csv`, swap `solana_swaps_c/` và `evm_swaps_c/`; ngưỡng giữ nguyên `configs/thresholds.yaml`; chỉ train + validation, từ chối test). Ra: `data/interim/indicators/group_c/wash_trading/` (cùng schema A/B; cột `status` cho biết pool có swap hay không, pool không có swap vẫn có dòng nhưng `status = no_swap_file`, **không** nên đọc `event_days = 0` của chúng là "không có sự kiện"). Chạy lại được bằng đúng lệnh trên khi swap Ethereum/Base nhóm C thu đủ.

| Chuỗi | Split | Token C | Có swap | Có ngày gắn cờ OHLCV | Có sự kiện xác nhận bằng swap |
|---|---|---:|---:|---:|---:|
| Base | train | 5 | 0 | 0 | 0 |
| Ethereum | train | 9 | 9 | 2 | 0 |
| Ethereum | validation | 5 | 5 | 3 | 1 |
| Solana | train | 9 | 9 | 1 | 1 |
| Solana | validation | 5 | 5 | 2 | 1 |
| Tổng | | 33 | 28 | 8 | 3 |

- Pool thiếu swap: Base 5/5 (Blockscout Base trả 503 từ 01–02/12). Ethereum đủ 20/20 pool C từ tối 02/12 (pool `0x2539…` thu xong, chạy lại: không thêm sự kiện); 3 pool C ở split test chỉ thu, không chạy ở đây.
- Mẫu nhỏ (33 token): chỉ là số đếm để so với A/B, không phải tỷ lệ có ý nghĩa thống kê. Nhóm C **không tính vào chỉ số chính**; ngày "sự kiện" ở token C chỉ là dấu hiệu nhất quán với wash trading theo tiêu chí paper, cần kiểm tay (thanh khoản lớn có thể có bot/market maker hợp lệ), không kết luận lừa đảo.
- Đơn vị quote: ngưỡng wash dùng tỷ lệ trong cùng pool và mọi pool Solana C có một loại quote duy nhất (kiểm 2026-12-02), nên không phụ thuộc SOL/USDC/WETH. `wash_trading.py` không có cờ `mixed_quote` như LPI; nếu sau này gặp pool lẫn nhiều quote thì số lượng quote thô sẽ bị cộng lẫn.
