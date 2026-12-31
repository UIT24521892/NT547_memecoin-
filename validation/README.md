# Kiểm tra thủ công (manual validation)

**Trạng thái: chưa hoàn tất** (tính đến 01/01/2027). Chưa có Cohen's kappa và chưa có precision của indicator theo đánh giá của người. Kết quả sẽ được thêm vào [results/validation/](../results/validation/README.md) khi xong.

## Thiết kế

- Mẫu phân tầng gồm 73 ca, lấy từ tập phát triển. Mẫu có cả ca có cờ, ca gần ngưỡng và ca đối chứng.
- Hai người gán độc lập, mỗi người 51 ca: 22 ca riêng và 29 ca chung. Người gán không được báo ca nào là ca chung.
- Bốn nhãn: `clear`, `possible`, `legit`, `unclear`. Tiêu chí: [ANNOTATION_CODEBOOK.md](../docs/ANNOTATION_CODEBOOK.md). Giá tăng mạnh không phải bằng chứng.

## Quy trình

1. Mỗi người gán lượt 1 trên file của mình, dựa vào hồ sơ và explorer.
2. Sau ít nhất 3 ngày, mỗi người gán lại 10 ca mà không xem nhãn cũ, để đo tính nhất quán.
3. Tính Cohen's kappa trên 29 ca chung, dùng nhãn lượt 1 (`scripts/compute_kappa.py`).
4. Hai người họp các ca chung bất đồng. Nhãn lượt 1 giữ nguyên.
5. Tính precision của từng indicator trên nhãn cuối, kèm số ca.

Mẫu và hồ sơ được đóng băng ngày 03/12/2026. Khi đã có người bắt đầu gán thì không chạy lại `make_validation_sample.py` hay `make_dossiers.py`, vì hai người và lượt gán lại phải xem cùng một bằng chứng.

**Hạn chế về tính mù.** Hồ sơ không ghi tầng mẫu, kết luận của rule hay điểm model. Tuy vậy, người gán có thể nhận ra một token nổi tiếng, và có thể tự tính lại ngưỡng sàng lọc từ bảng nến.

## Nội dung thư mục

| File | Nội dung |
|---|---|
| `dossiers/` | 73 hồ sơ bằng chứng trung lập, sinh tự động từ dữ liệu công khai. Hồ sơ không phải kết luận về token |
| `blind_annotator1.csv`, `blind_annotator2.csv` | Phiếu gán nhãn mù của từng người |
| `HUONG_DAN_KIEM_TAY.md` | Hướng dẫn từng bước cho người gán |
| `evm_swap_check.csv` | Đối chiếu 56 swap EVM đã giải mã với log `Transfer` trong cùng giao dịch: 44 khớp, 7 khớp vế token nhưng lệch vế quote do hook, 5 không so được. Cột kiểm tay còn trống |
| `solana_swap_gate_2211.csv` | Đối chiếu tự động 26 swap Solana với lượng token chuyển trong giao dịch: 26 khớp. GeckoTerminal chỉ còn dữ liệu cho 11 swap, cả 11 khớp. Cột kiểm tay còn trống |
| `solana_swap_gate_gecko_2026-11-30.csv` | So 35 giao dịch với GeckoTerminal trước khi sửa bộ đọc: 33 khớp, 2 bị bộ đọc bỏ sót |
| `solana_swap_gate_gecko_2026-11-30_after_fix.csv` | Cùng 35 giao dịch sau khi sửa: 35 khớp chiều và lượng. Ví giao dịch khác GeckoTerminal ở 3 ca |
| `solana_trader_manual_2026-12-02.csv` | Xem tay 3 ca khác ví nói trên trên Solscan: bộ đọc đúng 2, GeckoTerminal đúng 1 |
| `solana_gecko_crosscheck_2026-11-05.csv` | Đối chiếu thử 8 giao dịch: 5 khớp, 3 không có dữ liệu tham chiếu |
| `collector_smoke_tokens.csv` | Token dùng để thử kỹ thuật bộ thu, không thuộc mẫu nghiên cứu |

Các CSV đối chiếu chỉ kiểm bộ thu dữ liệu và không chứa nhãn thao túng. Bản mẫu đầy đủ (`sample.csv`) và metadata chưa công khai vì chứa tầng mẫu và điểm model của từng ca, có thể làm hỏng tính mù. Do đó `make_dossiers.py` và `compute_kappa.py` không chạy được chỉ với bản công khai.
