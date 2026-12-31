"""Test gộp sàng lọc nối tiếp: phần cũ giữ nguyên byte, chỉ thêm dòng order >= ngưỡng."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("m", Path(__file__).resolve().parents[1] / "scripts/merge_screening_ext.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_merge_keeps_old_bytes(tmp_path: Path) -> None:
    base, ext = tmp_path / "b", tmp_path / "e"
    base.mkdir(); ext.mkdir()
    head = "order,pool_address,x\n"
    (base / "screened.csv").write_text(head + "0,P0,a\n1,P1,b\n")
    (ext / "screened.csv").write_text(head + "0,P0,A\n1,P1,B\n2,P2,c\n")
    oh = "pool_address,close\n"
    (base / "ohlcv_day.csv").write_text(oh + "P0,1\nP1,2\n")
    (ext / "ohlcv_day.csv").write_text(oh + "P0,9\nP2,3\nP2,4\n")
    res = m.merge(base, ext, 2)
    assert res == {"screened_old": 2, "screened_added": 1, "ohlcv_old": 2, "ohlcv_added": 2}
    assert (base / "screened.csv").read_text() == head + "0,P0,a\n1,P1,b\n2,P2,c\n"
    assert (base / "ohlcv_day.csv").read_text() == oh + "P0,1\nP1,2\nP2,3\nP2,4\n"
    assert m.merge(base, ext, 2) == res  # chạy lại cho cùng kết quả
