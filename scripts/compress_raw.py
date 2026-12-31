"""Nén các body thô trong `data/raw/` thành `.gz` để giải phóng ổ đĩa, không đổi nội dung.

Script làm gì: duyệt mọi file `<ngày>/<nguồn>/*.body` do HttpClient ghi, nén từng file bằng
`raw_store.compress_body` (kiểm SHA-256 trước và sau), rồi ghi báo cáo số file, số byte trước/sau.
Vì sao cần: `data/raw/` 41 GB làm đầy ổ đĩa ngày 2026-12-01 nên nén lại (không xoá).
An toàn: file không có metadata SHA-256 (bài thử cũ) hoặc SHA không khớp thì giữ nguyên và được đếm riêng;
chạy lại sau khi bị ngắt thì làm tiếp phần còn lại. Không chạy cùng lúc với bộ thu đang ghi raw.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from memecoin.collect.raw_store import compress_body  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--provider", nargs="+", help="chỉ nén các nguồn này (vd helius blockscout_base)")
    p.add_argument("--limit", type=int, default=0, help="chỉ nén N file đầu (chạy thử mẫu nhỏ); 0 = tất cả")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--ignore-running", action="store_true",
                   help="cho nén khi bộ thu NGUỒN KHÁC đang chạy (bắt buộc kèm --provider; người chạy phải chắc "
                        "bộ thu của chính các nguồn đó đã dừng). Thêm 2026-12-04 để nén Helius giữa các lô.")
    p.add_argument("--output", default=f"data/interim/raw_compression/report_{datetime.now(timezone.utc):%Y-%m-%dT%H%M%SZ}.json")
    return p.parse_args()


def one(path: str) -> tuple[str, str, int, int]:
    """Nén một file; lỗi của riêng file đó được ghi lại, không làm dừng cả lượt."""
    try:
        status, before, after = compress_body(Path(path))
    except Exception as exc:  # noqa: BLE001 - ghi loại lỗi rồi đi tiếp, bản gốc vẫn còn
        return path, f"error:{type(exc).__name__}", 0, 0
    return path, status, before, after


def collectors_running() -> bool:
    """Có tiến trình thu dữ liệu nào đang chạy không (chúng có thể đang ghi raw hoặc dùng code cũ)."""
    out = subprocess.run(["pgrep", "-f", "scripts/(collect_|screen_sample)"], capture_output=True, text=True).stdout
    return bool(out.strip())


def main() -> int:
    args = parse_args()
    if args.ignore_running and not args.provider:
        print("--ignore-running chỉ dùng kèm --provider.")
        return 2
    if collectors_running() and not args.ignore_running:
        print("Đang có bộ thu chạy; dừng chúng trước khi nén.")
        return 2
    bodies = sorted(str(p) for p in (ROOT / "data/raw").glob("*/*/*.body")
                    if not args.provider or p.parent.name in args.provider)
    if args.limit:
        bodies = bodies[: args.limit]
    status, before, after, problems = Counter(), Counter(), Counter(), []
    with ProcessPoolExecutor(args.workers) as pool:
        for i, (path, st, b, a) in enumerate(pool.map(one, bodies, chunksize=64), 1):
            provider = Path(path).parent.name
            status[st] += 1
            if st == "compressed":
                before[provider] += b
                after[provider] += a
            elif st != "no_meta":
                problems.append({"file": str(Path(path).relative_to(ROOT)), "status": st})
            if i % 20000 == 0:
                print(f"  {i}/{len(bodies)} file, đã giảm {(sum(before.values()) - sum(after.values())) / 1e9:.2f} GB", flush=True)
    report = {"task": "compress_raw", "finished_at": datetime.now(timezone.utc).isoformat(),
              "files_seen": len(bodies), "status": dict(status),
              "bytes_before": dict(before), "bytes_after": dict(after),
              "total_before": sum(before.values()), "total_after": sum(after.values()),
              "problems": problems[:200], "problems_total": len(problems)}
    out = ROOT / args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "problems"}, ensure_ascii=False, indent=1))
    return 2 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
