"""Thu OHLCV nến giờ (+ ngày ở đợt 2) cho mẫu A/B(/C) đã chọn.

Đợt 1: nến giờ từ (cutoff - 14 ngày) tới --end (mặc định 2026-11-19). Đợt 2 (chỉ từ 2026-11-23):
nến giờ từ 2026-11-19 và nến ngày từ 2026-11-12 tới 2026-11-23 (ghi thêm vào thư mục round2).
Dùng chung cache + khoá tốc độ với screen_sample.py (cùng provider `geckoterminal`). Chạy lại = tiếp tục.

  .venv/bin/python scripts/collect_sample_ohlcv.py --round 1 [--limit-per-chain 1] [--dry-run|--offline]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from memecoin.collect.common import load_config, utc_now, write_csv, write_json  # noqa: E402
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.ohlcv import GeckoTerminal, demo_client  # noqa: E402
from memecoin.collect.sample_ohlcv import (HEAD_FIELDS, load_sample, merge_rounds, part_paths,  # noqa: E402
                                            plan_window)

SCREEN = ROOT / "data/interim/task2/screening"
SOURCES = [SCREEN / "solana/selected.csv", SCREEN / "ethereum/selected.csv", SCREEN / "base/selected.csv",
           SCREEN / "group_c/selected_c.csv"]


def read_csv(path: Path) -> list[dict]:
    import csv
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--round", type=int, choices=[1, 2], required=True)
    ap.add_argument("--end", help="Ngày UTC kết thúc (không gồm). Mặc định: đợt 1 = 2026-11-19, đợt 2 = 2026-11-23")
    ap.add_argument("--hour-start2", default="2026-11-19", help="Đợt 2: đầu nến giờ (= --end của đợt 1)")
    ap.add_argument("--day-start2", default="2026-11-12", help="Đợt 2: đầu nến ngày (sau nến ngày của sàng lọc)")
    ap.add_argument("--chain", choices=["ethereum", "base", "solana"])
    ap.add_argument("--limit-per-chain", type=int, help="Chỉ lấy N token đầu mỗi chuỗi (chạy thử)")
    ap.add_argument("--max-pages", type=int, default=12)
    ap.add_argument("--offline", action="store_true", help="Chỉ đọc cache, không gọi mạng")
    ap.add_argument("--dry-run", action="store_true", help="Chỉ in kế hoạch và ước tính số lần gọi")
    ap.add_argument("--merge", action="store_true", help="Gộp đợt 1 + đợt 2 vào data/interim/ohlcv_sample/merged")
    ap.add_argument("--max-seconds", type=int, help="Dừng an toàn sau N giây")
    ap.add_argument("--output-root", type=Path, default=ROOT / "data/interim/ohlcv_sample")
    args = ap.parse_args()

    if args.merge:
        return merge(args.output_root)
    out = args.output_root / f"round{args.round}"
    end = args.end or ("2026-11-19" if args.round == 1 else "2026-11-23")
    timeframes = ["hour"] if args.round == 1 else ["hour", "day"]
    sample = load_sample(SOURCES)
    if not (SOURCES[-1]).exists():
        print("Chưa có nhóm C (group_c/selected_c.csv): bỏ qua, chạy lại sau để bổ sung.", flush=True)
    if args.chain:
        sample = [r for r in sample if r["chain"] == args.chain]
    if args.limit_per_chain:
        kept, count = [], {}
        for r in sample:
            if count.get(r["chain"], 0) < args.limit_per_chain:
                kept.append(r)
                count[r["chain"]] = count.get(r["chain"], 0) + 1
        sample = kept

    chains, now = load_config("chains.yaml"), int(time.time())
    cfg, split = chains["common"]["ohlcv"], load_config("split.yaml")
    feature_days = int(split["feature_lookback_days"])
    jobs = []
    for r in sample:
        for tf in timeframes:
            win = plan_window(r["cutoff"], tf, args.round, lookback_days=cfg["lookback_days_free"],
                              feature_days=feature_days, now=now, round_end=end,
                              day_start=args.day_start2, hour_start=args.hour_start2)
            if win:
                jobs.append((r, tf, win))
    todo = [j for j in jobs if not part_paths(out, j[1], j[0]["chain"], j[0]["pool_address"])[1].exists()]
    est = sum(min(args.max_pages, (w[1] - w[0]) // (3600 if tf == "hour" else 86400) // 1000 + 2) for _, tf, w in todo)
    print(f"Đợt {args.round}: {len(sample)} token, {len(jobs)} việc, đã xong {len(jobs) - len(todo)}, "
          f"còn {len(todo)}; ước tính tối đa ~{est} lần gọi (~{est / 10:.0f} phút ở 10 lần/phút, "
          f"trừ lần đã có cache).", flush=True)
    if args.dry_run:
        by = {}
        for r, tf, _ in todo:
            by[(r["chain"], r["group"], tf)] = by.get((r["chain"], r["group"], tf), 0) + 1
        print(json.dumps({"|".join(k): v for k, v in sorted(by.items())}, ensure_ascii=False))
        return 0

    if not args.offline:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env", override=False)
    gecko = GeckoTerminal(HttpClient(ROOT, "geckoterminal", cfg["max_requests_per_minute"] / 60,
                                     offline=args.offline, max_requests=100000), cfg,
                         demo=demo_client(ROOT, cfg, offline=args.offline, max_requests=100000))
    print(f"Nguồn mạng: {'CoinGecko Demo (key)' if gecko.demo else 'GeckoTerminal keyless'}", flush=True)
    started, done, errors = time.monotonic(), 0, 0
    for i, (r, tf, (start, stop, clipped)) in enumerate(todo, 1):
        if args.max_seconds and time.monotonic() - started > args.max_seconds:
            print("Hết thời gian cho phép: dừng an toàn; chạy lại cùng lệnh để tiếp tục.", flush=True)
            break
        csv_path, meta_path = part_paths(out, tf, r["chain"], r["pool_address"])
        try:
            rows, report = gecko.collect(r["chain"], r["pool_address"], r["token_address"], tf, start, stop,
                                         max_pages=args.max_pages)
        except (CollectionError, ValueError) as exc:
            errors += 1
            print(f"[{i}/{len(todo)}] LỖI {r['chain']} {r['pool_address'][:10]} {tf}: {exc}", flush=True)
            continue
        if report["error"] or report["stop_reason"] in {"page_limit", "cursor_stalled", "request_error"}:
            # Chưa hoàn chỉnh: không ghi meta để lần sau thu lại (trang đã thu nằm trong cache).
            errors += 1
            print(f"[{i}/{len(todo)}] CHƯA XONG {r['chain']} {r['pool_address'][:10]} {tf}: "
                  f"{report['stop_reason']} {report['error']}", flush=True)
            continue
        for row in rows:
            row.update({"round": args.round, "group": r["group"], "split": r["split"], "cutoff": r["cutoff"]})
        write_csv(csv_path, rows, HEAD_FIELDS)
        report.update(round=args.round, group=r["group"], split=r["split"], cutoff=r["cutoff"],
                      clipped_by_free_window=clipped, collected_at=utc_now())
        write_json(meta_path, report)
        done += 1
        if done % 10 == 0 or i == len(todo):
            print(f"[{i}/{len(todo)}] {r['chain']} {tf} {report['candles']} nến, dừng: {report['stop_reason']}; "
                  f"gọi mạng {gecko.client.stats()}", flush=True)
    combine(out, args.round, end)
    print(f"Xong lượt: {done} việc mới, {errors} lỗi/chưa xong.", flush=True)
    return 2 if errors else 0


def load_parts(out: Path) -> tuple[list[dict], list[dict]]:
    rows, metas = [], []
    for meta in sorted((out / "parts").glob("*/*.meta.json")):
        metas.append(json.loads(meta.read_text(encoding="utf-8")))
        rows.extend(read_csv(meta.with_name(meta.name.replace(".meta.json", ".csv"))))
    return rows, metas


def combine(out: Path, round_no: int, end: str) -> None:
    """Dựng bảng tổng hợp của MỘT đợt từ các file phần (tái tạo được, không đụng đợt khác)."""
    rows, metas = load_parts(out)
    rows, dup = merge_rounds([rows])
    write_csv(out / "ohlcv.csv", rows, HEAD_FIELDS)
    write_json(out / "coverage.json", {"round": round_no, "end_exclusive": end, "rows": len(rows),
                                       "duplicates_dropped": dup, "series": metas})
    if rows:
        import duckdb
        db = duckdb.connect()
        db.execute("COPY (SELECT * FROM read_csv_auto(?, header=true, all_varchar=true)) TO ? (FORMAT PARQUET)",
                   [str(out / "ohlcv.csv"), str(out / "ohlcv.parquet")])
        db.close()


def merge(root: Path) -> int:
    rounds = [read_csv(root / f"round{n}/ohlcv.csv") for n in (1, 2) if (root / f"round{n}/ohlcv.csv").exists()]
    rows, dropped = merge_rounds(rounds)
    write_csv(root / "merged/ohlcv.csv", rows, HEAD_FIELDS)
    print(f"Gộp {len(rounds)} đợt: {len(rows)} nến, bỏ {dropped} nến trùng (giữ đợt sớm).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
