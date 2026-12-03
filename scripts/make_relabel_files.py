"""Sinh file gán lại 20% SAU lượt 1: validation/relabel_annotator1.csv, relabel_annotator2.csv.

Mỗi file chỉ gồm các ca người đó phải gán lại (cột relabel_annotatorN = 1 trong sample.csv): câu hỏi, dữ kiện, link, hồ sơ.
KHÔNG có nhãn hay ghi chú lượt 1, và file lượt 1 không báo trước ca nào sẽ gán lại. Gán lại sau >= 3 ngày kể từ lúc xong lượt 1.

Cách chạy:  .venv/bin/python scripts/make_relabel_files.py [--sample validation/sample.csv] [--out-dir validation]
Gộp nhãn: scripts/compute_kappa.py --relabel1 validation/relabel_annotator1.csv --relabel2 ...
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def relabel_columns(who: int) -> list[str]:
    return ["sample_id", "chain", "token_address", "pool_address", "question", "event_day", "facts", "links", "dossier",
            f"label_relabel_annotator{who}", f"note_relabel_annotator{who}"]


def relabel_frame(df: pd.DataFrame, who: int) -> pd.DataFrame:
    """Các ca người `who` gán lại (không có cột nhãn/ghi chú lượt 1), thứ tự theo băm sample_id."""
    d = df[df[f"relabel_annotator{who}"].astype(str).str.strip() == "1"].copy()
    # sample.csv không có cột `dossier` → tự điền đường dẫn hồ sơ như file mù (sửa 03/12 theo review V4).
    if "dossier" not in d or d["dossier"].fillna("").astype(str).str.strip().eq("").any():
        d["dossier"] = "validation/dossiers/" + d["sample_id"].astype(str) + ".md"
    for c in relabel_columns(who):
        if c not in d:
            d[c] = ""
    return d.sort_values("sample_id")[relabel_columns(who)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", default=str(ROOT / "validation" / "sample.csv"))
    ap.add_argument("--out-dir", default=str(ROOT / "validation"))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    df = pd.read_csv(a.sample, dtype=str, keep_default_na=False)
    for who in (1, 2):
        out = Path(a.out_dir) / f"relabel_annotator{who}.csv"
        if out.exists() and not a.force:
            raise SystemExit(f"{out} đã có (có thể đã chứa nhãn gán lại). Dùng --force nếu chắc chắn.")
        r = relabel_frame(df, who)
        r.to_csv(out, index=False)
        print(f"{out}: {len(r)} ca")


if __name__ == "__main__":
    main()
