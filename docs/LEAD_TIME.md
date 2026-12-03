# Lead time: dấu hiệu trước cutoff xuất hiện trước sụp giá bao nhiêu ngày (claim C4)

Viết 2026-12-03, sửa theo rà soát độc lập (`docs/reviews/REVIEW_lead_time_active_filter.md`) cùng ngày [claude]. Mã: `scripts/analyze_lead_time.py` (test `tests/test_lead_time.py`). Đầu ra: `data/processed/lead_time/` (`tokens.csv`, `collapse_distribution.csv`, `signals_2x2.csv`, `signals_2x2_by_group.csv`, `lead_times.csv`, `run.json` có SHA-256 từng file đầu vào). Chạy lại: `.venv/bin/python scripts/analyze_lead_time.py`. Chỉ dữ liệu đã thu, split train + validation, token A + B. Mọi số bên dưới sinh từ các file đầu ra đó. Đây là phân tích **mô tả**, không phải kiểm định có sức mạnh thống kê (n nhỏ).

## 1. Khái niệm (3 tầng)

**Lead time (thời gian báo trước).** (a) Trẻ 5 tuổi: trời có mây đen trước cơn mưa mấy ngày. (b) Học thuật: với token dương tính, `lead = ngày sụp − ngày xuất hiện dấu hiệu đầu tiên (≤ cutoff)`, tính bằng ngày UTC. (c) Đời thường: tiệm nail vắng khách và đổi bảng giá bất thường 2 tuần trước khi đóng cửa.

**Kiểm định Fisher exact.** (a) Hai nhóm bạn, xem nhóm nào "hay có bóng bay" hơn, mà không bị lừa bởi số bạn quá ít. (b) Với bảng 2×2 (có/không dấu hiệu × dương/âm), tính xác suất chính xác của các bảng cực đoan bằng hoặc hơn nếu dấu hiệu độc lập với nhãn (hai phía). (c) Hai lớp học, mỗi lớp 10 bạn, hỏi lớp nào có nhiều bạn đeo kính hơn một cách có ý nghĩa.

## 2. Định nghĩa dùng

- Mẫu: A + B đã chọn, cutoff ở train/validation, `label_status = ok`: **92 token** (A 18, B 74; Ethereum 29, Base 21, Solana 42). Nguồn: `data/interim/task2/gate_1811/final_2026-11-20/labels_pre_t2.csv`; nến ngày `data/interim/task2/screening/<chain>/ohlcv_day.csv` (thu 2026-11-12 đến 2026-11-20 theo cột `collected_at`: Solana 12–14/11, Base 13–18/11, Ethereum 12–20/11); nến giờ `data/interim/ohlcv_sample/merged/ohlcv.csv` (thu 2026-11-19 và 2026-11-30).
- **Sự kiện sụp**: ngày đầu tiên trong (cutoff, cutoff + 30] mà `close ≤ 20% × close tại cutoff` (ngưỡng đọc từ `configs/thresholds.yaml`, `target.severe_crash_min_drop = 0,80`); nếu có rug pull xác nhận sớm hơn thì lấy ngày đó. **Ca dương = có sự kiện sụp.** Kiểm: **25/92 = 27,2%**, khớp bảng cổng; script dừng nếu số này lệch. 24 ca chỉ là sụp giá; **1 ca (Ethereum `0x6413…48b5`, cutoff 06/07) có rug pull xác nhận đúng ngày sụp giá đầu tiên 08/07** (ghi `price_drop_and_rug_pull`). Không có ca nào dương chỉ nhờ rug pull.
- Dấu hiệu (chỉ dữ liệu ≤ ngày cutoff; số đếm `wash_screen`, `lpi_screen`, `pump_dump` tính lại khớp `features.csv`, 0 lệch):

| Dấu hiệu | Nguồn | Thời điểm |
|---|---|---|
| `wash_screen` | nến ngày: volume tăng > 500% và \|giá\| < 5% | ngày nến |
| `wash_event` | wash xác minh bằng swap (`wash_trading/events.csv`) | ngày nến |
| `lpi_screen` | LPI pha 1: giá đóng tăng > 100% trong ngày mà volume không tăng tương ứng (≤ 20%) hoặc < $1.000. **Chỉ là cờ sàng lọc theo giá/volume**; pha 2 (swap) chưa xác nhận ca nào (xem 4.1) | ngày nến |
| `lpi_confirmed` | LPI pha 2 (swap) | ngày nến |
| `pump_dump` | đợt pump & dump nến giờ kết thúc ≤ cutoff | ngày `dump_end` |
| `holder_top10` / `holder_fresh` | `hc_top10_gt_threshold` / `hc_fresh_gt_threshold = 1` (`features.csv`) | **= cutoff** |

Token không có dữ liệu cho một loại dấu hiệu bị tách khỏi mẫu số của loại đó (cột `n_evaluable`): `pump_dump` cần ít nhất một nến giờ ≤ cutoff (2 token âm không có nên n = 90); `wash_event`/`lpi_confirmed` cần mọi ngày gắn cờ của token đều xác minh được (hiện mọi ngày đều xác minh được nên n = 92); holder cần snapshot dùng được.

## 3. Kết quả

### 3.1 Từ cutoff đến sụp (25 ca dương)

Trung vị **9 ngày**, trung bình 10,0, khoảng 1–28; 10/25 (40%) sụp trong 7 ngày đầu, 18/25 (72%) trong 14 ngày đầu (`collapse_distribution.csv`).

### 3.2 Tỷ lệ có dấu hiệu: ca dương vs ca âm (Fisher exact hai phía)

| Dấu hiệu | n xét | Dương có / không | Âm có / không | Tỷ lệ dương | Tỷ lệ âm | p |
|---|---:|---:|---:|---:|---:|---:|
| wash_screen | 92 | 1 / 24 | 4 / 63 | 4,0% | 6,0% | 1,000 |
| wash_event (xác minh swap) | 92 | 0 / 25 | 2 / 65 | 0% | 3,0% | 1,000 |
| lpi_screen (cờ giá, pha 2 không xác nhận) | 92 | 6 / 19 | 3 / 64 | 24,0% | 4,5% | 0,011 (xem 3.3) |
| lpi_confirmed | 92 | 0 / 25 | 0 / 67 | 0% | 0% | không tính được |
| pump_dump (≤ cutoff) | **90** | 7 / 18 | 14 / **51** | 28,0% | 21,5% | 0,581 |
| holder_top10 | 69 (dương 14) | 6 / 8 | 23 / 32 | 42,9% | 41,8% | 1,000 |
| holder_fresh | 24 (dương 4) | 0 / 4 | 1 / 19 | 0% | 5,0% | 1,000 |
| Gộp: wash_screen \| lpi_screen \| pump_dump | 90 | 13 / 12 | 19 / 46 | 52,0% | 29,2% | 0,052 |

(So với bản đầu: sửa mẫu số `pump_dump` và dòng gộp sau khi tách 2 token không có nến giờ; dòng gộp từ p = 0,049 thành 0,052, không còn dưới 0,05.)

### 3.3 Phân tầng `lpi_screen` theo nhóm A/B, và "thuộc nhóm A"

Nhóm A = giá đóng tại cutoff ≥ 2 lần ngày giao dịch đầy đủ đầu tiên (xếp nhóm chỉ bằng dữ liệu ≤ cutoff). File `signals_2x2_by_group.csv`.

| Tầng | Dấu hiệu | Dương có / không | Âm có / không | p |
|---|---|---:|---:|---:|
| Nhóm A (n = 18) | lpi_screen | 4 / 7 | 1 / 6 | 0,596 |
| Nhóm B (n = 74) | lpi_screen | 2 / 12 | 2 / 58 | 0,160 |
| A + B (n = 92) | lpi_screen | 6 / 19 | 3 / 64 | 0,011 |
| A + B (n = 92) | thuộc nhóm A | 11 / 14 | 7 / 60 | **0,0008** (tỷ số chênh 6,7) |

Chỉ riêng việc thuộc nhóm A đã tách dương/âm mạnh bằng hoặc hơn `lpi_screen` (tỷ số chênh 6,7 so với 6,7). Trong từng nhóm, `lpi_screen` không còn p < 0,05. **Chưa tách được tín hiệu LPI khỏi việc token đã tăng mạnh trước cutoff.** (Theo AGENTS Mục 12, giá tăng chỉ là bối cảnh, không phải bằng chứng thao túng.)

### 3.4 Lead time tách hai phần

Lead tổng = (ngày dấu hiệu → cutoff) + (cutoff → sụp). Vì dấu hiệu bị chặn ≤ cutoff và sụp > cutoff nên lead tổng luôn ≥ 1 theo cách dựng; phần có nghĩa về "báo trước" là phần thứ nhất. Chi tiết từng ca: `lead_times.csv`; tóm tắt: `signals_2x2.csv`.

| Dấu hiệu | Phần 1: dấu hiệu → cutoff, ca dương (n; trung vị; min–max) | Phần 1, ca âm có cờ | Phần 2: cutoff → sụp, ca dương có dấu hiệu | Lead tổng, ca dương |
|---|---|---|---|---|
| lpi_screen | 6; 5; 2–6 (ngày: 2, 2, 5, 5, 6, 6) | 3; 5; 5–6 | 6; 12; 1–20 | 17; 3–24 |
| pump_dump | 7; 3; 1–6 | 14; 3; 0–5 | 7; 10; 2–20 | 13; 8–24 |
| wash_screen | 1; 3 | 4; 3; 1–6 | 1; 7 | 10 |
| holder_* | = 0 theo cách dựng (thời điểm = cutoff) | | | không có nghĩa |

**Dấu hiệu chỉ xuất hiện 2–6 ngày trước cutoff** (LPI) và 1–6 ngày (pump & dump), và ca âm có cờ cũng cách cutoff 5–6 ngày (LPI), 0–5 ngày (pump & dump): không khác ca dương. Phần lớn "lead" 13–17 ngày là quãng cutoff → sụp (trung vị 10–12 ngày), không phải dấu hiệu đến sớm.

## 4. Nhận xét trung thực

1. **`lpi_screen` là cờ giá, không phải LPI được xác nhận.** Trên 92 token: wash 5/5 ngày gắn cờ xác minh được bằng swap (2 là sự kiện, cả hai ở token âm, 3 không); LPI 9/9 ngày gắn cờ pha 1 xác minh được và **0/9 qua pha 2** (buy ratio 0,50–0,64 so với ngưỡng ≥ 0,90; số trader duy nhất 19–2.335 so với ngưỡng ≤ 10). Nghĩa là dấu hiệu duy nhất có p < 0,05 là cờ sàng lọc theo giá mà chính phép xác minh của paper đã bác cả 9 ca; "wash/LPI không phân biệt được" ở đây không phải do thiếu phủ swap trên các ngày gắn cờ.
2. **Không tách được `lpi_screen` khỏi nhóm A** (3.3): đây là điều kiện đọc quan trọng nhất cho C4/RQ2.
3. **Wash (sàng lọc và xác minh), holder top-10, holder fresh, pump & dump không phân biệt được dương/âm** trong mẫu này. Holder top-10 vượt ngưỡng ở 43% ca dương và 42% ca âm. Dòng gộp có p = 0,052 (phần lớn nhờ `lpi_screen`).
4. **Claim C4 viết lại cho khớp dữ liệu:** "Trong mẫu train + validation (92 token, 25 ca dương), các cờ sàng lọc giá/volume (LPI pha 1, pump & dump) xuất hiện trung vị 3–5 ngày trước cutoff ở những ca dương có cờ (n = 6–7), nhưng cũng xuất hiện cùng khoảng ở ca âm (n = 3 và 14), và sụp xảy ra trung vị 9 ngày sau cutoff. Dữ liệu chưa cho thấy dấu hiệu nào báo trước sụp một cách phân biệt được; không đủ để khẳng định lead time 'N ngày'." Không dùng con số 8–24 ngày như một thời gian báo trước.
5. **Chỉ 13/25 ca dương có ít nhất một trong ba dấu hiệu giá/volume**; 12/25 không có dấu hiệu nào. 19/65 ca âm (n xét được 90) cũng có. Dấu hiệu nhất quán với rủi ro nhưng không đủ để kết luận hành vi.
6. **Đa kiểm định:** 7 phép tính được p (không hiệu chỉnh); Bonferroni cho `lpi_screen` là 0,011 × 7 = 0,078. Với n nhỏ, đọc là gợi ý.
7. **Thiên lệch cấu trúc của lead:** cửa sổ nến bắt đầu 2026-05-26 (giới hạn 180 ngày GeckoTerminal) và token mới có cutoff sau ≥ 7 ngày giao dịch, nên lịch sử trước cutoff ngắn và phần "dấu hiệu → cutoff" bị chặn trên.

## 5. Giả định tôi tự đặt

- Ngày sụp lấy theo nến ngày; ngày không có nến bị bỏ (token chết thường không còn nến, ngày sụp thật có thể sớm hơn). Biên đúng 80% tính là sụp (sai số 1e-9 vì số thực).
- Dấu hiệu pump & dump lấy ngày `dump_end`; dấu hiệu sớm nhất được dùng để tính lead.
- Token có ngày gắn cờ chưa xác minh được thì tách khỏi mẫu số của `wash_event`/`lpi_confirmed`.
