"""Số đo mức độ tập trung: top-k, HHI, Gini, Nakamoto.

Module làm gì: nhận một danh sách lượng không âm (số dư của holder, volume của từng ví, lượng LP) và trả
về các con số cho biết "phần lớn nằm trong tay bao nhiêu địa chỉ". Vì sao cần: nhóm feature holder
concentration, phần tập trung volume của trading graph và phần tập trung LP đều dùng chung các công thức
này, nên viết một lần và kiểm bằng ví dụ tính tay.

Hàm thuần, không có ngưỡng nào ở đây: `k` và mức `share_gt` do nơi gọi đọc từ configs/thresholds.yaml.
`total` là mẫu số (ví dụ tổng cung); bỏ trống thì dùng tổng của chính các giá trị đưa vào.
"""
from __future__ import annotations

from typing import Iterable

NAN = float("nan")


def _positive_desc(values: Iterable[float]) -> list[float]:
    """Giữ các giá trị > 0, xếp giảm dần. Giá trị âm là lỗi dữ liệu nên báo luôn."""
    kept = []
    for value in values:
        if value < 0:
            raise ValueError(f"lượng âm không hợp lệ: {value}")
        if value > 0:
            kept.append(value)
    return sorted(kept, reverse=True)


def _denominator(ordered: list[float], total: float | None) -> float:
    whole = sum(ordered) if total is None else total
    if total is not None and sum(ordered) > total * (1 + 1e-9):
        raise ValueError("tổng các giá trị lớn hơn mẫu số `total`")
    return whole


def top_k_share(values: Iterable[float], k: int, total: float | None = None) -> float:
    """Phần của `k` giá trị lớn nhất trên mẫu số. Không có giá trị dương nào thì trả NaN."""
    ordered = _positive_desc(values)
    whole = _denominator(ordered, total)
    if not ordered or whole <= 0:
        return NAN
    return sum(ordered[:k]) / whole


def hhi(values: Iterable[float], total: float | None = None) -> float:
    """Herfindahl–Hirschman: tổng bình phương tỷ trọng. 1 = một địa chỉ nắm hết; 1/n = chia đều cho n."""
    ordered = _positive_desc(values)
    whole = _denominator(ordered, total)
    if not ordered or whole <= 0:
        return NAN
    return sum((value / whole) ** 2 for value in ordered)


def gini(values: Iterable[float]) -> float:
    """Hệ số Gini của các giá trị dương: 0 = chia đều, tiến về 1 = dồn vào một địa chỉ."""
    ascending = _positive_desc(values)[::-1]
    count, whole = len(ascending), sum(ascending)
    if count == 0:
        return NAN
    weighted = sum(rank * value for rank, value in enumerate(ascending, start=1))
    return 2 * weighted / (count * whole) - (count + 1) / count


def nakamoto(values: Iterable[float], share_gt: float, total: float | None = None) -> int | None:
    """Số địa chỉ ít nhất (lấy từ lớn xuống) cộng lại nắm hơn `share_gt` của mẫu số.

    Trả None nếu cộng hết vẫn không vượt mức (ví dụ phần lớn tổng cung nằm ở địa chỉ đã bị loại).
    """
    ordered = _positive_desc(values)
    whole = _denominator(ordered, total)
    if not ordered or whole <= 0:
        return None
    running = 0.0
    for count, value in enumerate(ordered, start=1):
        running += value
        if running / whole > share_gt:
            return count
    return None
