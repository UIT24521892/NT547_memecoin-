"""Thu swap Solana cho mẫu A/B: cửa sổ 7 ngày lịch kết thúc ở ngày cutoff.

Làm gì: với mỗi token, lấy giao dịch của pool qua Helius `getTransactionsForAddress`, giải mã bằng
`memecoin.collect.solana_swaps` (so số dư), ghi `data/interim/solana_swaps/<pool>.csv` và `manifest.csv`.
Raw nằm dưới `data/raw/<ngày thu>/helius/` (do HttpClient ghi, bất biến). Chạy lại dùng cache, không tốn credit.
Cửa sổ [cutoff-6 ngày 00:00, cutoff+1 ngày 00:00) UTC: gồm cả ngày cutoff (nến ngày cutoff đóng cuối ngày).
Trần `common.swap_cap_per_token` SWAP THẬT/token (50.000 từ 20/11; 10.000 trước đó) (giao dịch giải mã được thành swap của pool), đọc từ cuối cửa sổ lùi về;
vượt trần thì `swaps_partial=true` và phần thiếu là đầu cửa sổ (từ 2026-11-20).
Trước 20/11 trần đếm mọi giao dịch và đọc từ đầu cửa sổ; token đã đủ cửa sổ theo cách cũ được giữ
(chiều đọc không đổi kết quả), token chạm trần theo cách cũ được thu lại. Bản cũ:
`data/interim/solana_swaps_v1_asc_2026-11-19/`.
Ước tính credit: ~10 credit/lần gọi gTFA (chưa xác minh riêng).
Nhóm C (token tham chiếu, chỉ đo false positive): `--group-c` đọc
`data/interim/task2/screening/group_c/selected_c.csv` và ghi `data/interim/solana_swaps_c/` (không đụng A/B),
cùng cửa sổ, cùng trần, cùng chiều đọc như A/B.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from memecoin.collect.http import CollectionError, HttpClient  # noqa: E402
from memecoin.collect.solana import HeliusReader  # noqa: E402
from memecoin.collect.group_c import load_group_c  # noqa: E402
from memecoin.collect.common import write_csv  # noqa: E402
from memecoin.collect.solana_swaps import FIELDS, SKIP_REASONS, decode_swap  # noqa: E402

# Đếm dòng theo `trader_status`, dùng cho các cột trong manifest (2026-12-04: thiếu các cột này
# làm DictWriter lỗi giữa lúc ghi đè manifest → manifest cụt; nay ghi nguyên tử + giữ mọi cột sẵn có).
STATUSES = ("exact_signer", "exact_not_signer", "route_signer_assumed", "fee_payer_assumed", "unclear")
DECODED_WITH = "reader_fix_2026-12-02"

CREDITS_PER_CALL = 10   # ước tính, chưa xác minh


def load_dotenv_if_needed() -> None:
    """Nạp .env như cli (client không tự nạp); không in nội dung."""
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)


def pick_tokens(limit: int, splits: tuple[str, ...], group_c: bool = False) -> list[dict[str, str]]:
    if group_c:   # cùng thứ tự `order` của bước chọn C (xáo bằng seed), không theo kết quả nào
        return load_group_c("solana", ROOT, splits)[:limit]
    path = ROOT / "data/interim/task2/screening/solana/selected.csv"
    rows = [r for r in csv.DictReader(path.open(encoding="utf-8")) if r["selected_group"] and r["split"] in splits]
    rows.sort(key=lambda r: int(r["order"]))   # thứ tự xáo ngẫu nhiên của bước sàng lọc, không theo kết quả nào
    return rows[:limit]


def window(cutoff: str) -> tuple[int, int]:
    day = dt.datetime.strptime(cutoff, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    return int((day - dt.timedelta(days=6)).timestamp()), int((day + dt.timedelta(days=1)).timestamp())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int, default=30, help="số token (theo thứ tự order)")
    ap.add_argument("--skip", type=int, default=0, help="bỏ qua N token đầu (để chạy thử rồi chạy tiếp)")
    ap.add_argument("--splits", nargs="+", default=["train", "validation"])
    ap.add_argument("--max-requests", type=int, default=2000, help="ngân sách số lần gọi mạng")
    ap.add_argument("--credit-stop", type=int, default=150000, help="dừng nếu ước tính credit vượt mức này")
    ap.add_argument("--max-pages", type=int, default=3000,
                    help="số trang tối đa/token (100 giao dịch/trang); chặn chi phí cho token nhiều bot")
    ap.add_argument("--force", action="store_true", help="thu lại cả token đã đủ cửa sổ")
    ap.add_argument("--pool", nargs="+", default=[],
                    help="chỉ chạy các pool này (vd. giải mã lại từ cache sau khi sửa bộ đọc); dùng kèm --force")
    ap.add_argument("--group-c", action="store_true",
                    help="thu nhóm C (selected_c.csv), ghi data/interim/solana_swaps_c/")
    args = ap.parse_args()
    load_dotenv_if_needed()
    full_config = yaml.safe_load((ROOT / "configs/chains.yaml").read_text(encoding="utf-8"))
    config = full_config["solana"]
    import os
    client = HttpClient(ROOT, "helius", config["rpc"]["max_requests_per_second"], max_requests=args.max_requests,
                        secrets=(os.environ.get("HELIUS_API_KEY", ""),))
    helius = HeliusReader(client, config)
    out_dir = ROOT / ("data/interim/solana_swaps_c" if args.group_c else "data/interim/solana_swaps")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.csv"
    mfields = ["token_address", "pool_address", "split", "cutoff", "window_start", "window_end_exclusive",
               "transactions", "swaps", "swaps_partial", "stop_reason", "error", "sort_order", "cap_basis", "cap",
               "covered_from", *[f"skip_{r}" for r in SKIP_REASONS],
               "trader_fee_payer_assumed", "network_requests", "seconds", "est_credits", "collected_at",
               *[f"trader_{s}" for s in STATUSES if s != "fee_payer_assumed"], "decoded_with"]
    done: dict[str, dict] = {}
    if manifest_path.exists():
        reader = csv.DictReader(manifest_path.open(encoding="utf-8"))
        done = {r["pool_address"]: r for r in reader}
        mfields += [f for f in (reader.fieldnames or []) if f not in mfields]  # giữ cột do script khác thêm
    tokens = pick_tokens(args.skip + args.limit, tuple(args.splits), args.group_c)[args.skip:]
    if args.pool:
        tokens = [t for t in tokens if t["pool_address"] in set(args.pool)]
    spent = 0
    cap = int(full_config["common"]["swap_cap_per_token"])
    for t in tokens:
        old = done.get(t["pool_address"])
        same_rule = old and old.get("sort_order") == "desc" and old.get("cap_basis") == "swaps" \
            and old.get("cap") == str(cap) and old.get("stop_reason") == "swap_cap"  # lỗi mạng thì thu tiếp
        if old and not args.force and (old["swaps_partial"] == "False" or same_rule):
            print(f"{t['token_address'][:8]}: bỏ qua (đã có, partial={old['swaps_partial']})", flush=True)
            continue
        before = client.network_requests
        started = time.monotonic()
        start, end = window(t["cutoff"])
        try:
            # Trần đếm swap thật của pool: giải mã thử từng giao dịch (giải mã lại bên dưới để ghi dòng).
            def is_swap(tx: dict, pool: str = t["pool_address"], mint: str = t["token_address"]) -> bool:
                return decode_swap(tx, pool, mint).row is not None
            records, report = helius.history(t["pool_address"], start, end, page_size=100, max_pages=args.max_pages,
                                             max_transactions=cap, sort_order="desc", count_if=is_swap)
        except CollectionError as exc:
            print(f"{t['pool_address'][:8]}: lỗi {exc}", flush=True)
            break
        skips = dict.fromkeys(SKIP_REASONS, 0)
        rows = []
        for rec in records:
            res = decode_swap(rec["transaction"], t["pool_address"], t["token_address"],
                              collected_at=rec["collected_at"], raw_ref=rec["raw_ref"])
            if res.row:
                rows.append(res.row)
            else:
                skips[res.reason] += 1
        rows.sort(key=lambda r: (r["block_time"], r["tx_hash"]))
        if report["swaps_partial"] and len(rows) > cap:
            rows = rows[-cap:]  # trang cuối có thể vượt trần vài dòng: giữ đúng `cap` swap sát cutoff nhất
        with (out_dir / f"{t['pool_address']}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        calls = client.network_requests - before
        spent += calls * CREDITS_PER_CALL
        done[t["pool_address"]] = {
            "token_address": t["token_address"], "pool_address": t["pool_address"], "split": t["split"],
            "cutoff": t["cutoff"], "window_start": start, "window_end_exclusive": end,
            "transactions": report["transactions"], "swaps": len(rows), "swaps_partial": report["swaps_partial"],
            "stop_reason": report["stop_reason"], "error": report["error"],
            "sort_order": report["sort_order"], "cap_basis": "swaps", "cap": cap,
            "covered_from": rows[0]["block_time"] if rows and report["swaps_partial"] else "",
            **{f"skip_{k}": v for k, v in skips.items()},
            "trader_fee_payer_assumed": sum(r["trader_status"] == "fee_payer_assumed" for r in rows),
            "network_requests": calls, "seconds": round(time.monotonic() - started, 1),
            "est_credits": calls * CREDITS_PER_CALL,
            "collected_at": records[0]["collected_at"] if records else "",
            **{f"trader_{s}": sum(r["trader_status"] == s for r in rows) for s in STATUSES},
            "decoded_with": DECODED_WITH}
        write_csv(manifest_path, list(done.values()), mfields)  # nguyên tử: lỗi giữa chừng giữ bản cũ
        d = done[t["pool_address"]]
        print(f"{t['token_address'][:8]} {t['split']} cutoff={t['cutoff']}: tx={d['transactions']} swap={d['swaps']} "
              f"partial={d['swaps_partial']} gọi={calls} {d['seconds']}s", flush=True)
        if spent >= args.credit_stop:
            print(f"Dừng: ước tính {spent} credit >= {args.credit_stop}")
            break
    print(f"Tổng gọi mạng mới={client.network_requests}, cache hit={client.cache_hits}, ước tính credit={spent}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
