"""Sinh 2 ca LÀM NÓNG (W1, W2) ngoài mẫu kiểm tay: validation/warmup/{W1.md,W2.md,warmup.csv}.

Dùng lại đúng code của make_dossiers.py (hồ sơ cùng mẫu với hồ sơ thật) và make_validation_sample.py (facts, link).
Chọn bằng seed cố định trong token A/B tập TRAIN, KHÔNG có trong validation/sample.csv (so theo token_address, phân biệt
hoa thường), có swap trong cửa sổ của ca. W1 = token EVM không cờ; W2 = token Solana có ngày wash gắn cờ (nếu có).
Không đụng validation/dossiers/, sample.csv, blind_*.csv, *_meta.json. Chỉ đọc dữ liệu đã thu (không gọi API).
Chạy:  .venv/bin/python scripts/make_warmup.py [--seed 2026] [--out validation/warmup]
Ghi chú người phân tích (vì sao chọn, cờ gì) ghi ra ANALYST_WARMUP.md: người gán không mở.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_dossiers as md  # noqa: E402
import make_validation_sample as mv  # noqa: E402

ROOT = md.ROOT
BLIND_COLS = ["sample_id", "chain", "token_address", "pool_address", "question", "event_day", "facts", "links", "dossier",
              "label_annotator1", "note_annotator1", "label_annotator2", "note_annotator2"]


def n_swaps(chain: str, pool: str, w0: pd.Timestamp, w1: pd.Timestamp) -> int:
    s = mv.load_pool_swaps(chain, pool, False)
    return 0 if s is None else int(((s["block_time"] >= w0) & (s["block_time"] < w1)).sum())


def candidates() -> pd.DataFrame:
    """Token A/B tập train, ngoài sample.csv, kèm cờ wash/LPI sàng lọc OHLCV."""
    used = set(pd.read_csv(ROOT / "validation" / "sample.csv", dtype=str)["token_address"])
    lt = mv.read(mv.IND / "lpi" / "tokens.csv")
    lt = lt[(lt["split"] == "train") & lt["group"].isin(["A", "B"]) & lt["swaps_available"].astype(bool)]
    w = mv.read(mv.IND / "wash_trading" / "summary_by_token.csv")[["pool_address", "flagged_days"]]
    d = lt.merge(w, on="pool_address", how="left")
    d = d[~d["token_address"].isin(used)].copy()  # so khớp chính xác (Solana phân biệt hoa thường)
    d["flag_wash"] = d["flagged_days"].fillna(0) > 0
    d["flag_lpi"] = d["n_flagged"].fillna(0) > 0
    d["flag"] = d["flag_wash"] | d["flag_lpi"]
    return d.sort_values(["chain", "pool_address"]).reset_index(drop=True)


def row_for(r: pd.Series, question: str, day: str | None, ret_map: pd.Series) -> dict:
    cutoff = pd.Timestamp(r["cutoff"]).strftime("%Y-%m-%d")
    if day is None:  # xem chung 7 ngày tới hết ngày cutoff
        w0, w1 = mv.pre_cutoff_span(cutoff)
        day = cutoff
    else:
        w0, w1 = mv.day_span(day)
    txs = mv.pick_txs(r["chain"], r["pool_address"], False, w0, w1)
    row = {"chain": r["chain"], "group": r["group"], "token_address": r["token_address"], "pool_address": r["pool_address"],
           "question": question, "event_day": mv.ymd(day), "cutoff": cutoff, "win_start": mv.ymd(w0), "win_end": mv.ymd(w1),
           "links": mv.make_links(r["chain"], r["token_address"], r["pool_address"], txs)}
    row["facts"] = mv.uniform_facts(pd.Series(row), ret_map.get(r["pool_address"]))
    return row


def pick(d: pd.DataFrame, rng: np.random.Generator, ret_map: pd.Series, solana: bool, want_flag: bool) -> tuple[dict, str]:
    """Chọn 1 ca; trả (dòng, ghi chú cho người phân tích)."""
    d = d[(d["chain"] == "solana") == solana]
    pref = d[d["flag"] == want_flag]
    for pool_df, tag in ((pref, "đúng ưu tiên"), (d, "dự phòng: không có ứng viên đúng ưu tiên")):
        idx = list(rng.permutation(len(pool_df)))
        for i in idx:
            r = pool_df.iloc[i]
            day, q = None, "general_review"
            if r["flag_wash"] and solana:
                fl = mv.read(mv.IND / "wash_trading" / "flagged_days.csv")
                fd = sorted(fl.loc[fl["pool_address"] == r["pool_address"], "day"])
                if fd:
                    day, q = fd[0], "wash_trading"
            row = row_for(r, q, day, ret_map)
            if n_swaps(row["chain"], row["pool_address"], pd.Timestamp(row["win_start"], tz="UTC"),
                       pd.Timestamp(row["win_end"], tz="UTC")) > 0:
                note = (f"{r['chain']}, tập {r['split']}, nhóm {r['group']}, cutoff {row['cutoff']}; cờ sàng lọc OHLCV: "
                        f"wash={bool(r['flag_wash'])}, LPI={bool(r['flag_lpi'])}; câu hỏi {q}, ngày {row['event_day']}; "
                        f"chọn theo seed ({tag}).")
                return row, note
    raise SystemExit("Không có ứng viên có swap trong cửa sổ")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default=str(ROOT / "validation" / "warmup"))
    a = ap.parse_args()
    out = Path(a.out)
    if out.resolve() == (ROOT / "validation").resolve() or out.resolve() == (ROOT / "validation" / "dossiers").resolve():
        raise SystemExit("Không ghi vào validation/ hoặc validation/dossiers/")
    rng = np.random.default_rng([a.seed, 3])
    d = candidates()
    feats = mv.feature_rows()
    ret_map = feats.set_index("pool_address")["vp_ret_total"]
    rows, notes = [], []
    for sid, solana, want_flag in (("W1", False, False), ("W2", True, True)):
        row, note = pick(d, rng, ret_map, solana, want_flag)
        row["sample_id"] = sid
        row["dossier"] = f"validation/warmup/{sid}.md"
        rows.append(row)
        notes.append((sid, note))
    out.mkdir(parents=True, exist_ok=True)
    for r in rows:
        text, missing = md.dossier(pd.Series(r))
        (out / f"{r['sample_id']}.md").write_text(text)
    df = pd.DataFrame(rows)
    for c in BLIND_COLS:
        if c not in df:
            df[c] = ""
    df[BLIND_COLS].to_csv(out / "warmup.csv", index=False)
    (out / "ANALYST_WARMUP.md").write_text(
        "# Ghi chú người phân tích về 2 ca làm nóng (người gán KHÔNG mở)\n\n"
        f"Chọn bằng `scripts/make_warmup.py --seed {a.seed}`: token A/B tập train, ngoài `validation/sample.csv` (so theo "
        "token_address), có swap trong cửa sổ; W1 ưu tiên token EVM không cờ, W2 ưu tiên token Solana có cờ wash/LPI.\n\n"
        + "\n".join(f"- {s}: {n}" for s, n in notes) + "\n")
    print("Đã ghi", out, *[f"{s}: {n}" for s, n in notes], sep="\n")


if __name__ == "__main__":
    main()
