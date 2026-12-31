# Dữ liệu

Repo **không chứa** dữ liệu thô và dữ liệu trung gian, vì hai lý do:

- **Dung lượng:** toàn bộ dữ liệu và cache nặng nhiều GB, vượt mức phù hợp với Git.
- **Điều khoản nguồn:** dữ liệu lấy qua API của bên thứ ba, mỗi nguồn có điều khoản riêng về việc phân phối lại.

Để xem kết quả đã công bố, không cần tải hay thu dữ liệu: các bảng tổng hợp nằm ở [`results/`](../results/README.md).

## Cấu trúc sinh ra khi chạy pipeline

Ba thư mục dưới đây được tạo trên máy của bạn và bị Git bỏ qua.

| Thư mục | Nội dung | Quy tắc |
|---|---|---|
| `data/raw/` | Phản hồi gốc của API, xếp theo ngày thu và nguồn | Chỉ ghi thêm, không sửa tay |
| `data/interim/` | Ứng viên, mẫu, nến, swap, holder, chỉ báo và cache | Dựng lại được từ `raw/` bằng script |
| `data/processed/` | Bảng feature, kết quả mô hình và kết quả test | Dựng từ `interim/` |

Các thư mục chính:

```text
data/
├── raw/
│   └── <ngày thu>/<nguồn>/            phản hồi gốc kèm metadata
├── interim/
│   ├── http_cache/                    chỉ mục cache để chạy tiếp, không gọi lại API
│   ├── task2/candidates/<chuỗi>/      pool ứng viên
│   ├── task2/screening/<chuỗi>/       kết quả sàng lọc, mẫu A/B, nến ngày
│   ├── task2/screening/group_c/       mẫu tham chiếu nhóm C
│   ├── ohlcv_sample/                  nến giờ và nến ngày của mẫu
│   ├── evm_swaps/, solana_swaps/      swap của A/B (hậu tố _c: nhóm C)
│   ├── evm_onchain/, evm_wallets/     holder, thanh khoản, creator trên Ethereum và Base
│   ├── solana_holders/                holder trên Solana
│   ├── solana_creator/                creator trên Solana
│   ├── indicators/                    chỉ báo và kết cục trên train, validation
│   └── indicators_test/               chỉ báo trên test
└── processed/
    ├── features/                      bảng feature của train, validation và nhóm C
    ├── model/                         kết quả validation
    └── test_run/                      feature, khoá và kết quả của lần test duy nhất
```

## Thu lại dữ liệu

Các lệnh nằm ở Mục 9 của [README chính](../README.md#9-chạy-từng-bước-pipeline). Cần lưu ý:

- Cần API key trong `.env`, nhiều GB ổ đĩa và nhiều ngày chạy.
- Dịch vụ nến chỉ giữ khoảng 180 ngày lịch sử, nên lần thu mới có thể thiếu giai đoạn đầu của mẫu và cho số liệu khác báo cáo.
- Có thể kiểm tra tính toàn vẹn của phản hồi gốc đã thu bằng lệnh sau. Lệnh so mã băm SHA-256 với metadata và không gọi mạng.

```bash
.venv/bin/python scripts/collect.py verify --output data/interim/verify
```

Nguồn, cách chọn mẫu và giới hạn của dữ liệu: [docs/DATA_CARD.md](../docs/DATA_CARD.md). Lược đồ các bảng: [docs/schema.sql](../docs/schema.sql).
