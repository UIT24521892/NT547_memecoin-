"""Nén raw không được đổi nội dung: cache vẫn đọc đúng, bản hỏng bị phát hiện, bản gốc không bị xoá oan."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from memecoin.collect.http import CollectionError, HttpClient
from memecoin.collect.raw_store import compress_body, gz_path, read_raw
from test_collectors import FakeReply, Session

URL = "https://example.test/a"


def _one_cached(tmp_path: Path) -> tuple[Path, dict]:
    """Gọi một request giả để HttpClient ghi body + metadata; trả đường dẫn body và dữ liệu."""
    data = {"result": list(range(500))}
    HttpClient(tmp_path, "test", 10, session=Session([FakeReply(data)]), sleep=lambda _: None).request("GET", URL)
    (body,) = (tmp_path / "data/raw").glob("*/test/*.body")
    return body, data


def test_nén_rồi_cache_vẫn_trả_đúng_dữ_liệu(tmp_path: Path) -> None:
    body, data = _one_cached(tmp_path)
    original = body.read_bytes()
    status, before, after = compress_body(body)
    assert status == "compressed" and before == len(original) and after < before
    assert not body.exists() and gz_path(body).exists()
    assert read_raw(tmp_path, str(body.relative_to(tmp_path))) == original
    # offline: không có mạng, chỉ đọc được nếu bản nén giải ra đúng SHA-256 trong metadata
    assert HttpClient(tmp_path, "test", 10, offline=True).request("GET", URL).data == data


def test_bản_nén_bị_sửa_thì_cache_báo_sai_sha(tmp_path: Path) -> None:
    body, _ = _one_cached(tmp_path)
    compress_body(body)
    gz_path(body).write_bytes(gzip.compress(b'{"result": "khac"}'))
    with pytest.raises(CollectionError, match="SHA-256"):
        HttpClient(tmp_path, "test", 10, offline=True).request("GET", URL)


def test_body_sai_sha_thì_không_nén_không_xoá(tmp_path: Path) -> None:
    body, _ = _one_cached(tmp_path)
    body.write_bytes(b"da bi sua")
    assert compress_body(body)[0] == "sha_mismatch"
    assert body.read_bytes() == b"da bi sua" and not gz_path(body).exists()


def test_body_không_có_metadata_thì_giữ_nguyên(tmp_path: Path) -> None:
    body = tmp_path / "pilot.body"
    body.write_bytes(b"{}")
    assert compress_body(body) == ("no_meta", 0, 0)
    assert body.exists() and not gz_path(body).exists()


def test_nén_lại_cùng_nội_dung_ra_cùng_file(tmp_path: Path) -> None:
    body, _ = _one_cached(tmp_path)
    raw, meta = body.read_bytes(), body.with_suffix(".meta.json").read_text(encoding="utf-8")
    compress_body(body)
    first = gz_path(body).read_bytes()
    gz_path(body).unlink()
    body.write_bytes(raw)
    assert json.loads(meta)["sha256"]
    compress_body(body)
    assert gz_path(body).read_bytes() == first


def test_thiếu_cả_hai_bản_thì_báo_lỗi(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        read_raw(tmp_path, "data/raw/2026-01-01/test/khong_co.body")
