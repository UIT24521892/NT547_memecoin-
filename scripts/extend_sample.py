"""Mở rộng mẫu A/B lên 300 token tính cả nhóm C (2026-12-04).

Làm gì:
1. Giữ nguyên `selected.csv` cũ của mỗi chuỗi (186 token tính cả C; nhóm A/B không đổi). Lần chạy đầu
   sao một bản bất biến `selected_r1.csv`; các lần sau luôn đọc lại bản này, nên chạy lại cho cùng kết quả.
2. Thêm token B: token ĐỦ ĐIỀU KIỆN (có cutoff trong một tập + còn hoạt động) mà CHƯA được chọn,
   lấy theo đúng thứ tự xáo cũ (cột `order` của `screened.csv`), số lượng theo
   `split.yaml` → `sampling.extension_2026_12_04.extra_b` (`all` = lấy hết số có sẵn).
3. Tuỳ chọn `--add-a-from DIR` (Solana): thêm token nhóm A do lần sàng lọc nối tiếp chọn ở các pool
   có thứ tự >= `--a-from-order` (5.000 pool đầu đã có trong mẫu cũ).
4. Ghi `selected.csv` = mẫu cũ + phần thêm, cột mới `sample_round` (`r1` hoặc `ext_2026-12-04`),
   và `extension_report.json` (số lượng theo tập, SHA-256 đầu vào).

Vì sao B thêm vẫn ngẫu nhiên: thứ tự đã xáo bằng seed cố định từ trước; lấy "token đủ điều kiện kế tiếp"
là bốc ngẫu nhiên trong phần đủ điều kiện còn lại. Hạn chế (ghi trong báo cáo): mọi token đạt tiêu chí A
đã nằm trong mẫu cũ, nên B thêm không chứa token đạt A.

Chạy:   .venv/bin/python scripts/extend_sample.py --chain ethereum
        .venv/bin/python scripts/extend_sample.py --chain solana \
            --add-a-from data/interim/task2/screening/solana_ext_2026-12-04
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now, write_json  # noqa: E402

SETS = ("train", "validation", "test")
ROUND_OLD, ROUND_EXT = "r1", "ext_2026-12-04"


def read_rows(path: Path) -> list[dict[str, str]]:
    """Đọc CSV thành list dict (giữ nguyên chuỗi)."""
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_true(value: str | None) -> bool:
    return str(value).strip().lower() == "true"


def eligible_unused(screened: list[dict[str, str]], taken: set[str]) -> list[dict[str, str]]:
    """Token đủ điều kiện chưa chọn, sắp theo thứ tự xáo cũ."""
    rows = [r for r in screened
            if r.get("split") in SETS and is_true(r.get("active")) and not r.get("selected_group")
            and r["token_address"] not in taken]
    return sorted(rows, key=lambda r: int(r["order"]))


def pick_extra_b(candidates: list[dict[str, str]], spec: Any) -> list[dict[str, str]]:
    """Chọn B thêm: `all` lấy hết; dict {tập: số} lấy số token đầu tiên mỗi tập (báo lỗi nếu thiếu)."""
    if spec == "all":
        return list(candidates)
    picked: list[dict[str, str]] = []
    for name in SETS:
        want = int(spec.get(name, 0))
        pool = [r for r in candidates if r["split"] == name][:want]
        if len(pool) < want:
            raise ValueError(f"tập {name}: cần {want}, chỉ có {len(pool)} token đủ điều kiện chưa dùng")
        picked.extend(pool)
    return sorted(picked, key=lambda r: int(r["order"]))


def pick_extra_a(ext_selected: list[dict[str, str]], from_order: int, taken: set[str]) -> list[dict[str, str]]:
    """Token A do lần sàng lọc nối tiếp chọn ở pool có thứ tự >= from_order."""
    return [r for r in ext_selected
            if r.get("selected_group") == "A" and int(r["order"]) >= from_order and r["token_address"] not in taken]


def build(old: list[dict[str, str]], extra: list[dict[str, str]], group_of: dict[str, str]) -> list[dict[str, str]]:
    """Mẫu cũ (giữ nguyên) + phần thêm, có cột `sample_round`."""
    out = [{**r, "sample_round": r.get("sample_round") or ROUND_OLD} for r in old]
    for r in extra:
        out.append({**r, "selected_group": group_of[r["token_address"]], "sample_round": ROUND_EXT})
    return out


def counts(rows: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for r in rows:
        key = f"{r['sample_round']}:{r['selected_group']}"
        result.setdefault(key, {s: 0 for s in SETS})[r["split"]] += 1
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chain", choices=["ethereum", "base", "solana"], required=True)
    parser.add_argument("--add-a-from", type=Path, help="Thư mục kết quả sàng lọc nối tiếp (lấy thêm nhóm A)")
    parser.add_argument("--a-from-order", type=int, default=5000)
    parser.add_argument("--dry-run", action="store_true", help="Chỉ in số lượng, không ghi file")
    args = parser.parse_args()

    folder = ROOT / f"data/interim/task2/screening/{args.chain}"
    frozen = folder / "selected_r1.csv"
    if not frozen.exists():
        if args.dry_run:
            frozen = folder / "selected.csv"
        else:
            shutil.copy2(folder / "selected.csv", frozen)  # bản mẫu cũ bất biến
    old = read_rows(frozen)
    taken = {r["token_address"] for r in old}
    spec = load_config("split.yaml")["sampling"]["extension_2026_12_04"]["extra_b"][args.chain]

    screened_path = folder / "screened.csv"
    extra_b = pick_extra_b(eligible_unused(read_rows(screened_path), taken), spec)
    group_of = {r["token_address"]: "B" for r in extra_b}
    extra_a: list[dict[str, str]] = []
    inputs = {"selected_r1": sha256(frozen), "screened": sha256(screened_path)}
    if args.add_a_from:
        ext_path = args.add_a_from / "selected.csv"
        extra_a = pick_extra_a(read_rows(ext_path), args.a_from_order, taken | set(group_of))
        group_of.update({r["token_address"]: "A" for r in extra_a})
        inputs["extension_selected"] = sha256(ext_path)

    rows = build(old, extra_b + extra_a, group_of)
    report = {"chain": args.chain, "created_at": utc_now(), "rule": "split.yaml "
              "sampling.extension_2026_12_04", "extra_b_spec": spec, "added_b": len(extra_b), "added_a": len(extra_a),
              "total": len(rows), "by_round_group_split": counts(rows), "inputs_sha256": inputs}
    print(report)
    if args.dry_run:
        return 0
    fields = list(old[0].keys()) if old else list(extra_b[0].keys())
    fields = [f for f in fields if f != "sample_round"] + ["sample_round"]
    with (folder / "selected.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder / "extension_report.json", report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
