# Kiểm tra thủ công: hướng dẫn cho người gán

Tiêu chí: `docs/ANNOTATION_CODEBOOK.md` (đọc trước, đặc biệt Mục 6). Công cụ không gán nhãn thay nhóm.

Thiết kế: **73 ca**, 2 người **chia đôi + 29 ca chung** (cả hai gán độc lập), mỗi ca có hồ sơ bằng chứng. Mỗi người gán 51 ca (22 riêng + 29 chung). Kappa tính trên 29 ca chung. Mỗi người gán lại 10 ca sau ≥ 3 ngày.

## Mở file nào

| Người | File nhãn (điền vào đây) | Hồ sơ bằng chứng |
|---|---|---|
| Người 1 | `validation/blind_annotator1.csv` (51 ca) | `validation/dossiers/<sample_id>.md` (cột `dossier`) |
| Người 2 | `validation/blind_annotator2.csv` (51 ca) | như trên |

**Không mở** `validation/sample.csv`, `validation/sample_meta.json`, `validation/ANALYST_NOTES.md`, `validation/dossiers_meta.json`, thư mục `docs/reviews/` trước khi xong lượt 1 và lượt gán lại (danh sách đầy đủ các file không mở: `validation/HUONG_DAN_KIEM_TAY.md` Mục 2.2; `kappa_report.md` cũng chỉ mở sau khi cả hai xong lượt 1 và gán lại): các file đó chứa thông tin về tầng, điểm model, kết luận của rule và ai được giao ca nào; mở sẽ phá tính mù. Cả hai file mù không nói ca nào là ca chung.

File mù chỉ có: `sample_id, chain, token_address, pool_address, question, event_day, facts, links, dossier` và các cột nhãn. Điền trong file của mình: `annotatorN` (tên viết tắt), `label_annotatorN` ∈ {`clear`, `possible`, `legit`, `unclear`} (viết thường, đúng mã), `note_annotatorN` (bằng chứng hành vi và mục checklist đã xem; không ghi danh tính). Cách mở và lưu CSV an toàn (Excel dễ làm hỏng địa chỉ và tiếng Việt): xem `validation/HUONG_DAN_KIEM_TAY.md` Mục 2.3. Không đổi `sample_id`.

## Thời gian ước lượng

(Sửa 03/12 theo review.) Ước lượng 15–20 phút/ca (reviewer đếm bước 16–22 phút, chưa đo); đo lại sau ngày đầu. Trần 20 phút/ca, hết giờ thì gán theo quy tắc nhãn và ghi lý do. **Lượt 1: khoảng 13–17 giờ mỗi người (51 ca).** Lịch: PLAN Mục 8 ghi 10–17/12; nhóm bắt đầu sớm 07/12. **Lượt 1 xong 13/12; gán lại 16/12 (≥ 3 ngày); họp thống nhất 16–17/12; cổng ✋ 17/12.**

## Thứ tự

"Người phân tích" = agent (Claude Code/Codex) chạy script theo yêu cầu của nhóm; hai người gán không tự chạy script.

1. Đọc codebook, thống nhất cách hiểu nhãn (không bàn từng ca). 2. Mỗi người gán độc lập 51 ca (lượt 1). 3. Sau lượt 1: agent chạy `scripts/make_relabel_files.py` để sinh `relabel_annotator1.csv`, `relabel_annotator2.csv` (chỉ gồm các ca gán lại, không có nhãn cũ); mỗi người gán lại **sau ≥ 3 ngày**, điền `label_relabel_annotatorN`. 4. Tính kappa (29 ca chung) khi cả hai xong lượt 1 và gán lại; agent trích danh sách `sample_id` ca chung bất đồng. 5. Họp ca chung bất đồng, điền `consensus.csv`; làm rõ codebook nếu cần. 6. Tính lại, báo cáo. (Họp **sau** gán lại, để lượt gán lại còn đo được tính nhất quán.)

## ĐIỂM ĐÓNG BĂNG

Mẫu (`sample.csv`) và hồ sơ (`dossiers/`) được chốt trước khi gán. **Sau khi người đầu tiên bắt đầu gán nhãn thì KHÔNG chạy lại `make_validation_sample.py` hay `make_dossiers.py`**, kể cả khi dữ liệu holder (Solana), indicator hoặc model được cập nhật: hai người (và lượt gán lại) sẽ xem bằng chứng khác nhau, kappa mất nghĩa, và sinh lại mẫu xoá nhãn đã điền. Cả hai script từ chối ghi đè nếu thiếu `--force`; **không dùng `--force` sau khi bắt đầu gán**. Nếu buộc phải đổi: ghi ngày và ca bị ảnh hưởng vào `docs/LOG.md`. Lần sinh cuối trước đóng băng: 2026-12-03 (mở rộng 65 → 73 ca cùng ngày, chưa ai gán nhãn); đầu vào (sha256) ghi ở `sample_meta.json` và `dossiers_meta.json`.

## Tính kappa và precision (người phân tích)

```
.venv/bin/python scripts/compute_kappa.py \
    --labels1 validation/blind_annotator1.csv --labels2 validation/blind_annotator2.csv \
    [--relabel1 validation/relabel_annotator1.csv --relabel2 validation/relabel_annotator2.csv] \
    [--consensus validation/consensus.csv]
```
Ghi `validation/kappa_report.md`: tiến độ; cảnh báo (nhãn điền cho ca không được giao, `sample_id` lạ); kappa 4 nhãn và nhị phân **chỉ trên ca chung** (nhãn lượt 1); bảng chéo; ca chung bất đồng chưa có consensus; nhất quán khi gán lại; precision từng indicator trên **nhãn cuối**, tách theo nhóm và cách đếm (chi tiết: `validation/ANALYST_NOTES.md`), "không ước lượng được" khi dưới `--min-n` ca; bảng các tầng còn lại. `consensus.csv`: cột `sample_id, label_consensus, note_consensus`. Test: `.venv/bin/python -m pytest tests/test_kappa.py tests/test_dossiers.py tests/test_validation_sample.py`.

## Hồ sơ bằng chứng

Sinh tự động từ dữ liệu đã thu, không gọi API, trung lập (không ghi tầng, kết luận rule hay điểm model; không suy đoán ai đứng sau ví). Mỗi hồ sơ: thông tin chung và câu hỏi; nến ngày (và nến giờ cho ca pump & dump); ví giao dịch trong cửa sổ (số **log** swap và số giao dịch duy nhất, số ví duy nhất, tỷ lệ log mua, top 10 ví); thanh khoản (số liệu tới hết ngày cutoff); holder tại cutoff (khi snapshot đạt kiểm tra); creator; link explorer; mục "Dữ liệu không có / hạn chế". Ca không có swap trong cửa sổ có thêm một dòng "Lưu ý" ngay dưới câu hỏi (như nhau cho mọi tầng). Pool Uniswap V4 không có trang địa chỉ nên chỉ ghi pool id, không có link "Pool". Phần thiếu không được suy diễn: tự xem explorer. Hồ sơ không có link GeckoTerminal.

**Hạn chế đã biết về tính mù (review 03/12, không sửa hồ sơ vì đã qua điểm đóng băng):** (1) token tham chiếu có thể bị nhận ra qua tên/địa chỉ nổi tiếng hoặc qua định dạng dòng `DEX` và việc thiếu creator trong hồ sơ; (2) hồ sơ cho đủ nến để người gán tự tính lại ngưỡng sàng lọc của rule. Mù về tầng và điểm model, **không mù hoàn toàn** về kết quả sàng lọc của rule. Báo cáo cuối phải ghi hạn chế này.

## File

| File | Dùng cho |
|---|---|
| `blind_annotator1.csv`, `blind_annotator2.csv` | **Người gán dùng file của mình** |
| `dossiers/<sample_id>.md` | Hồ sơ bằng chứng của từng ca (người gán dùng) |
| `relabel_annotator1/2.csv` | (sinh sau lượt 1) ca gán lại 20% |
| `sample.csv`, `sample_meta.json`, `dossiers_meta.json`, `ANALYST_NOTES.md`, `docs/reviews/` | Chỉ người phân tích; người gán không mở |
| `consensus.csv` | (tạo khi họp) nhãn thống nhất ca chung |
