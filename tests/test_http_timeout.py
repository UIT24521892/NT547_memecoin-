"""Giới hạn tổng thời gian mỗi request (lỗi kẹt đọc SSL ngày 2026-11-19)."""
from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest

from memecoin.collect.http import CollectionError, HttpClient


class SlowSession:
    """Session giả: lần gọi đầu kẹt lâu (như server nhỏ giọt), các lần sau trả ngay."""

    def __init__(self, stall_seconds: float) -> None:
        self.stall_seconds = stall_seconds
        self.calls = 0

    def request(self, method: str, url: str, **kwargs: Any) -> Any:
        self.calls += 1
        if self.calls == 1:
            time.sleep(self.stall_seconds)
        return FakeReply()


class FakeReply:
    status_code = 200
    content = b'{"status": "1", "result": []}'
    headers: dict[str, str] = {}

    def json(self) -> Any:
        return {"status": "1", "result": []}


def client(tmp_path: Path, session: Any, total_timeout: float) -> HttpClient:
    return HttpClient(tmp_path, "test", 1000, session=session, sleep=lambda _: None,
                      total_timeout=total_timeout, max_attempts=2)


def test_request_ket_bi_cat_roi_thu_lai(tmp_path: Path) -> None:
    # Ca dương: lần đầu kẹt 5 giây > giới hạn 0,2 giây → bị cắt, lần thử 2 thành công.
    session = SlowSession(stall_seconds=5)
    started = time.monotonic()
    reply = client(tmp_path, session, 0.2).request("GET", "https://example.invalid/api")
    assert reply.data == {"status": "1", "result": []}
    assert session.calls == 2
    assert time.monotonic() - started < 3


def test_het_so_lan_thu_thi_bao_loi(tmp_path: Path) -> None:
    class AlwaysSlow(SlowSession):
        def request(self, method: str, url: str, **kwargs: Any) -> Any:
            self.calls += 1
            time.sleep(self.stall_seconds)
            return FakeReply()

    with pytest.raises(CollectionError):
        client(tmp_path, AlwaysSlow(5), 0.2).request("GET", "https://example.invalid/api")


def test_request_nhanh_khong_bi_anh_huong(tmp_path: Path) -> None:
    # Ca âm: request dưới giới hạn chạy bình thường, chỉ 1 lần gọi; báo thức đã được tắt sau đó.
    session = SlowSession(stall_seconds=0)
    client(tmp_path, session, 0.5).request("GET", "https://example.invalid/api")
    time.sleep(0.7)  # nếu báo thức còn treo, SIGALRM sẽ ném lỗi ở đây
    assert session.calls == 1


def test_luong_phu_giu_hanh_vi_cu(tmp_path: Path) -> None:
    # Luồng phụ không đặt SIGALRM (Python chỉ cho phép ở luồng chính).
    session = SlowSession(stall_seconds=0.3)
    errors: list[BaseException] = []

    def run() -> None:
        try:
            client(tmp_path, session, 0.1).request("GET", "https://example.invalid/api")
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    worker = threading.Thread(target=run)
    worker.start()
    worker.join()
    assert not errors and session.calls == 1
