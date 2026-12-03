"""Cohen's kappa trên các ca chung và precision thực tế của từng indicator (thiết kế B: chia đôi + ca chung).

Đọc validation/sample.csv (cột assigned_to ∈ {annotator1, annotator2, both}, label_annotator1/2, label_consensus).
Nhãn hợp lệ (mã trong CSV): clear = manipulation rõ; possible = có khả năng; legit = hợp lệ; unclear = không rõ.
Chấp nhận cả tên tiếng Việt đầy đủ (xem docs/ANNOTATION_CODEBOOK.md).

Nhãn cuối (`final`) của mỗi ca:
  annotator1 / annotator2 : nhãn của người được giao
  both                    : label_consensus nếu có; nếu không có mà 2 người trùng nhãn thì lấy nhãn đó;
                            nếu 2 người bất đồng và chưa có consensus thì KHÔNG có nhãn cuối (liệt kê trong báo cáo)
Kappa chỉ tính trên ca `both`, bằng nhãn lượt đầu của 2 người (không dùng consensus).

Cách chạy:  .venv/bin/python scripts/compute_kappa.py [--sample validation/sample.csv]
            [--labels1 blind_annotator1.csv --labels2 blind_annotator2.csv] [--consensus consensus.csv]
            [--out validation/kappa_report.md]
(consensus.csv: cột sample_id, label_consensus, note_consensus)
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LABELS = ["clear", "possible", "legit", "unclear"]
MANIP = {"clear", "possible"}
ALIASES = {
    "manipulation rõ": "clear", "manipulation ro": "clear", "rõ": "clear", "ro": "clear",
    "có khả năng": "possible", "co kha nang": "possible", "khả năng": "possible",
    "hợp lệ": "legit", "hop le": "legit",
    "không rõ": "unclear", "khong ro": "unclear",
}
# ca dương tính của từng indicator (event_type trong sample.csv)
POSITIVE_EVENTS = {
    "wash_trading": ["wash_event"], "lpi": ["lpi_event"], "rug_pull": ["rug_confirmed"],
    "pump_dump": ["pump_dump_event", "pump_dump_event_pre_cutoff"],
}


def norm_label(x: object) -> str | None:
    """Chuẩn hoá nhãn về mã; rỗng -> None; lạ -> ValueError."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    s = str(x).strip().lower()
    if not s:
        return None
    s = ALIASES.get(s, s)
    if s not in LABELS:
        raise ValueError(f"Nhãn không hợp lệ: {x!r} (cần một trong {LABELS})")
    return s


def cohen_kappa(a: list, b: list) -> float:
    """Cohen's kappa = (po - pe) / (1 - pe). NaN nếu rỗng hoặc pe = 1 (không có biến thiên)."""
    if len(a) != len(b):
        raise ValueError("Hai danh sách nhãn phải cùng độ dài")
    n = len(a)
    if n == 0:
        return float("nan")
    cats = set(a) | set(b)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    if pe >= 1.0:
        return float("nan")
    return (po - pe) / (1 - pe)


def to_binary(lbl: str) -> str | None:
    """clear/possible -> 'manip'; legit -> 'not'; unclear -> None (loại)."""
    if lbl in MANIP:
        return "manip"
    return "not" if lbl == "legit" else None


def paired(df: pd.DataFrame, c1: str, c2: str) -> pd.DataFrame:
    d = df.copy()
    d["l1"] = d[c1].map(norm_label)
    d["l2"] = d[c2].map(norm_label)
    return d.dropna(subset=["l1", "l2"])


def kappa_table(df: pd.DataFrame, c1: str, c2: str) -> dict:
    p = paired(df, c1, c2)
    out = {"n": len(p), "agree": float((p["l1"] == p["l2"]).mean()) if len(p) else float("nan"),
           "kappa_4": cohen_kappa(list(p["l1"]), list(p["l2"]))}
    b = p.assign(b1=p["l1"].map(to_binary), b2=p["l2"].map(to_binary)).dropna(subset=["b1", "b2"])
    out["n_binary"] = len(b)
    out["kappa_binary"] = cohen_kappa(list(b["b1"]), list(b["b2"]))
    return out


def final_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Thêm cột `final` (mã nhãn hoặc None) và `final_status` ∈ {own, consensus, agreed, disagree, missing}.

    Thiếu cột assigned_to thì coi mọi ca là `both` (tương thích mẫu cũ)."""
    d = df.copy()
    if "assigned_to" not in d:
        d["assigned_to"] = "both"
    for c in ("label_annotator1", "label_annotator2", "label_consensus"):
        if c not in d:
            d[c] = ""
    # map trả NaN cho nhãn rỗng: đổi về None để so sánh `if c` đúng
    l1, l2, lc = ([x if isinstance(x, str) else None for x in d[c].map(norm_label)]
                  for c in ("label_annotator1", "label_annotator2", "label_consensus"))
    final, status = [], []
    for who, a, b, c in zip(d["assigned_to"], l1, l2, lc):
        if who == "annotator1":
            f, st = a, ("own" if a else "missing")
        elif who == "annotator2":
            f, st = b, ("own" if b else "missing")
        elif c:
            f, st = c, "consensus"
        elif a and b and a == b:
            f, st = a, "agreed"
        elif a and b:
            f, st = None, "disagree"
        else:
            f, st = None, "missing"
        final.append(f)
        status.append(st)
    d["final"] = final
    d["final_status"] = status
    return d


def _ratio(k: int, n: int) -> str:
    return f"{k}/{n} ({k / n:.2f})" if n else "0/0 (n/a)"


def precision_table(df: pd.DataFrame, min_n: int = 5) -> pd.DataFrame:
    """Precision thực tế của từng indicator trên NHÃN CUỐI, tách nhóm A/B và nhóm C, theo sự kiện và theo token.

    Ca dương tính = `event_type` trong POSITIVE_EVENTS (tầng nào cũng tính, miễn event_type khớp). Mỗi ô tử/mẫu (tỷ lệ):
      loose  = (clear + possible) / ca đã quyết định (bỏ unclear)   -> cận trên
      strict = clear / ca đã quyết định                             -> mức chặt
      lower  = (clear + possible) / toàn bộ ca có nhãn cuối (unclear tính là không có dấu hiệu) -> cận dưới
    Theo token: có dấu hiệu nếu BẤT KỲ ca nào của token đạt mức tương ứng; đã quyết định nếu có ít nhất một ca đã quyết định.
    Số ca < min_n thì `estimable` = False (không dùng làm ước lượng)."""
    p = final_labels(df)
    p = p[p["final"].notna()].copy()
    if "group" not in p:
        p["group"] = "A"
    if "token_address" not in p:
        p["token_address"] = p.index.astype(str)
    p["group_set"] = p["group"].map(lambda g: "C" if g == "C" else "A/B")
    v = pd.DataFrame({"loose": p["final"].isin(MANIP), "strict": p["final"] == "clear", "decided": p["final"] != "unclear"},
                     index=p.index)
    rows = []
    for ind, evs in POSITIVE_EVENTS.items():
        for gs in ("A/B", "C"):
            sel = p["indicator"].eq(ind) & p["event_type"].isin(evs) & p["group_set"].eq(gs)
            for unit in ("event", "token"):
                d = v[sel].copy()
                if unit == "token":
                    d = d.groupby(p.loc[sel, "token_address"]).any()
                dec = int(d["decided"].sum())
                rows.append({"indicator": ind, "group": gs, "unit": unit, "n": len(d), "estimable": bool(len(d) >= min_n),
                             "loose": _ratio(int((d["loose"] & d["decided"]).sum()), dec),
                             "strict": _ratio(int((d["strict"] & d["decided"]).sum()), dec),
                             "lower": _ratio(int(d["loose"].sum()), len(d))})
    return pd.DataFrame(rows)


def miss_rate_table(df: pd.DataFrame) -> pd.DataFrame:
    """Ở các tầng không phải dương tính mạnh: tỷ lệ ca có dấu hiệu / hợp lệ theo (tầng, event_type), trên nhãn cuối.

    Dùng cho: tăng mạnh nhưng không cờ (bỏ sót), LR cao không cờ, LR thấp có cờ, token C bị LR gắn cao
    (cột `legit` = false positive của detector), token đổi nhãn, tầng âm tính. Bỏ unclear khỏi mẫu số, báo số unclear."""
    p = final_labels(df)
    p = p[p["final"].notna() & (p["stratum"] != "strong_positive")]
    rows = []
    # tầng rise_low_risk tách theo cờ LR (chỉ một phần có LR thấp): lr_flag = 0/1; các tầng khác để trống
    p = p.assign(lr_flag=np.where(p["stratum"] == "rise_low_risk", p.get("model_flag", pd.Series("", index=p.index)).astype(str), ""))
    for (st, et, lf), g in p.groupby(["stratum", "event_type", "lr_flag"]):
        dec = g[g["final"] != "unclear"]
        rows.append({"stratum": st, "event_type": et, "lr_flag": lf, "n": len(g),
                     "loose": _ratio(int(dec["final"].isin(MANIP).sum()), len(dec)),
                     "strict": _ratio(int((dec["final"] == "clear").sum()), len(dec)),
                     "legit": _ratio(int((dec["final"] == "legit").sum()), len(dec)),
                     "unclear": int((g["final"] == "unclear").sum())})
    return pd.DataFrame(rows)


def control_compare_table(df: pd.DataFrame) -> pd.DataFrame:
    """So sánh token C bị LR gắn cao (`c_lr_high`) với đối chứng LR không cao (`c_lr_low_control`) trên nhãn cuối.

    Cùng câu hỏi/kiểu hồ sơ nên người gán không đoán được tầng. Cột `legit` = tỷ lệ gán hợp lệ (bỏ unclear khỏi mẫu số)."""
    p = final_labels(df)
    p = p[p["final"].notna()]
    rows = []
    for st in ("c_lr_high", "c_lr_low_control"):
        g = p[p["stratum"] == st]
        dec = g[g["final"] != "unclear"]
        rows.append({"stratum": st, "n": len(g), "legit": _ratio(int((dec["final"] == "legit").sum()), len(dec)),
                     "loose": _ratio(int(dec["final"].isin(MANIP).sum()), len(dec)),
                     "strict": _ratio(int((dec["final"] == "clear").sum()), len(dec)), "unclear": int((g["final"] == "unclear").sum())})
    return pd.DataFrame(rows)


def lr_error_table(df: pd.DataFrame, meta: dict | None = None) -> pd.DataFrame:
    """Ca sai của LR trên nhãn cuối: `lr_missed_crash` (sụp giá thật nhưng LR không cao) và `lr_false_alarm` (không sụp nhưng LR cao).

    Nếu có `meta` (sample_meta.json) thì lấy đủ MỌI token thuộc hai loại này, kể cả token nằm ở tầng khác của mẫu
    (khoá `lr_outcome_sample_ids`); không có thì chỉ lấy theo cột `stratum`. Mỗi dòng một ca kèm nhãn cuối."""
    p = final_labels(df)
    ids = (meta or {}).get("lr_outcome_sample_ids", {})
    rows = []
    for kind in ("lr_missed_crash", "lr_false_alarm"):
        sel = p["sample_id"].isin(ids.get(kind, [])) | (p["stratum"] == kind)
        for r in p[sel].itertuples():
            rows.append({"loại": kind, "sample_id": r.sample_id, "chain": r.chain, "tầng trong mẫu": r.stratum,
                         "nhãn cuối": r.final if isinstance(r.final, str) else "(chưa có)"})
    return pd.DataFrame(rows, columns=["loại", "sample_id", "chain", "tầng trong mẫu", "nhãn cuối"])


def merge_labels(full: pd.DataFrame, f1: str | None, f2: str | None, consensus: str | None = None,
                 relabel1: str | None = None, relabel2: str | None = None) -> pd.DataFrame:
    """Gộp nhãn từ file riêng của từng người (định dạng blind_annotatorN.csv) và file consensus vào bản đầy đủ theo sample_id.

    Chỉ ghi đè các ca có trong file; ca không có trong file giữ nguyên."""
    out = full.copy()
    jobs = [(f1, ("annotator1", "label_annotator1", "note_annotator1", "label_relabel_annotator1")),
            (f2, ("annotator2", "label_annotator2", "note_annotator2", "label_relabel_annotator2")),
            (consensus, ("label_consensus", "note_consensus")),
            (relabel1, ("label_relabel_annotator1", "note_relabel_annotator1")),
            (relabel2, ("label_relabel_annotator2", "note_relabel_annotator2"))]
    for path, cols in jobs:
        if not path:
            continue
        lab = pd.read_csv(path, dtype=str, keep_default_na=False).drop_duplicates("sample_id").set_index("sample_id")
        for col in cols:
            if col in lab:
                if col not in out:
                    out[col] = ""
                m = out["sample_id"].isin(lab.index)
                out.loc[m, col] = out.loc[m, "sample_id"].map(lab[col])
    return out


def label_warnings(df: pd.DataFrame) -> list[str]:
    """Cảnh báo nhãn lạc: nhãn điền cho ca không giao cho người đó, hoặc sample_id lạ (không có trong sample.csv)."""
    out = []
    if "assigned_to" not in df:
        return out
    for who in ("1", "2"):
        c = f"label_annotator{who}"
        if c in df:
            bad = df[(df[c].astype(str).str.strip() != "") & ~df["assigned_to"].isin([f"annotator{who}", "both"])]
            if len(bad):
                out.append(f"người {who} có nhãn ở {len(bad)} ca KHÔNG được giao (bị bỏ qua): " + ", ".join(bad["sample_id"]))
    return out


def unknown_ids(sample_ids: set, path: str | None) -> list[str]:
    if not path:
        return []
    lab = pd.read_csv(path, dtype=str, keep_default_na=False)
    return sorted(set(lab["sample_id"]) - sample_ids)


def fmt(x: float) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.3f}"


def md(t: pd.DataFrame) -> str:
    return t.to_markdown(index=False) if hasattr(t, "to_markdown") else t.to_string(index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", default=str(ROOT / "validation" / "sample.csv"))
    ap.add_argument("--labels1", default=None, help="file nhãn của người 1 (định dạng blind_annotator1.csv)")
    ap.add_argument("--labels2", default=None, help="file nhãn của người 2")
    ap.add_argument("--relabel1", default=None, help="file gán lại của người 1 (relabel_annotator1.csv)")
    ap.add_argument("--relabel2", default=None, help="file gán lại của người 2")
    ap.add_argument("--consensus", default=None, help="file thống nhất ca chung: sample_id, label_consensus, note_consensus")
    ap.add_argument("--meta", default=str(ROOT / "validation" / "sample_meta.json"), help="sample_meta.json (để lấy đủ ca sai của LR)")
    ap.add_argument("--min-n", type=int, default=5, help="dưới số ca này thì precision ghi là không ước lượng được")
    ap.add_argument("--out", default=str(ROOT / "validation" / "kappa_report.md"))
    a = ap.parse_args()
    raw = pd.read_csv(a.sample, dtype=str, keep_default_na=False)
    df = merge_labels(raw, a.labels1, a.labels2, a.consensus, a.relabel1, a.relabel2)
    warns = label_warnings(df)
    for path in (a.labels1, a.labels2, a.consensus, a.relabel1, a.relabel2):
        u = unknown_ids(set(raw["sample_id"]), path)
        if u:
            warns.append(f"{Path(path).name}: {len(u)} sample_id không có trong sample.csv (bị bỏ qua): " + ", ".join(u))
    fl = final_labels(df)
    lines = [f"# Báo cáo kiểm tra thủ công (tự sinh từ {Path(a.sample).name})", ""]
    if warns:
        lines += ["## CẢNH BÁO", ""] + [f"- {w}" for w in warns] + [""]
    st = fl["final_status"].value_counts().to_dict()
    lines += ["## Tiến độ", "", f"- Tổng ca: {len(fl)}; có nhãn cuối: {int(fl['final'].notna().sum())}; trạng thái: {st}",
              f"- Phân công: {fl['assigned_to'].value_counts().to_dict() if 'assigned_to' in fl else 'không có cột assigned_to'}", ""]
    both = fl[fl["assigned_to"] == "both"] if "assigned_to" in fl else fl
    p = paired(both, "label_annotator1", "label_annotator2")
    if p.empty:
        sys.exit("Chưa có ca chung nào được cả 2 người gán nhãn (cột label_annotator1/label_annotator2 của ca `both`).")
    k = kappa_table(both, "label_annotator1", "label_annotator2")
    agree_n = int(round(k["agree"] * k["n"])) if k["n"] else 0
    lines += [f"## Cohen's kappa trên ca chung (lượt đầu, độc lập; {len(both)} ca `both`)", "",
              f"- Số ca chung có đủ 2 nhãn: {k['n']}/{len(both)}; trùng nhãn: {agree_n}/{k['n']} ({fmt(k['agree'])})",
              f"- kappa 4 nhãn: {fmt(k['kappa_4'])}",
              f"- kappa nhị phân (có dấu hiệu = clear|possible vs legit; loại unclear; n={k['n_binary']}): {fmt(k['kappa_binary'])}", ""]
    ct = pd.crosstab(p["l1"], p["l2"], rownames=["người 1"], colnames=["người 2"])
    lines += ["Bảng chéo nhãn:", "", "```", ct.to_string(), "```", ""]
    dis = fl[fl["final_status"] == "disagree"]
    lines += [f"Ca chung bất đồng chưa có consensus: {len(dis)}" + (" — " + ", ".join(dis["sample_id"]) if len(dis) else ""), ""]
    for who in ("1", "2"):
        c1, rc = f"label_relabel_annotator{who}", f"relabel_annotator{who}"  # rc: cột trong sample.csv; nhãn lấy từ file --relabelN
        if c1 in df and rc in df:
            rel = df[df[rc].astype(str).str.strip().isin(["1", "True", "true"])]
            kr = kappa_table(rel, f"label_annotator{who}", c1)
            lines.append(f"- Nhất quán khi gán lại (người {who}; {len(rel)} ca được giao, đã gán lại {kr['n']}): "
                         f"trùng {fmt(kr['agree'])}, kappa {fmt(kr['kappa_4'])}")
    pr = precision_table(df, a.min_n)
    lines += ["", "## Precision thực tế của từng indicator (ca dương tính của rule, nhãn cuối)", "",
              "Mỗi ô là tử/mẫu (tỷ lệ). `loose` = clear+possible trên ca đã quyết định (cận trên); `strict` = chỉ clear; "
              "`lower` = clear+possible trên toàn bộ ca (unclear tính là không có dấu hiệu; cận dưới). "
              "Nhóm C (token hợp lệ tham chiếu) tách riêng, không tính vào chỉ số chính.", ""]
    show = pr.copy()
    show["ước lượng?"] = show["estimable"].map({True: "có", False: f"KHÔNG (n<{a.min_n})"})
    lines.append(md(show[["indicator", "group", "unit", "n", "ước lượng?", "loose", "strict", "lower"]]))
    lines += ["", "Indicator không ước lượng được: " + (", ".join(sorted({f"{r.indicator} ({r.group}, n={r.n})" for r in pr[(pr["unit"] == "event") & ~pr["estimable"]].itertuples()})) or "không có") + ".",
              "", "## Các tầng còn lại (theo tầng và loại sự kiện, nhãn cuối)", "",
              "`legit` = tỷ lệ gán hợp lệ: ở tầng `c_lr_high` đây là false positive của detector (token C hợp lệ thật); "
              "ở `rise_low_risk`/`negative` ca `loose` là bỏ sót.", ""]
    mr = miss_rate_table(df)
    lines.append(md(mr))
    import json
    meta = json.loads(Path(a.meta).read_text()) if a.meta and Path(a.meta).exists() else None
    lines += ["", "## Đối chứng nhóm C: LR gắn cao so với LR không cao (nhãn cuối)", "",
              "Cùng câu hỏi `general_review`, cùng kiểu hồ sơ. Nếu `legit` ở hai tầng gần nhau thì LR trên nhóm C không phân biệt được "
              "token hợp lệ; mẫu rất nhỏ, chỉ mô tả.", "", md(control_compare_table(df))]
    le = lr_error_table(df, meta)
    lines += ["", "## Ca sai của LR trên A/B (train in-sample + validation; chỉ cách chọn ca, không phải hiệu năng)", "",
              "Phân tích ca sai: `lr_missed_crash` = sụp giá ≥ 80% trong 30 ngày nhưng LR không cao; `lr_false_alarm` = không sụp nhưng LR cao. "
              "Nhãn cuối cho biết ví/pool có dấu hiệu hành vi hay không (kết cục sụp giá không phải nhãn thao túng).", "",
              md(le) if len(le) else "(không có ca)"]
    text = "\n".join(lines) + "\n"
    Path(a.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
