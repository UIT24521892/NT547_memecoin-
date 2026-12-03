# Độ nhạy bộ lọc "còn hoạt động tại cutoff" ($100 / $1.000 / $10.000)

Viết 2026-12-03, sửa theo rà soát độc lập (`docs/reviews/REVIEW_lead_time_active_filter.md`) cùng ngày [claude]. Mã: `scripts/active_filter_sensitivity.py` (test `tests/test_active_filter.py`). Đầu ra: `data/processed/active_filter/` (`by_threshold.csv`, `by_threshold_all_chains.csv`, `ab_subset_by_threshold.csv`, `by_volume_band.csv`, `tokens.csv`, `run.json` có SHA-256 đầu vào). Chạy lại: `.venv/bin/python scripts/active_filter_sensitivity.py`. Nguồn: `data/interim/task2/screening/<chain>/screened.csv` và `data/interim/task2/gate_1811/final_2026-11-20/labels_pre_t2.csv` (nến ngày thu 2026-11-12 đến 2026-11-20 theo `collected_at`: Ethereum tới 20/11, Base tới 18/11, Solana tới 14/11). Chỉ train + validation.

**Phạm vi phải đọc kèm:** đây là **đếm trên tập token đã sàng lọc có cutoff** (1.173 token: Ethereum 121, Base 182, Solana 870), bị chặn bởi trần sàng lọc và lọc trước. **Không phải mẫu thay thế**: không chọn lại A/B, và mẫu A + B thật (92 token) là tập con của tập này. Vì vậy tỷ lệ ca dương ở đây (14,8% tại $1.000, gộp) khác 27,2% của mẫu A + B: mẫu A + B tính trên 92 token đã chọn, còn đây là mọi token qua sàng có cutoff.

## 1. Khái niệm (3 tầng)

**Bộ lọc "còn hoạt động".** (a) Chỉ nhận bạn còn đang chơi ở sân vào tuần cuối, không nhận bạn đã về nhà. (b) Token đạt nếu volume USD trung bình 7 ngày lịch kết thúc ở cutoff ≥ ngưỡng (ngày không có nến = volume 0), chỉ dùng nến ≤ cutoff (`configs/split.yaml` mục `sampling`). (c) Chỉ tính tiệm còn mở cửa và có khách tuần trước ngày khảo sát.

**Độ nhạy (sensitivity).** (a) Đổi nhẹ luật chơi và xem kết quả có đổi nhiều không. (b) Chạy lại phép đếm ở nhiều ngưỡng lân cận ($100 và $10.000, cách $1.000 một bậc 10 lần). (c) Thử khẩu vị món canh với ít muối, vừa, nhiều muối.

**Sụp từ đỉnh trước cutoff.** Giá đóng cửa tại cutoff thấp hơn đỉnh trước cutoff từ 80% trở lên. Có hai định nghĩa "đỉnh", báo cả hai: **đỉnh close** (`pre_cutoff_drop_from_peak` của bảng nhãn, dùng ở bảng chính) và **đỉnh high** (giá cao nhất trong nến ngày ≤ cutoff, tính lại từ `ohlcv_day.csv`, cột `pre_cutoff_drop_from_peak_high`). Chỉ mô tả, làm bối cảnh, không phải nhãn.

## 2. Kết quả (n = số token trong tập sàng; Wilson 95%)

Ca dương = `min_close_drop ≤ −0,8` trong (cutoff, cutoff + 30] hoặc có rug pull; mẫu số là token có dữ liệu nhãn (`label_status = ok`). "Sụp (close)" dùng đỉnh close, "Sụp (high)" dùng đỉnh high.

| Chuỗi | Ngưỡng | Đạt / sàng | Sụp (close) | Sụp (high) | Ca dương / có nhãn | Tỷ lệ dương (Wilson) |
|---|---:|---:|---:|---:|---:|---|
| Ethereum | $100 | 55 / 121 | 15 (27,3%) | 31 (56,4%) | 13 / 51 | 25,5% (15,5–38,9) |
| Ethereum | $1.000 | 41 / 121 | 14 (34,1%) | 23 (56,1%) | 13 / 40 | 32,5% (20,1–48,0) |
| Ethereum | $10.000 | 30 / 121 | 11 (36,7%) | 17 (56,7%) | 12 / 29 | 41,4% (25,5–59,3) |
| Base | $100 | 41 / 182 | 3 (7,3%) | 9 (22,0%) | 7 / 39 | 17,9% (9,0–32,7) |
| Base | $1.000 | 26 / 182 | 3 (11,5%) | 7 (26,9%) | 7 / 24 | 29,2% (14,9–49,2) |
| Base | $10.000 | 14 / 182 | 2 (14,3%) | 5 (35,7%) | 6 / 13 | 46,2% (23,2–70,9) |
| Solana | $100 | 467 / 870 | 135 (28,9%) | 430 (92,1%) | 36 / 467 | 7,7% (5,6–10,5) |
| Solana | $1.000 | 301 / 870 | 122 (40,5%) | 267 (88,7%) | 34 / 301 | 11,3% (8,2–15,4) |
| Solana | $10.000 | 157 / 870 | 85 (54,1%) | 132 (84,1%) | 30 / 157 | 19,1% (13,7–26,0) |
| **Gộp** | không lọc | 1.173 / 1.173 | 201 (17,1%) | 901 (76,8%) | 61 / 1.116 | 5,5% (4,3–7,0) |
| **Gộp** | $100 | 563 / 1.173 | 153 (27,2%) | 470 (83,5%) | 56 / 557 | 10,1% (7,8–12,8) |
| **Gộp** | **$1.000** | 368 / 1.173 | 139 (37,8%) | 297 (80,7%) | 54 / 365 | 14,8% (11,5–18,8) |
| **Gộp** | $10.000 | 201 / 1.173 | 98 (48,8%) | 154 (76,6%) | 48 / 199 | 24,1% (18,7–30,5) |

Số token đủ tiêu chí nhóm A trong tập đạt, theo ngưỡng $100 / $1.000 / $10.000: gộp 31 / 28 / 23 (Ethereum 8 / 7 / 5, Base 4 / 4 / 3, Solana 19 / 17 / 15). Chỉ đếm, không dùng để chọn lại mẫu.

## 3. Số trên chính mẫu A + B (tập con, không chọn lại)

Chỉ giữ 94 token A + B đã chọn ở $1.000 (92 có nhãn) và lọc thêm theo ngưỡng; file `ab_subset_by_threshold.csv`.

| Ngưỡng | Đạt / 94 | Ca dương / có nhãn | Tỷ lệ (Wilson) | Ethereum | Base | Solana |
|---|---:|---:|---|---|---|---|
| $1.000 (mẫu thật) | 94 | 25 / 92 | 27,2% (19,1–37,0) | 7/29 | 5/21 | 13/42 |
| $10.000 | 64 | **23 / 62** | **37,1%** (26,2–49,5) | 7/21 | 4/11 | 12/30 |

Đây là tập con của mẫu đã chọn ở $1.000, **không phải mẫu sẽ có nếu chọn lại ở $10.000**. Ở $100 không làm được nếu không chọn lại (mẫu đã chọn đều qua $1.000); hạ ngưỡng chỉ thêm 3 token đủ tiêu chí A (31 so với 28), nên A + B ở $100 sẽ khác chủ yếu ở nhóm B. Cả hai ngưỡng cho tỷ lệ dương trong 5–50% của cổng PLAN 5.2.

## 4. Nhận xét

1. **Tỷ lệ đạt giảm mạnh theo ngưỡng**: gộp 48% → 31% → 17% của tập sàng. Ở $1.000, 69% token đã qua sàng bị loại vì volume trung bình 7 ngày < $1.000. Đây là phát hiện về **volume**; phần "sụp ngay tuần đầu" của PLAN 4.1 (con số 89% trên bản lưu Solana 13/11) **không so trực tiếp được** với bảng này vì khác định nghĩa đỉnh: trên bản lưu đó, đỉnh high cho 90,2% còn đỉnh close cho 21,1% (theo phép tính của rà soát độc lập; tôi không tái tạo mã gốc của 89%).
2. **Tỷ lệ ca dương tăng khi ngưỡng tăng** ở mọi chuỗi (gộp 5,5% → 10,1% → 14,8% → 24,1%; Solana 4,6% → 7,7% → 11,3% → 19,1%). Hai cách giải thích, chưa phân định được:
   - (i) Ngưỡng thấp giữ token gần chết, giá tại cutoff đã rất thấp nên khó rơi thêm 80%; ngưỡng cao giữ token còn khách và còn "chỗ để sụp".
   - (ii) **Thiếu nến trong cửa sổ nhãn:** token volume thấp có ít nến để ghi nhận mức giảm. Theo dải volume (`by_volume_band.csv`):

| Dải volume 7 ngày | n có nhãn | Trung vị số nến trong cửa sổ nhãn | Ca dương |
|---|---:|---:|---:|
| < $100 | 559 | 6 | 5 |
| $100–$1.000 | 192 | 11 | 2 |
| $1.000–$10.000 | 166 | 16 | 6 |
| ≥ $10.000 | 199 | 24 | 48 |

   Số nến trong cửa sổ nhãn tăng 6 → 11 → 16 → 24 theo dải volume, nên một phần chênh lệch có thể là do cơ hội quan sát, không chỉ do "hết chỗ để sụp". Nhãn dương phụ thuộc rõ vào ngưỡng lọc; kết quả model phải ghi kèm ngưỡng $1.000.
3. **Tỷ lệ "đã sụp từ đỉnh trước cutoff" phụ thuộc định nghĩa đỉnh.** Theo đỉnh close tăng cùng chiều ngưỡng (gộp 17% → 27% → 38% → 49%); theo đỉnh high đi ngược/đi ngang (77% → 84% → 81% → 77%; Solana 95% → 92% → 89% → 84%). Vì vậy không kết luận được "lọc hoạt động có loại bớt token đã sụp hay không" khi chưa chốt định nghĩa đỉnh. Bộ lọc loại token chết hẳn (volume), không loại token đã giảm mạnh nhưng còn giao dịch.
4. **Solana chiếm ưu thế tập sàng** (870/1.173) và có tỷ lệ dương thấp nhất ở mọi ngưỡng; Base chỉ 14–41 token đạt nên khoảng tin cậy rộng.
5. Tập sàng (14,8% tại $1.000) khác mẫu A + B (27,2%) chủ yếu vì mẫu A + B chứa toàn bộ token đủ tiêu chí A (xem đầu tài liệu). Cổng chính thức vẫn tính trên A + B (25/92).

## 5. Kiểm tra và giả định

- Cột `active` lưu sẵn khớp ngưỡng $1.000 của cấu hình: 0 token lệch. Tập 1.173 token khớp 1-1 với bảng nhãn.
- Ngưỡng sụp 80% đọc từ `configs/thresholds.yaml`; ngưỡng volume là tham số dòng lệnh `--thresholds` (mặc định 100 1000 10000).
- Token không có nến trong cửa sổ nhãn (`no_candle_in_window`) bị tách khỏi mẫu số tỷ lệ dương nhưng vẫn tính ở "đạt" và "sụp từ đỉnh".
- Đỉnh high lấy `max(high)` trong nến ngày ≤ ngày cutoff, so với close ngày cutoff; chỉ nến ≤ cutoff.
- `active_volume_usd` tính trong lúc sàng lọc, không tính lại.
