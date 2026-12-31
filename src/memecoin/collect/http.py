"""Client chỉ đọc: raw bất biến, cache theo request, rate limit và retry.

Key chỉ đi trong kết nối HTTPS. URL/tham số trong metadata và thông báo lỗi
được che key; file raw chỉ chứa đúng body phản hồi, không ghi thêm bản sao.
"""
from __future__ import annotations

import hashlib
import fcntl
import json
import re
import signal
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests

from .common import utc_now, write_json
from .raw_store import read_raw

READ_METHODS = {
    "eth_getLogs", "eth_getBlockByNumber", "eth_blockNumber", "eth_getTransactionByHash",
    "eth_getTransactionReceipt", "eth_call", "getTransactionsForAddress", "getTransaction",
    "getSignaturesForAddress", "getAccountInfo", "web3_sha3", "eth_getCode",
}


class CollectionError(RuntimeError):
    """Lỗi đã bỏ thông tin nhạy cảm, có thể ghi vào báo cáo."""


@dataclass(frozen=True)
class Response:
    data: Any
    raw_ref: str
    collected_at: str


class HttpClient:
    def __init__(self, root: Path, provider: str, requests_per_second: float,
                 *, offline: bool = False, refresh: bool = False,
                 max_requests: int = 10000, secrets: tuple[str, ...] = (),
                 cache_namespace: str | None = None, max_attempts: int = 4, max_backoff: float = 60.0,
                 read_timeout: float = 60.0, total_timeout: float = 300.0,
                 session: Any = None, sleep: Any = time.sleep, clock: Any = time.monotonic,
                 headers: dict[str, str] | None = None) -> None:
        if requests_per_second <= 0 or max_requests < 1 or max_attempts < 1:
            raise ValueError("Tốc độ, ngân sách request và số lần thử phải dương.")
        # Số lần thử khi gặp lỗi tạm thời (429/5xx/mạng). Mặc định 4 như cũ; dRPC free trả 429 theo đợt
        # ("free plan rate limit", 2026-11-18) nên cấu hình riêng nhiều lần hơn, chờ lâu hơn.
        self.max_attempts, self.max_backoff = max_attempts, max_backoff
        self.read_timeout = read_timeout  # giây chờ phản hồi; getLogs Ethereum của Blockscout có lúc >60 giây (đo 2026-11-19)
        self.total_timeout = total_timeout  # giây tối đa cho cả một request (0 = tắt), xem `_send`
        self.root, self.provider = root, provider
        self.delay = 1 / requests_per_second
        self.offline, self.refresh, self.max_requests = offline, refresh, max_requests
        # Header riêng (vd key CoinGecko Demo): chỉ gửi qua HTTPS, không vào khoá cache hay metadata;
        # giá trị header cũng được coi là bí mật để che trong lỗi/raw.
        self.headers = {"User-Agent": "nt547-student-research", **(headers or {})}
        self.secrets = tuple(s for s in (*secrets, *(headers or {}).values()) if s)
        self.session = session or requests.Session()
        self.sleep, self.clock = sleep, clock
        self.last_call: float | None = None
        self.network_requests = 0
        self.cache_hits = 0
        if cache_namespace is not None and not re.fullmatch(r"[A-Za-z0-9_-]+", cache_namespace):
            raise ValueError("Tên cache chỉ gồm chữ, số, dấu gạch ngang hoặc gạch dưới.")
        self.cache_namespace = cache_namespace
        self.cache_dir = root / "data/interim/http_cache" / provider
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        # Cache benchmark tách riêng nhưng mọi namespace vẫn chung giới hạn provider.
        self.rate_file = self.cache_dir / ".rate.lock"
        if cache_namespace:
            self.cache_dir /= cache_namespace
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _pace(self) -> None:
        """Khóa theo provider để hai tiến trình cũng chia sẻ cùng rate limit."""
        with self.rate_file.open("a+") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            handle.seek(0)
            text = handle.read().strip()
            previous = float(text) if text else None
            current = self.clock()
            if previous is not None and current >= previous:
                self.sleep(max(0, self.delay - (current - previous)))
            handle.seek(0)
            handle.truncate()
            handle.write(str(self.clock()))
            handle.flush()
            fcntl.flock(handle, fcntl.LOCK_UN)

    def _send(self, method: str, url: str, **kwargs: Any) -> Any:
        """Gửi request với giới hạn TỔNG thời gian (giây) ở luồng chính.

        `timeout` của requests chỉ giới hạn từng lần đọc socket: server nhỏ giọt vài byte thì không bao
        giờ hết giờ. Ngày 2026-11-19 sàng lọc Ethereum kẹt > 45 phút trong lúc đọc header Blockscout
        dù read timeout là 60 giây. Hết giờ thì ném `requests.Timeout` để đi đường thử lại như lỗi mạng.
        Luồng phụ không dùng được SIGALRM nên giữ hành vi cũ.
        """
        if not self.total_timeout or threading.current_thread() is not threading.main_thread():
            return self.session.request(method, url, **kwargs)

        def _expired(signum: int, frame: Any) -> None:
            raise requests.Timeout(f"{self.provider}: quá {self.total_timeout} giây cho một request")

        previous = signal.signal(signal.SIGALRM, _expired)
        signal.setitimer(signal.ITIMER_REAL, self.total_timeout)
        try:
            return self.session.request(method, url, **kwargs)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)

    def redact(self, value: str) -> str:
        for secret in self.secrets:
            value = value.replace(secret, "<redacted>")
        return value

    def _safe_url(self, url: str) -> str:
        parsed = urlsplit(self.redact(url))
        query = [(k, "<redacted>" if k.lower() in {"apikey", "api-key", "api_key", "key"} else v)
                 for k, v in parse_qsl(parsed.query)]
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), ""))

    def _key(self, method: str, url: str, params: dict[str, Any] | None,
             body: dict[str, Any] | None) -> tuple[dict[str, Any], str]:
        safe_params = {k: "<redacted>" if k.lower() in {"apikey", "api-key", "api_key", "key"}
                       else v for k, v in (params or {}).items()}
        request = {"method": method, "url": self._safe_url(url), "params": safe_params, "body": body}
        canonical = json.dumps(request, sort_keys=True, separators=(",", ":"))
        return request, hashlib.sha256(canonical.encode()).hexdigest()

    def _from_cache(self, pointer: Path) -> Response:
        meta = json.loads(pointer.read_text(encoding="utf-8"))
        raw = read_raw(self.root, meta["raw_ref"])  # body có thể đã nén thành .gz (raw_store)
        if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
            raise CollectionError(f"Cache sai SHA-256: {meta['raw_ref']}")
        self.cache_hits += 1
        return Response(json.loads(raw), meta["raw_ref"], meta["collected_at"])

    def cached(self, method: str, url: str, *, params: dict[str, Any] | None = None,
               body: dict[str, Any] | None = None) -> Response | None:
        """Chỉ tra cache, không bao giờ gọi mạng; không có thì trả None."""
        _, key = self._key(method, url, params, body)
        pointer = self.cache_dir / f"{key}.json"
        return self._from_cache(pointer) if pointer.exists() and not self.refresh else None

    def request(self, method: str, url: str, *, params: dict[str, Any] | None = None,
                body: dict[str, Any] | None = None) -> Response:
        if method not in {"GET", "POST"}:
            raise ValueError("Chỉ GET hoặc POST JSON-RPC chỉ đọc.")
        if method == "POST" and (not body or body.get("method") not in READ_METHODS):
            raise ValueError("Phương thức RPC không thuộc danh sách chỉ đọc.")
        request, key = self._key(method, url, params, body)
        pointer = self.cache_dir / f"{key}.json"
        if pointer.exists() and (self.offline or not self.refresh):
            return self._from_cache(pointer)
        if self.offline:
            raise CollectionError(f"Thiếu cache {self.provider}/{key}; offline không gọi mạng.")

        last = self.max_attempts - 1
        for attempt in range(self.max_attempts):
            if self.network_requests >= self.max_requests:
                raise CollectionError(f"Hết ngân sách {self.max_requests} request cho {self.provider}; có thể chạy tiếp bằng cache.")
            self._pace()
            self.network_requests += 1
            try:
                reply = self._send(method, url, params=params, json=body,
                                   timeout=(10, self.read_timeout), headers=self.headers)
            except requests.RequestException:
                if attempt == last:
                    raise CollectionError(f"{self.provider}: lỗi kết nối sau {self.max_attempts} lần thử.") from None
                self.sleep(min(2 ** (attempt + 1), self.max_backoff))
                continue
            collected_at = utc_now()
            raw = reply.content
            # Một dịch vụ phản chiếu key trong lỗi thì không lưu key ra đĩa.
            if any(secret.encode() in raw for secret in self.secrets):
                raise CollectionError(f"{self.provider}: phản hồi chứa key, đã bỏ qua việc ghi file.")
            folder = self.root / "data/raw" / collected_at[:10] / self.provider
            folder.mkdir(parents=True, exist_ok=True)
            raw_path = folder / f"{key}_{uuid.uuid4().hex}.body"
            with raw_path.open("xb") as handle:
                handle.write(raw)
            raw_ref = str(raw_path.relative_to(self.root))
            meta = {"request": request, "collected_at": collected_at,
                    "status_code": reply.status_code, "raw_ref": raw_ref,
                    "sha256": hashlib.sha256(raw).hexdigest()}
            if self.cache_namespace:
                meta["cache_namespace"] = self.cache_namespace
            write_json(raw_path.with_suffix(".meta.json"), meta)
            if reply.status_code in {408, 429} or reply.status_code >= 500:
                if attempt == last:
                    raise CollectionError(f"{self.provider}: HTTP {reply.status_code} sau {self.max_attempts} lần thử; raw={raw_ref}")
                retry_after = reply.headers.get("Retry-After", "0")
                backoff = min(2 ** (attempt + 1), self.max_backoff)
                try:
                    pause = max(float(retry_after), backoff)
                except ValueError:
                    pause = backoff
                self.sleep(pause)
                continue
            if reply.status_code != 200:
                raise CollectionError(f"{self.provider}: HTTP {reply.status_code}; raw={raw_ref}")
            try:
                data = reply.json()
            except ValueError:
                raise CollectionError(f"{self.provider}: phản hồi không phải JSON; raw={raw_ref}") from None
            if isinstance(data, dict) and data.get("error"):
                code = data["error"].get("code") if isinstance(data["error"], dict) else "unknown"
                if code in {-32005, -32029, -32429} and attempt < last:
                    self.sleep(min(2 ** (attempt + 1), self.max_backoff))
                    continue
                raise CollectionError(f"{self.provider}: RPC error {code}; raw={raw_ref}")
            if isinstance(data, dict) and data.get("errors") and not any(k in data for k in ("data", "result", "instructions")):
                raise CollectionError(f"{self.provider}: API trả errors; raw={raw_ref}")
            if isinstance(data, dict) and str(data.get("status")) == "0" and data.get("result") != []:
                raise CollectionError(f"{self.provider}: API status=0; raw={raw_ref}")
            # Chỉ cache phản hồi thành công. Raw từng lần gọi vẫn bất biến.
            write_json(pointer, meta)
            return Response(data, raw_ref, collected_at)
        raise CollectionError("Không có phản hồi thành công.")

    def rpc(self, url: str, method: str, params: list[Any]) -> Response:
        return self.request("POST", url, body={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})

    def stats(self) -> dict[str, int]:
        return {"network_requests": self.network_requests, "cache_hits": self.cache_hits}
