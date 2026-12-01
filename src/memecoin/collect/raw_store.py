"""Đọc và nén body thô trong `data/raw/` mà không đổi nội dung.

Module làm gì: `read_raw` trả đúng các byte API đã gửi về, dù file còn nguyên (`<tên>.body`) hay đã
nén (`<tên>.body.gz`); `compress_body` nén một file sau khi kiểm SHA-256 và chỉ xoá bản gốc khi bản nén
giải ra đúng mã đó. Vì sao cần: ngày 2026-12-01 `data/raw/` chiếm 41 GB làm đầy ổ đĩa; body là JSON nên
nén được khoảng 10 lần (đo trên mẫu ngẫu nhiên cùng ngày). `raw_ref` và `sha256` trong metadata giữ
nguyên, nên mọi bảng đã ghi `raw_ref` vẫn trỏ đúng và vẫn kiểm chứng được.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from pathlib import Path

GZIP_LEVEL = 6  # mức mặc định của gzip; tham số kỹ thuật, không phải ngưỡng nghiên cứu


def gz_path(path: Path) -> Path:
    """Tên bản nén của một file body: thêm đuôi `.gz`, không đổi phần còn lại."""
    return path.with_name(path.name + ".gz")


def read_raw(root: Path, raw_ref: str) -> bytes:
    """Trả nội dung gốc theo `raw_ref`; ưu tiên file chưa nén, không có thì giải nén bản `.gz`."""
    path = root / raw_ref
    if path.exists():
        return path.read_bytes()
    return gzip.decompress(gz_path(path).read_bytes())


def compress_body(body: Path) -> tuple[str, int, int]:
    """Nén một file `.body`; trả (trạng thái, số byte trước, số byte sau).

    Trạng thái: `compressed` (đã nén và xoá bản gốc), `no_meta` (không có metadata SHA-256 nên không
    đụng vào), `sha_mismatch` (bản gốc không khớp metadata: giữ nguyên để điều tra).
    """
    meta_path = body.with_suffix(".meta.json")
    if not meta_path.exists():
        return "no_meta", 0, 0
    expected = json.loads(meta_path.read_text(encoding="utf-8")).get("sha256")
    if not expected:
        return "no_meta", 0, 0
    raw = body.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        return "sha_mismatch", len(raw), len(raw)
    target = gz_path(body)
    tmp = target.with_name("." + target.name + ".tmp")
    try:
        with tmp.open("wb") as handle:
            # mtime=0 để nén lại cùng nội dung luôn ra cùng file.
            handle.write(gzip.compress(raw, GZIP_LEVEL, mtime=0))
            handle.flush()
            os.fsync(handle.fileno())
        # Đọc lại từ đĩa trước khi xoá bản gốc: bản nén phải giải ra đúng SHA-256 đã ghi.
        if hashlib.sha256(gzip.decompress(tmp.read_bytes())).hexdigest() != expected:
            raise OSError(f"Bản nén không giải ra đúng nội dung: {body}")
        os.replace(tmp, target)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    body.unlink()
    return "compressed", len(raw), target.stat().st_size
