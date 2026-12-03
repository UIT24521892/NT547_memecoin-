"""Tạo mẫu phân tầng cho bước kiểm tra thủ công: validation/sample.csv (bản đầy đủ) và 2 file mù
validation/blind_annotator1.csv, blind_annotator2.csv (mỗi file chỉ gồm ca của người đó + ca chung).

Chỉ đọc kết quả indicator, bảng feature, điểm model và swap/nến đã thu (không gọi API). Chỉ split train + validation
(test chỉ chạy một lần cuối). Không gán nhãn: các cột label_* để trống cho 2 người gán.

Tầng (cột `stratum`, mỗi ca đúng một tầng; thứ tự ưu tiên khi chọn):
  c_lr_high        : MỌI token nhóm C bị detector (LR) gắn "cao" (PLAN 4.1 bắt buộc kiểm tay)
  label_flip       : token đổi nhãn ở biến thể "im lặng >= 14 ngày" (data/processed/model/label_silent14_flips.csv)
  rise_low_risk    : A/B tăng > 100% trước cutoff nhưng không indicator nào gắn cờ (đề bài bắt buộc), lấy hết ứng viên.
                     LƯU Ý: chỉ một phần có LR thấp (5/9 ở lần sinh 03/12 có LR gắn cao); phân tích tách theo model_flag
  lr_high_no_flag  : LR gắn cao nhưng không indicator nào gắn cờ (A/B)
  lr_low_flagged   : LR không gắn cao nhưng có ca indicator (strong/near) (A/B)
  strong_positive  : rule xác nhận: ngày wash, rug xác nhận, đợt pump & dump (sau cutoff, và TRƯỚC cutoff có swap)
  phase2_rejected  : qua sàng lọc pha 1 (wash/LPI) nhưng pha 2 bằng swap bác
  near_threshold   : chưa xác minh được (wash/LPI thiếu swap), rug "chưa xác nhận", ngày wash chỉ đổi kết quả
                     trong lưới độ nhạy
  negative         : token A/B "sạch" (định nghĩa dưới), không tăng > 100%, ưu tiên token có swap
Tầng BỔ SUNG (sinh sau cùng bằng rng riêng, KHÔNG đổi 65 ca lõi và phân công của chúng; tắt bằng --no-supplement):
  c_lr_low_control : token C có LR KHÔNG gắn cao, chưa có ca nào trong mẫu; đối chứng cho c_lr_high (cùng câu hỏi
                     general_review và cùng kiểu hồ sơ), chọn ngẫu nhiên rải theo chuỗi (--n-c-low-control, mặc định 4)
  lr_missed_crash  : A/B train/validation, nhãn kết cục = 1 nhưng lr_flag = 0; lấy MỌI token chưa có trong mẫu
  lr_false_alarm   : A/B train/validation, nhãn kết cục = 0 nhưng lr_flag = 1; lấy MỌI token chưa có trong mẫu
  lr_flag ở train là in-sample: chỉ là cách chọn ca, không phải ước lượng hiệu năng. Ca bổ sung đều dùng câu hỏi
  `general_review`; event_type riêng (`*_review`) chỉ nằm ở sample.csv, file mù và hồ sơ không có cột này.
Tầng bắt buộc được chọn trước; phần ngân sách còn lại (--n-total trừ đi) chia cho strong/phase2/near theo
--weights, mỗi tầng chọn xoay vòng theo loại sự kiện rồi theo chuỗi. Với token C/flip đã có ca indicator thì dùng ca đó
(event_type giữ nguyên để tính precision); chưa có thì tạo ca `general_review` / `silent_after_cutoff`.
Tối đa 1 ca cho mỗi (pool, indicator). Điểm model chỉ lưu ở sample.csv (model_score, model_flag), KHÔNG vào file mù.

"Sạch" = đồng thời (a) không ngày nến nào gắn cờ sàng lọc wash/LPI và không rug/pump & dump nào trong
(cutoff, cutoff + 30 ngày] theo các file indicator đã chạy; (b) không đợt pump & dump nến giờ nào kết thúc
TRƯỚC cutoff (vp_n_pump_dump_before = 0 trong features.csv); (c) pool không có ca nào khác trong mẫu.
Điều kiện (a) dùng sự kiện SAU cutoff chỉ để chọn ca cho người gán, không phải feature.

Cách chạy:  .venv/bin/python scripts/make_validation_sample.py [--seed 2026] [--n-total 65] [--n-both 25]
            [--predictions data/processed/model/predictions.csv --score-col lr_prob --flag-col lr_flag]
            [--c-scores data/processed/model/group_c_scores.csv --c-score-col lr_vptg_prob --c-flag-col lr_vptg_flag]
            [--flips data/processed/model/label_silent14_flips.csv] [--skip-sensitivity] [--force]
Khi model chạy lại (predictions.csv / group_c_scores.csv / features.csv đổi): chạy lại lệnh trên với --force
TRƯỚC khi ai gán nhãn (sau đó sinh lại sẽ mất nhãn). sample_id là băm ổn định của (chain, pool, indicator, loại, ngày).
Mặc định KHÔNG ghi đè sample.csv đã có (cần --force). Ghi: sample.csv, blind_annotator1/2.csv, sample_meta.json
(seed, tham số, bảng phân bổ, sha256 các file đầu vào). Sau đó chạy scripts/make_dossiers.py để sinh hồ sơ bằng chứng.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
INTERIM = ROOT / "data" / "interim"
IND = INTERIM / "indicators"
FEATURES = ROOT / "data" / "processed" / "features" / "features.csv"
HOURLY = INTERIM / "ohlcv_sample" / "merged" / "ohlcv.csv"
SPLITS = ["train", "validation"]
MAX_TX = 3
PINNED: dict[str, dict] = {}  # file đầu vào đã đọc: số byte, sha256

FULL_COLUMNS = ["sample_id", "stratum", "chain", "group", "token_address", "pool_address", "split", "cutoff",
                "indicator", "event_type", "question", "event_day", "win_start", "win_end", "facts", "evidence",
                "links", "tool_note", "model_score", "model_flag", "assigned_to",
                "annotator1", "label_annotator1", "note_annotator1",
                "annotator2", "label_annotator2", "note_annotator2",
                "label_consensus", "note_consensus",
                "relabel_annotator1", "relabel_annotator2", "label_relabel_annotator1", "label_relabel_annotator2"]


def blind_columns(who: int) -> list[str]:
    """Cột file mù của người `who` (1 hoặc 2). Không có tầng, loại sự kiện, nhóm, kết luận rule, điểm model."""
    return ["sample_id", "chain", "token_address", "pool_address", "question", "event_day", "facts", "links", "dossier",
            f"annotator{who}", f"label_annotator{who}", f"note_annotator{who}"]
# Gán lại 20%: file riêng sinh SAU lượt 1 bằng scripts/make_relabel_files.py (không có nhãn/ghi chú cũ, không báo trước ca nào)


STRATA_MANDATORY = ["c_lr_high", "label_flip", "rise_low_risk"]


def read(p: Path, **kw) -> pd.DataFrame:
    """Đọc CSV từ một ảnh chụp byte duy nhất và ghi sha256 vào PINNED. File không có thì trả bảng rỗng."""
    if not p.exists():
        return pd.DataFrame()
    raw = p.read_bytes()
    PINNED[str(p.relative_to(ROOT))] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    return pd.read_csv(io.BytesIO(raw), **kw)


# ---------------------------------------------------------------- liên kết explorer
EXPLORER = {"ethereum": "https://etherscan.io", "base": "https://basescan.org", "solana": "https://solscan.io"}


def link_token(chain: str, token: str) -> str:
    return f"{EXPLORER[chain]}/token/{token}"


def link_pool(chain: str, pool: str) -> str | None:
    """Pool EVM V2/V3 là địa chỉ 42 ký tự; pool V4 là id 66 ký tự (không có trang địa chỉ)."""
    if chain == "solana":
        return f"https://solscan.io/account/{pool}"
    return f"{EXPLORER[chain]}/address/{pool}" if len(pool) == 42 else None


def link_tx(chain: str, tx: str) -> str:
    return f"https://solscan.io/tx/{tx}" if chain == "solana" else f"{EXPLORER[chain]}/tx/{tx}"


def fmt_change(ret: float | None) -> str:
    """Thay đổi giá tích luỹ (tỷ lệ) -> chuỗi %. Giá về gần 0 ghi '≤ -99,99%' thay vì làm tròn thành -100%."""
    if ret is None or pd.isna(ret):
        return "không có dữ liệu"
    if ret <= -0.9999:
        return "≤ -99,99% (gần như mất hết giá)"
    return f"{ret * 100:+,.1f}%"


def uniform_facts(r: pd.Series, ret: float | None) -> str:
    """Mẫu câu `facts` DUY NHẤT cho mọi tầng (cùng trường, cùng thứ tự): người gán không suy được tầng từ mẫu câu.

    Số swap đếm TỪNG LOG Swap (không gộp trùng tx_hash) trong cửa sổ của ca; số giao dịch duy nhất ghi riêng."""
    w0, w1 = pd.Timestamp(r["win_start"], tz="UTC"), pd.Timestamp(r["win_end"], tz="UTC")
    s = load_pool_swaps(r["chain"], r["pool_address"], r["group"] == "C")
    swaps = "swap đã thu trong cửa sổ: không có dữ liệu"
    if s is not None:
        w = s[(s["block_time"] >= w0) & (s["block_time"] < w1)]
        if len(w):
            swaps = (f"swap đã thu trong cửa sổ: {len(w)} log ({w['tx_hash'].nunique()} giao dịch duy nhất), "
                     f"{w['trader'].nunique()} ví duy nhất, tỷ lệ log mua {(w['side'] == 'buy').mean():.2f}")
        else:
            swaps = "swap đã thu trong cửa sổ: 0"
    return (f"Cutoff {r['cutoff']}; cửa sổ của ca {ymd(w0)} đến {ymd(w1 - pd.Timedelta(days=1))}; "
            f"giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: {fmt_change(ret)}; {swaps}")


def short(addr: str) -> str:
    """Rút gọn địa chỉ để đọc (giữ nguyên hoa/thường: Solana phân biệt)."""
    return addr if len(addr) <= 12 else f"{addr[:6]}…{addr[-4:]}"


# ---------------------------------------------------------------- swap đã thu
_SWAP_CACHE: dict[tuple[str, str, bool], pd.DataFrame | None] = {}


def load_pool_swaps(chain: str, pool: str, group_c: bool) -> pd.DataFrame | None:
    """Swap đã thu của một pool: tx_hash, block_time (UTC), trader, amount_quote, side. Không có thì None."""
    key = (chain, pool, group_c)
    if key in _SWAP_CACHE:
        return _SWAP_CACHE[key]
    if chain == "solana":
        f = INTERIM / ("solana_swaps_c" if group_c else "solana_swaps") / f"{pool}.csv"
    else:
        f = INTERIM / ("evm_swaps_c" if group_c else "evm_swaps") / chain / "pools" / f"{pool}.csv"
    out = None
    if f.exists():
        d = pd.read_csv(f, usecols=["tx_hash", "block_time", "trader", "amount_quote", "side"])
        if chain == "solana":
            d["block_time"] = pd.to_datetime(d["block_time"], unit="s", utc=True)
        else:
            d["block_time"] = pd.to_datetime(d["block_time"], utc=True, format="mixed")
        out = d  # KHÔNG gộp trùng tx_hash: một giao dịch có thể có nhiều log Swap của cùng pool (đếm từng log, như indicator)
    _SWAP_CACHE[key] = out
    return out


def pick_txs(chain: str, pool: str, group_c: bool, start: pd.Timestamp, end_excl: pd.Timestamp) -> list[str]:
    """Tối đa MAX_TX giao dịch có lượng quote lớn nhất trong [start, end_excl). Cố định, không ngẫu nhiên."""
    s = load_pool_swaps(chain, pool, group_c)
    if s is None:
        return []
    w = s[(s["block_time"] >= start) & (s["block_time"] < end_excl)].drop_duplicates("tx_hash")
    return list(w.sort_values(["amount_quote", "tx_hash"], ascending=[False, True]).head(MAX_TX)["tx_hash"])


def make_links(chain: str, token: str, pool: str, txs: list[str]) -> str:
    parts = [f"token={link_token(chain, token)}"]
    pl = link_pool(chain, pool)
    parts.append(f"pool={pl}" if pl else f"pool_id_v4={pool}")
    parts += [f"tx{i}={link_tx(chain, tx)}" for i, tx in enumerate(txs[:MAX_TX], 1)]
    return " ; ".join(parts)


def day_span(day: Any) -> tuple[pd.Timestamp, pd.Timestamp]:
    t = pd.Timestamp(day)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return t.floor("D"), t.floor("D") + pd.Timedelta(days=1)


def pre_cutoff_span(cutoff: Any) -> tuple[pd.Timestamp, pd.Timestamp]:
    """7 ngày lịch tới hết ngày cutoff (cùng cửa sổ feature)."""
    _, end = day_span(cutoff)
    return end - pd.Timedelta(days=7), end


def ymd(x: Any) -> str:
    return pd.Timestamp(x).strftime("%Y-%m-%d")


# ---------------------------------------------------------------- dựng ca
def case(stratum, r, indicator, event_type, event_day, evidence, facts, txs, question=None, tool_note="", win=None) -> dict:
    """Một ca. `r` có chain, token_address, pool_address, split, group. `facts` = dữ kiện trung tính cho bản mù."""
    return {
        "stratum": stratum, "chain": r["chain"], "group": r["group"], "token_address": r["token_address"],
        "pool_address": r["pool_address"], "split": r["split"], "indicator": indicator,
        "event_type": event_type, "event_day": ymd(event_day), "evidence": evidence, "facts": facts,
        "question": question or indicator,
        "links": make_links(r["chain"], r["token_address"], r["pool_address"], txs), "tool_note": tool_note,
        "win_start": ymd(win[0]) if win else "", "win_end": ymd(win[1]) if win else "",
    }


def wash_makers(chain: str, pool: str, group_c: bool, day: Any, th: dict) -> dict:
    """Maker của một pool-ngày: danh sách theo volume, tập bị gắn cờ (zero-risk hoặc, nếu không có, vừa mua vừa bán)
    và giao dịch lớn nhất của các maker đó. Dùng lại hàm của indicator để khớp với rule."""
    from memecoin.indicators import wash_trading as wt
    s = load_pool_swaps(chain, pool, group_c)
    empty = {"top": [], "flagged": [], "txs": []}
    if s is None:
        return empty
    d0, d1 = day_span(day)
    w = s[(s["block_time"] >= d0) & (s["block_time"] < d1)].copy()
    if w.empty:
        return empty
    w["pool_address"] = pool
    w["amount_usd"] = np.nan
    md = wt.maker_daily(w, wt.unit_of(th))
    md = md.sort_values(["total", "maker"], ascending=[False, True])
    zr = wt.zero_risk_makers(md, th)
    flagged = zr if len(zr) else md[md["both"]]
    key = flagged.sort_values(["total", "maker"], ascending=[False, True]).head(MAX_TX)
    pick = key if len(key) else md.head(MAX_TX)
    txs: list[str] = []
    for m in pick["maker"]:
        sw = w[w["trader"] == m].sort_values(["amount_quote", "tx_hash"], ascending=[False, True])
        txs += [t for t in sw["tx_hash"].head(2) if t not in txs]
    row = lambda t: [(r.maker, float(r.buy), float(r.sell)) for r in t.itertuples()]  # noqa: E731
    return {"top": row(md.head(MAX_TX)), "flagged": row(key), "txs": txs[:MAX_TX]}


def fmt_makers(ms: list[tuple[str, float, float]]) -> str:
    return "; ".join(f"{short(m)} (mua {b:.4g}/bán {s:.4g} quote)" for m, b, s in ms) or "không có"


def wash_cases(group_c: bool, th: dict) -> list[dict]:
    """Wash trading: ngày xác nhận (strong), ngày gắn cờ nhưng pha 2 bác (phase2_rejected), ngày chưa xác minh."""
    base = IND / ("group_c" if group_c else "") / "wash_trading"
    ev, fl = read(base / "events.csv"), read(base / "flagged_days.csv")
    out = []
    if len(ev):
        ev = ev[ev["split"].isin(SPLITS)]
    for r in (ev.to_dict("records") if len(ev) else []):
        r["group"] = r["selected_group"]
        mk = wash_makers(r["chain"], r["pool_address"], group_c, r["day"], th)
        neutral = f"Ngày {ymd(r['day'])}: volume ngày {r['day_volume']:.4g} (đơn vị quote), {r['n_makers']} maker; maker lớn nhất: {fmt_makers(mk['top'])}"
        if r["is_event"]:
            parts = []
            if r["is_zero_risk"]:
                parts.append(f"zero-risk: {r['n_zero_risk_makers']} maker")
            if r["is_circular"]:
                parts.append(f"circular: {r['circular_share_pct']:.1f}% volume từ maker vừa mua vừa bán")
            if r["is_coordinated"]:
                parts.append(f"coordinated: {r['n_coordinated_makers']} maker lặp lại")
            txt = (f"{'; '.join(parts)}; volume ngày {r['day_volume']:.4g} quote, {r['n_makers']} maker. "
                   f"Maker bị gắn cờ lớn nhất (link tx là của các maker này): {fmt_makers(mk['flagged'])}")
            out.append(case("strong_positive", r, "wash_trading", "wash_event", r["day"], txt, neutral, mk["txs"]))
        else:
            txt = ("Gắn cờ sàng lọc, có swap nhưng pha 2 không xác nhận. " + neutral)
            out.append(case("phase2_rejected", r, "wash_trading", "wash_flagged_phase2_rejected", r["day"], txt,
                            neutral, mk["txs"]))
    if len(fl):  # ngày gắn cờ nhưng chưa xác minh được (không có trong events.csv)
        fl = fl[fl["split"].isin(SPLITS) & ~fl["verifiable"]]
        for r in fl.to_dict("records"):
            r["group"] = r["selected_group"]
            neutral = f"Ngày {ymd(r['day'])}: volume +{r['volume_change_pct']:.0f}% so với hôm trước, giá {r['return_pct']:+.1f}%, volume ${r['volume_usd']:,.0f}"
            out.append(case("near_threshold", r, "wash_trading", "wash_flagged_unverifiable", r["day"],
                            f"Gắn cờ sàng lọc; chưa xác minh bằng swap ({r['unverifiable_reason']}). " + neutral,
                            neutral, [], tool_note="Không có swap đã thu cho ngày này: tự xem explorer"))
    return out


def wash_sensitivity_only(group_c: bool, th_all: dict) -> list[dict]:
    """Ngày wash chỉ thành sự kiện ở một ô lưới độ nhạy (hoặc mất đi ở một ô), so với mặc định.

    Chạy lại pipeline wash trên đúng dữ liệu của scripts/run_wash_trading.py (tái dùng hàm đọc của nó)."""
    spec = importlib.util.spec_from_file_location("run_wash_trading", ROOT / "scripts" / "run_wash_trading.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from memecoin.indicators import wash_trading as wt
    mod.GROUP_C = group_c
    cfg = th_all
    sel = mod.load_selection(SPLITS)
    ohlcv, _ = mod.load_ohlcv(sel)
    swaps, _, ver, _ = mod.load_swaps(sel)
    PINNED.update({f"(run_wash_trading){k}": v for k, v in mod.PINNED.items()})

    def events_for(path: str | None, value: Any) -> set[tuple[str, str]]:
        c = wt.set_path(cfg, path, value) if path else cfg
        ev = wt.run_pipeline(ohlcv, swaps, ver, c["wash_trading"])["events"]
        ev = ev[ev["is_event"]] if len(ev) else ev
        return {(r.pool_address, ymd(r.day)) for r in ev.itertuples()}

    default = events_for(None, None)
    changed: dict[tuple[str, str], list[str]] = {}
    runs = [(k, v) for k, vals in cfg["sensitivity"].items() if k.startswith("wash_trading.") for v in vals]
    runs.append(("wash_trading.circular_volume.comparison", ">"))
    for path, value in runs:
        got = events_for(path, value)
        for key in got ^ default:
            tag = f"{path.removeprefix('wash_trading.')}={value} ({'thêm' if key in got else 'mất'})"
            changed.setdefault(key, []).append(tag)
    info = sel.drop_duplicates("pool_address").set_index("pool_address")
    out = []
    for (pool, day), tags in sorted(changed.items()):
        r = info.loc[pool]
        row = {"chain": r["chain"], "group": r["selected_group"], "token_address": r["token_address"],
               "pool_address": pool, "split": r["split"]}
        mk = wash_makers(r["chain"], pool, group_c, day, cfg["wash_trading"])
        inside = (pool, day) in default
        neutral = f"Ngày {day}; maker lớn nhất: {fmt_makers(mk['top'])}"
        out.append(case("near_threshold", row, "wash_trading", "wash_sensitivity_only", day,
                        ("Là sự kiện ở ngưỡng mặc định nhưng mất ở: " if inside else "Không phải sự kiện ở mặc định, thành sự kiện ở: ")
                        + "; ".join(tags[:4]) + ". " + neutral, neutral, mk["txs"]))
    return out


def lpi_cases(group_c: bool) -> list[dict]:
    """LPI: ngày qua sàng lọc pha 1. Chưa có ngày nào xác nhận (nếu có thì strong_positive)."""
    ev = read(IND / ("group_c" if group_c else "") / "lpi" / "events.csv")
    out = []
    for r in (ev[ev["split"].isin(SPLITS)].to_dict("records") if len(ev) else []):
        r["group"] = r["group"]
        d0, d1 = day_span(r["day"])
        txs = pick_txs(r["chain"], r["pool_address"], group_c, d0, d1)
        facts = f"Ngày {ymd(r['day'])}: giá {r['return_pct']:+.0f}%, volume {r['volume_change_pct']:+.0f}% so với hôm trước, volume ${r['volume_usd']:,.0f}"
        if r["verifiable"]:
            facts += f"; buy ratio {r['buy_ratio']:.2f}, {int(r['unique_traders'])} trader, {int(r['n_swaps'])} swap"
        if r["confirmed"]:
            st, et, ev_txt = "strong_positive", "lpi_event", "LPI xác nhận (pha 1 và pha 2). " + facts
        elif r["verifiable"]:
            st, et, ev_txt = "phase2_rejected", "lpi_phase1_flag_phase2_rejected", "Qua sàng lọc pha 1, pha 2 (buy ≥ 90% và ≤ 10 trader) bác. " + facts
        else:
            st, et = "near_threshold", "lpi_phase1_flag_unverifiable"
            ev_txt = f"Qua sàng lọc pha 1; chưa xác minh pha 2 ({r['unverifiable_reason']}). " + facts
        out.append(case(st, r, "lpi", et, r["day"], ev_txt, facts, txs))
    return out


def rug_cases() -> list[dict]:
    """Rug pull: gộp các dòng của cùng một pool thành một ca (ghi rõ số ngày sập)."""
    ev = read(IND / "rug_pull" / "events.csv")
    out = []
    for pool, g in ev[ev["split"].isin(SPLITS)].groupby("pool_address", sort=True):
        g = g.sort_values("day")
        conf = g[g["status"] == "confirmed"]
        r = (conf if len(conf) else g).iloc[0].to_dict()
        n = len(g)
        days = ", ".join(ymd(d) for d in g["day"])
        later = ("volume các ngày sau < 1% volume ngày sập" if len(conf)
                 else f"chưa xác nhận ({r['status']}, thiếu {r['missing_days']} ngày nến sau)")
        facts = f"Ngày {ymd(r['day'])}: giá {r['return_pct']:.2f}% trong ngày, volume ngày ${r['drop_volume']:,.2f}"
        ev_txt = facts + f"; {later}" + (f"; có {n} ngày sập của pool này: {days}" if n > 1 else "")
        note = "Rug theo rule trên OHLCV chỉ là kết cục, cần xem LP/creator."
        if r["drop_volume"] < 10:
            note += " Volume ngày sập < $10: pool gần như đã chết trước ngày này."
        out.append(case("strong_positive" if len(conf) else "near_threshold", r, "rug_pull",
                        "rug_confirmed" if len(conf) else "rug_unconfirmed", r["day"], ev_txt, facts,
                        [] if False else pick_txs(r["chain"], pool, False, *day_span(r["day"])), tool_note=note))
    return out


def pd_text(r: dict, pre: bool) -> tuple[str, str]:
    facts = (f"Từ {r['pump_start']:%Y-%m-%d %H:%M} UTC: giá +{r['pump_price_increase']:.0f}% trong {r['pump_duration_hours']:.0f}h, "
             f"rồi -{r['dump_price_decrease']:.0f}% trong {r['dump_duration_hours']:.0f}h")
    ev = (f"{'Đợt kết thúc TRƯỚC cutoff. ' if pre else ''}pump +{r['pump_price_increase']:.0f}% trong {r['pump_duration_hours']:.0f}h "
          f"(RSI đỉnh {r['rsi_at_peak']:.0f}, volume +{r['volume_increase']:.0f}%), dump -{r['dump_price_decrease']:.0f}% "
          f"trong {r['dump_duration_hours']:.0f}h; volume sau dump = {r['volume_dropped_ratio']:.2f} lần pha pump"
          + ("; dữ liệu giờ có khoảng trống" if r["has_gaps"] else ""))
    return ev, facts


def pump_dump_cases() -> list[dict]:
    """Đợt pump & dump trong cửa sổ nhãn (sau cutoff). Hầu hết nằm ngoài cửa sổ swap đã thu nên ít có link tx."""
    ev = read(IND / "pump_dump" / "events.csv")
    out = []
    for r in ev[ev["split"].isin(SPLITS)].to_dict("records"):
        r["pump_start"] = pd.Timestamp(r["pump_start"])
        t1 = pd.Timestamp(r["dump_end"])
        ev_txt, facts = pd_text(r, False)
        txs = pick_txs(r["chain"], r["pool_address"], r["group"] == "C", r["pump_start"].floor("D"),
                       t1.floor("D") + pd.Timedelta(days=1))
        out.append(case("strong_positive", r, "pump_dump", "pump_dump_event", r["pump_start"], ev_txt, facts, txs,
                        tool_note="Pump & dump theo rule giờ; tăng/giảm giá chỉ là bối cảnh, cần bằng chứng ví/pool",
                        win=(r["pump_start"].floor("D"), t1.floor("D") + pd.Timedelta(days=1))))
    return out


def pump_dump_pre_cutoff_cases(rng: np.random.Generator, max_n: int, th_all: dict) -> list[dict]:
    """Đợt pump & dump nến giờ kết thúc TRƯỚC cutoff (vp_n_pump_dump_before > 0), tính lại bằng detector
    trên nến giờ <= hết ngày cutoff. Mỗi pool một đợt; ưu tiên pool có swap trong cửa sổ đợt để có link tx."""
    from memecoin.indicators.pump_dump import detect_pump_dumps
    ft = read(FEATURES, usecols=["chain", "token_address", "pool_address", "split", "group", "cutoff", "vp_n_pump_dump_before"])
    ft = ft[ft["split"].isin(SPLITS) & (ft["vp_n_pump_dump_before"] > 0)]
    if ft.empty:
        return []
    hr = read(HOURLY, usecols=["pool_address", "ts", "close", "volume_usd", "timeframe"])
    hr = hr[(hr["timeframe"] == "hour") & hr["pool_address"].isin(ft["pool_address"])]
    hr["ts"] = pd.to_datetime(hr["ts"], utc=True)
    cands = []
    for r in ft.to_dict("records"):
        _, end = day_span(r["cutoff"])
        h = hr[(hr["pool_address"] == r["pool_address"]) & (hr["ts"] < end)]
        ev = detect_pump_dumps(h, th_all["pump_and_dump"])
        if len(ev) != int(r["vp_n_pump_dump_before"]):
            raise RuntimeError(f"Đếm lại đợt pump & dump trước cutoff lệch features: {r['pool_address']}")
        best = None
        for e in ev.to_dict("records"):
            e["pump_start"] = pd.Timestamp(e["pump_start"])
            txs = pick_txs(r["chain"], r["pool_address"], r["group"] == "C", e["pump_start"].floor("D"),
                           pd.Timestamp(e["dump_end"]).floor("D") + pd.Timedelta(days=1))
            key = (len(txs) > 0, e["pump_price_increase"])
            if best is None or key > best[0]:
                best = (key, e, txs)
        _, e, txs = best
        ev_txt, facts = pd_text(e, True)
        cands.append((len(txs) > 0, rng.random(), case(
            "strong_positive", r, "pump_dump", "pump_dump_event_pre_cutoff", e["pump_start"], ev_txt, facts, txs,
            tool_note="Đợt trước cutoff, tính lại bằng detector trên nến giờ <= cutoff (khớp vp_n_pump_dump_before)",
            win=(e["pump_start"].floor("D"), pd.Timestamp(e["dump_end"]).floor("D") + pd.Timedelta(days=1)))))
    cands.sort(key=lambda x: (not x[0], x[1]))
    return [c for _, _, c in cands[:max_n]]


def clean_candidates() -> pd.DataFrame:
    """Token A/B (train + validation) 'sạch' theo định nghĩa ở docstring đầu file (điều kiện a và b)."""
    lt = read(IND / "lpi" / "tokens.csv")
    lt = lt[lt["split"].isin(SPLITS) & lt["group"].isin(["A", "B"])]
    wsum = read(IND / "wash_trading" / "summary_by_token.csv")[["pool_address", "flagged_days"]].rename(columns={"flagged_days": "wash_flags"})
    rug = read(IND / "rug_pull" / "tokens.csv")[["pool_address", "rug_events"]]
    pdk = read(IND / "pump_dump" / "tokens.csv")[["pool_address", "events", "detections_unmerged"]]
    ft = read(FEATURES, usecols=["pool_address", "vp_ret_total", "vp_n_pump_dump_before"])
    d = (lt.merge(wsum, on="pool_address", how="left").merge(rug, on="pool_address", how="left")
         .merge(pdk, on="pool_address", how="left").merge(ft, on="pool_address", how="left"))
    clean = ((d["n_flagged"].fillna(0) == 0) & (d["wash_flags"].fillna(0) == 0) & (d["rug_events"].fillna(0) == 0)
             & (d["events"].fillna(0) == 0) & (d["detections_unmerged"].fillna(0) == 0)
             & (d["vp_n_pump_dump_before"].fillna(1) == 0))  # thiếu feature: không coi là sạch
    d = d[clean].reset_index(drop=True)
    d["has_swaps"] = d["swaps_available"].astype(bool)
    return d


CLEAN_TXT = ("Không cờ: không ngày nến nào gắn cờ sàng lọc wash/LPI, không rug/pump & dump trong (cutoff, cutoff+30 ngày] "
             "theo indicator đã chạy, và không đợt pump & dump nến giờ nào kết thúc trước cutoff")


def clean_cases(exclude_pools: set[str]) -> list[dict]:
    """TẤT CẢ ứng viên 'sạch' (A/B, train + validation). Việc chọn số lượng làm ở select_cases.

    Ca mang stratum tạm `rise_low_risk` (tăng > 100% trước cutoff) hoặc `negative`; có thêm khoá `has_swaps`."""
    d = clean_candidates()
    d = d[~d["pool_address"].isin(exclude_pools)]  # điều kiện (c): pool không có ca indicator nào khác
    out = []
    for r in d.to_dict("records"):
        txs = pick_txs(r["chain"], r["pool_address"], False, *pre_cutoff_span(r["cutoff"]))
        ret = r["vp_ret_total"]
        chg = f"; giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên đến cutoff: {fmt_change(ret)}" if pd.notna(ret) else ""
        facts = f"Token đến cutoff {ymd(r['cutoff'])}{chg}"
        rise = bool(pd.notna(ret) and ret > 1)
        c = case("rise_low_risk" if rise else "negative", r, "none", "rise_no_flag" if rise else "no_flag", r["cutoff"],
                 f"{CLEAN_TXT} (cutoff {ymd(r['cutoff'])}){chg}", facts, txs, question="general_review",
                 tool_note="Link tx = 3 swap lớn nhất 7 ngày trước cutoff; kiểm tra có dấu hiệu bị bỏ sót không",
                 win=pre_cutoff_span(r["cutoff"]))
        c["has_swaps"] = bool(r["has_swaps"])
        out.append(c)
    return out


# ---------------------------------------------------------------- điểm model và ca bắt buộc
def load_model(a: argparse.Namespace) -> pd.DataFrame:
    """Điểm model theo pool: model_score, model_flag (A/B từ predictions, C từ group_c_scores) và cột is_flip.

    Chỉ giữ train + validation. Không có file thì bảng rỗng (các tầng theo model sẽ rỗng, in cảnh báo)."""
    parts = []
    for path, sc, fl, grp in ((a.predictions, a.score_col, a.flag_col, "ab"), (a.c_scores, a.c_score_col, a.c_flag_col, "c")):
        d = read(Path(path)) if path else pd.DataFrame()
        if d.empty:
            print(f"CẢNH BÁO: không đọc được {path}: bỏ các tầng theo model ({grp})", file=sys.stderr)
            continue
        for col in (sc, fl):
            if col not in d:
                sys.exit(f"{path} không có cột {col}")
        d = d[d["split"].isin(SPLITS)]
        parts.append(pd.DataFrame({"pool_address": d["pool_address"], "model_score": d[sc].astype(float),
                                   "model_flag": d[fl].astype(int), "model_src": grp}))
    m = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["pool_address", "model_score", "model_flag", "model_src"])
    flips = read(Path(a.flips)) if a.flips else pd.DataFrame()
    m["is_flip"] = m["pool_address"].isin(set(flips["pool_address"])) if len(flips) else False
    if len(flips):
        missing = set(flips["pool_address"]) - set(m["pool_address"])
        if missing:  # token đổi nhãn không có trong predictions: vẫn thêm vào để chọn
            m = pd.concat([m, pd.DataFrame({"pool_address": sorted(missing), "model_score": np.nan, "model_flag": np.nan,
                                            "model_src": "ab", "is_flip": True})], ignore_index=True)
    return m


def feature_rows() -> pd.DataFrame:
    """chain, token, pool, split, group, cutoff của mọi token A/B/C (train + validation) trong features.csv."""
    ft = read(FEATURES, usecols=["chain", "token_address", "pool_address", "split", "group", "cutoff", "vp_ret_total"])
    ft = ft[ft["split"].isin(SPLITS)].drop_duplicates("pool_address").copy()
    ft["cutoff"] = pd.to_datetime(ft["cutoff"], utc=True).dt.strftime("%Y-%m-%d")
    return ft


def mandatory_case(stratum: str, r: dict, event_type: str, question: str) -> dict:
    """Ca bắt buộc cho token chưa có ca indicator: xem lại chung (general_review) hoặc diễn biến sau cutoff."""
    txs = pick_txs(r["chain"], r["pool_address"], r["group"] == "C", *pre_cutoff_span(r["cutoff"]))
    facts = f"Token đến cutoff {ymd(r['cutoff'])}"
    if question == "silent_after_cutoff":
        facts += "; xem diễn biến 30 ngày sau cutoff"
    c = case(stratum, r, "none", event_type, r["cutoff"], f"Ca bắt buộc theo detector/nhãn ({stratum}); {facts}", facts, txs,
             question=question, tool_note="Link tx = 3 swap lớn nhất 7 ngày trước cutoff (nếu có)",
             win=pre_cutoff_span(r["cutoff"]))
    return c


TIER_RANK = {"strong_positive": 0, "phase2_rejected": 1, "near_threshold": 2}


# ---------------------------------------------------------------- chọn ca
def rr_order(df: pd.DataFrame, keys: list[str], rng: np.random.Generator) -> list[int]:
    """Thứ tự xoay vòng giữa các nhóm theo keys (đệ quy); trong nhóm cuối xáo ngẫu nhiên. Trả về nhãn index."""
    if df.empty:
        return []
    if not keys:
        return [df.index[i] for i in rng.permutation(len(df))]
    lists = [rr_order(g, keys[1:], rng) for _, g in sorted(df.groupby(keys[0], sort=True), key=lambda kv: str(kv[0]))]
    out: list[int] = []
    for i in range(max(len(x) for x in lists)):
        out += [x[i] for x in lists if i < len(x)]
    return out


def largest_remainder(sizes: dict, total: int, min_each: int = 0, mins: dict | None = None) -> dict:
    """Chia `total` cho các nhóm tỷ lệ theo size (phương pháp phần dư lớn nhất), mỗi nhóm tối thiểu min(min_each, size)."""
    keys = sorted(sizes)
    n = sum(sizes.values())
    total = min(total, n)
    alloc = {k: min((mins or {}).get(k, min_each), sizes[k]) for k in keys}
    while sum(alloc.values()) > total:  # quá nhiều nhóm: bỏ bớt nhóm nhỏ nhất
        k = min((k for k in keys if alloc[k] > 0), key=lambda k: (sizes[k], k))
        alloc[k] -= 1
    left = total - sum(alloc.values())
    quota = {k: sizes[k] * total / n for k in keys} if n else {}
    while left > 0:
        cand = [k for k in keys if alloc[k] < sizes[k]]
        if not cand:
            break
        k = max(cand, key=lambda k: (quota[k] - alloc[k], sizes[k], k))
        alloc[k] += 1
        left -= 1
    return alloc


def select_cases(cand: pd.DataFrame, model: pd.DataFrame, feats: pd.DataFrame, a: argparse.Namespace,
                 rng: np.random.Generator) -> pd.DataFrame:
    """Chọn đúng a.n_total ca (hoặc ít hơn nếu thiếu ứng viên) theo thứ tự ưu tiên ở docstring đầu file."""
    cand = cand.copy().reset_index(drop=True)
    cand["key"] = list(zip(cand["pool_address"], cand["indicator"]))
    cand = cand.merge(model[["pool_address", "model_score", "model_flag", "is_flip"]], on="pool_address", how="left")
    cand["is_flip"] = cand["is_flip"].fillna(False).astype(bool)
    info = feats.set_index("pool_address")
    taken: set[tuple[str, str]] = set()
    chosen: list[dict] = []

    def take(row: dict, stratum: str) -> None:
        row = dict(row)
        row["stratum"] = stratum
        chosen.append(row)
        taken.add((row["pool_address"], row["indicator"]))

    def best_indicator_case(pool: str) -> dict | None:
        g = cand[(cand["pool_address"] == pool) & (cand["indicator"] != "none") & ~cand["key"].isin(taken)]
        if g.empty:
            return None
        g = g.assign(_r=g["stratum"].map(TIER_RANK).fillna(9)).sort_values(["_r", "event_day", "event_type"])
        return g.iloc[0].to_dict()

    # 1) token C bị LR gắn cao: mỗi token một ca xem tổng thể (ca indicator của token C vẫn có thể được chọn ở bước 6)
    c_high = model[(model["model_src"] == "c") & (model["model_flag"] == 1)].sort_values(["model_score", "pool_address"], ascending=[False, True])
    for pool in c_high["pool_address"]:
        r = {**info.loc[pool].to_dict(), "pool_address": pool}
        take(mandatory_case("c_lr_high", r, "c_lr_high_review", "general_review"), "c_lr_high")
    # 2) token đổi nhãn biến thể im lặng >= 14 ngày: ca xem diễn biến sau cutoff
    for pool in model[model["is_flip"]].sort_values("pool_address")["pool_address"]:
        r = {**info.loc[pool].to_dict(), "pool_address": pool}
        take(mandatory_case("label_flip", r, "label_flip_review", "silent_after_cutoff"), "label_flip")
    n_mand = len(chosen)
    # 3) tăng mạnh nhưng không cờ: lấy hết ứng viên (tối đa n_rise)
    rise = cand[(cand["stratum"] == "rise_low_risk") & ~cand["key"].isin(taken)]
    rise = rise.loc[rr_order(rise, [], rng)].sort_values("has_swaps", ascending=False, kind="stable")
    for row in rise.head(a.n_rise).to_dict("records"):
        take(row, "rise_low_risk")
    # 4) LR cao nhưng không cờ; LR thấp nhưng có cờ (chỉ A/B)
    if len(model):
        noflag = cand[(cand["stratum"] == "negative") & (cand["model_flag"] == 1) & ~cand["key"].isin(taken)]
        for row in noflag.sort_values(["model_score", "pool_address"], ascending=[False, True]).head(a.n_lr_high_noflag).to_dict("records"):
            take(row, "lr_high_no_flag")
        low = cand[cand["stratum"].isin(["strong_positive", "near_threshold"]) & (cand["group"] != "C")
                   & (cand["model_flag"] == 0) & ~cand["key"].isin(taken)].copy()
        low = low.assign(_r=low["stratum"].map(TIER_RANK)).sort_values(["_r", "model_score", "pool_address"])
        picked = 0
        for ind_order in rr_order(low, ["indicator"], rng):
            if picked >= a.n_lr_low_flagged:
                break
            row = low.loc[ind_order].to_dict()
            if (row["pool_address"], row["indicator"]) in taken:
                continue
            take(row, "lr_low_flagged")
            picked += 1
    # 5) âm tính (có swap, LR không gắn cao nếu có điểm)
    neg = cand[(cand["stratum"] == "negative") & ~cand["key"].isin(taken) & (cand["has_swaps"] == True)]  # noqa: E712
    neg = neg[neg["model_flag"].fillna(0) == 0]
    for i in rr_order(neg, ["chain"], rng)[: a.n_negative]:
        take(neg.loc[i].to_dict(), "negative")
    # 6) phần còn lại: strong / phase2 / near theo trọng số
    rest = max(0, a.n_total - len(chosen))
    w = dict(zip(["strong_positive", "phase2_rejected", "near_threshold"], a.weights))
    pools = {t: cand[(cand["stratum"] == t) & ~cand["key"].isin(taken)] for t in w}
    want = largest_remainder({t: int(round(w[t] * 1000)) for t in w}, rest) if rest else {t: 0 for t in w}
    want = {t: min(want.get(t, 0), len(pools[t])) for t in w}
    spare = rest - sum(want.values())
    for t in sorted(w, key=lambda t: -w[t]):  # chia lại phần thiếu cho tầng còn ứng viên
        extra = min(spare, len(pools[t]) - want[t])
        want[t] += extra
        spare -= extra
    for t in w:
        g = pools[t]
        keys = ["event_type", "chain"] if t != "phase2_rejected" else ["indicator", "chain"]
        used = {c["pool_address"] for c in chosen}  # ưu tiên token chưa có ca nào; thiếu mới lấy token đã có
        order = rr_order(g[~g["pool_address"].isin(used)], keys, rng) + rr_order(g[g["pool_address"].isin(used)], keys, rng)
        got = 0
        for i in order:
            row = g.loc[i].to_dict()
            if got < want[t] and (row["pool_address"], row["indicator"]) not in taken:
                take(row, t)
                got += 1
    out = pd.DataFrame(chosen).drop(columns=["model_score", "model_flag", "is_flip", "key", "has_swaps"], errors="ignore")
    out = out.merge(model[["pool_address", "model_score", "model_flag"]].drop_duplicates("pool_address"),
                    on="pool_address", how="left")  # ca bắt buộc tạo sau bước merge đầu nên gắn điểm lại ở đây
    out.attrs["n_mandatory"] = n_mand
    return out


def assign_annotators(df: pd.DataFrame, n_both: int, rng: np.random.Generator, min_c_both: int = 5) -> pd.DataFrame:
    """Cột assigned_to ∈ {annotator1, annotator2, both} + relabel_annotator1/2 (20% ca của mỗi người, phân đều theo tầng).

    `both` gồm trước hết các ca QUAN TRỌNG: mọi ca wash_event, rug_confirmed và ít nhất `min_c_both` ca tầng c_lr_high
    (phân tích precision/false positive dựa vào chúng nên cần 2 người). Phần còn lại của n_both chọn phân tầng
    (mọi tầng có mặt, tỷ lệ theo cỡ tầng). Các ca còn lại chia đôi xen kẽ theo (tầng, chuỗi)."""
    df = df.copy().reset_index(drop=True)
    df["assigned_to"] = ""
    forced = set(df.index[df["event_type"].isin(["wash_event", "rug_confirmed"])])
    c_idx = list(df.index[(df["stratum"] == "c_lr_high") & ~df.index.isin(forced)])
    forced |= {c_idx[j] for j in rng.permutation(len(c_idx))[:min_c_both]}
    for i in forced:
        df.at[i, "assigned_to"] = "both"
    free = df[df["assigned_to"] == ""]
    need = max(0, n_both - len(forced))
    have = df[df["assigned_to"] == "both"].groupby("stratum").size().to_dict()
    sizes = free.groupby("stratum").size().to_dict()
    alloc = largest_remainder(sizes, min(need, len(free)), mins={st: (0 if have.get(st) else 1) for st in sizes})
    for st, k in alloc.items():
        idx = list(free.index[free["stratum"] == st])
        for i in [idx[j] for j in rng.permutation(len(idx))[:k]]:
            df.at[i, "assigned_to"] = "both"
    rest = df[df["assigned_to"] == ""].sort_values(["stratum", "chain", "sample_id"])
    start = int(rng.integers(0, 2))
    for pos, i in enumerate(rest.index):
        df.at[i, "assigned_to"] = "annotator1" if (pos + start) % 2 == 0 else "annotator2"
    for who in (1, 2):
        col = f"relabel_annotator{who}"
        df[col] = 0
        mine = df[df["assigned_to"].isin([f"annotator{who}", "both"])]
        k_total = int(round(0.2 * len(mine)))
        a_ = largest_remainder(mine.groupby("stratum").size().to_dict(), k_total, min_each=0)
        for st, k in a_.items():
            idx = list(mine.index[mine["stratum"] == st])
            for i in [idx[j] for j in rng.permutation(len(idx))[:k]]:
                df.at[i, col] = 1
    return df


# ---------------------------------------------------------------- tầng bổ sung (sau 65 ca lõi)
SUPPLEMENT_STRATA = ["c_lr_low_control", "lr_missed_crash", "lr_false_alarm"]
SUPPLEMENT_EVENT = {"c_lr_low_control": "c_lr_low_control_review", "lr_missed_crash": "lr_missed_crash_review",
                    "lr_false_alarm": "lr_false_alarm_review"}


def supplement_candidates(a: argparse.Namespace, feats: pd.DataFrame, taken_pools: set[str]) -> dict[str, pd.DataFrame]:
    """Ứng viên 3 tầng bổ sung (train + validation, chưa có trong mẫu lõi). Trả về {tầng: bảng có chain, pool_address, ...}.

    c_lr_low_control: nhóm C có cờ LR = 0 (group_c_scores.csv). lr_missed_crash / lr_false_alarm: A/B có nhãn kết cục
    và cờ LR (predictions.csv). Cột `label` là nhãn kết cục: chỉ dùng để CHỌN ca cho người gán (không ghi vào file mù)."""
    out: dict[str, pd.DataFrame] = {}
    cs = read(Path(a.c_scores)) if a.c_scores else pd.DataFrame()
    pr = read(Path(a.predictions)) if a.predictions else pd.DataFrame()
    if len(cs):
        cs = cs[cs["split"].isin(SPLITS) & (cs[a.c_flag_col].astype(int) == 0)]
        out["c_lr_low_control"] = cs[~cs["pool_address"].isin(taken_pools)].sort_values("pool_address").reset_index(drop=True)
    if len(pr):
        pr = pr[pr["split"].isin(SPLITS) & pr["group"].isin(["A", "B"]) & pr["label"].notna() & ~pr["pool_address"].isin(taken_pools)]
        out["lr_missed_crash"] = pr[(pr["label"] == 1) & (pr[a.flag_col].astype(int) == 0)].sort_values("pool_address").reset_index(drop=True)
        out["lr_false_alarm"] = pr[(pr["label"] == 0) & (pr[a.flag_col].astype(int) == 1)].sort_values("pool_address").reset_index(drop=True)
    return out


def pick_c_low(cand: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    """Chọn n token C điểm thấp, rải theo chuỗi (mỗi chuỗi tối thiểu 1 nếu còn, phần dư theo tỷ lệ), ngẫu nhiên trong chuỗi."""
    if cand.empty or n <= 0:
        return cand.head(0)
    sizes = cand.groupby("chain").size().to_dict()
    alloc = largest_remainder(sizes, n, min_each=1)
    picks = []
    for ch in sorted(alloc):
        g = cand[cand["chain"] == ch].reset_index(drop=True)
        picks.append(g.iloc[rng.permutation(len(g))[: alloc[ch]]])
    return pd.concat(picks, ignore_index=True)


def assign_supplement(strata: list[str], rng: np.random.Generator) -> list[str]:
    """Phân công cho các ca bổ sung (theo thứ tự `strata`): trả list `assigned_to`.

    Chung (both): một nửa số ca c_lr_low_control (làm tròn xuống) và một nửa số ca của mỗi tầng LR (làm tròn xuống);
    phần còn lại chia xen kẽ cho 2 người sao cho tổng ca riêng chênh nhau không quá 1 và mỗi tầng được chia đều."""
    res = [""] * len(strata)
    turn = int(rng.integers(0, 2))  # ai nhận ca riêng lẻ đầu tiên
    for st in sorted(set(strata)):
        idx = [i for i, s in enumerate(strata) if s == st]
        idx = [idx[j] for j in rng.permutation(len(idx))]
        for i in idx[: len(idx) // 2]:
            res[i] = "both"
        for i in idx[len(idx) // 2:]:
            res[i] = f"annotator{1 + turn}"
            turn = 1 - turn
    return res


def top_up_relabel(df: pd.DataFrame, new_idx: list, rng: np.random.Generator) -> pd.DataFrame:
    """Sau khi thêm ca bổ sung: nâng số ca gán lại của mỗi người lên round(0,2 * số ca của người đó) bằng cách thêm
    cờ ở các ca bổ sung của người đó (giữ nguyên cờ của ca lõi). Không bớt cờ nào."""
    df = df.copy()
    for who in (1, 2):
        col = f"relabel_annotator{who}"
        mine = df["assigned_to"].isin([f"annotator{who}", "both"])
        need = int(round(0.2 * mine.sum())) - int(df.loc[mine, col].sum())
        pool = [i for i in new_idx if mine[i] and df.at[i, col] == 0]
        for i in [pool[j] for j in rng.permutation(len(pool))[: max(need, 0)]]:
            df.at[i, col] = 1
    return df


def add_supplement(df: pd.DataFrame, model: pd.DataFrame, feats: pd.DataFrame, a: argparse.Namespace,
                   ret_map: pd.Series) -> tuple[pd.DataFrame, dict]:
    """Thêm các ca bổ sung vào mẫu lõi `df` (đã có assigned_to, relabel_*, sample_id). Dùng rng riêng nên không đổi gì của ca lõi."""
    rng = np.random.default_rng([a.seed, 73])
    taken = set(df["pool_address"])
    cand = supplement_candidates(a, feats, taken)
    info = feats.set_index("pool_address")
    chosen = {"c_lr_low_control": pick_c_low(cand.get("c_lr_low_control", pd.DataFrame()), a.n_c_low_control, rng),
              "lr_missed_crash": cand.get("lr_missed_crash", pd.DataFrame()),
              "lr_false_alarm": cand.get("lr_false_alarm", pd.DataFrame())}
    rows = []
    for st in SUPPLEMENT_STRATA:
        for pool in chosen[st].get("pool_address", []):
            r = {**info.loc[pool].to_dict(), "pool_address": pool}
            rows.append(mandatory_case(st, r, SUPPLEMENT_EVENT[st], "general_review"))
    new = pd.DataFrame(rows)
    stats = {"candidates": {st: int(len(cand.get(st, []))) for st in SUPPLEMENT_STRATA},
             "chosen": {st: int(len(chosen[st])) for st in SUPPLEMENT_STRATA}}
    if new.empty:
        return df, stats
    new = new.merge(model[["pool_address", "model_score", "model_flag"]].drop_duplicates("pool_address"),
                    on="pool_address", how="left")
    new = complete_rows(new, feats, ret_map, existing_ids=set(df["sample_id"]))
    new["assigned_to"] = assign_supplement(list(new["stratum"]), rng)
    for who in (1, 2):
        new[f"relabel_annotator{who}"] = 0
    new["dossier"] = "validation/dossiers/" + new["sample_id"] + ".md"
    new["model_score"] = new["model_score"].round(4)
    for c in set(df.columns) - set(new.columns):
        new[c] = ""
    out = pd.concat([df, new[df.columns]], ignore_index=True)
    out = top_up_relabel(out, list(range(len(df), len(out))), rng)
    return out, stats


def complete_rows(df: pd.DataFrame, feats: pd.DataFrame, ret_map: pd.Series, existing_ids: set[str] | None = None) -> pd.DataFrame:
    """Điền cutoff, cửa sổ mặc định, `facts` theo mẫu chung và chèn sample_id (băm ổn định) cho các ca mới tạo."""
    df = df.copy()
    df["cutoff"] = df["pool_address"].map(feats.set_index("pool_address")["cutoff"])
    if df["cutoff"].isna().any():
        raise RuntimeError("Thiếu cutoff trong features.csv cho: " + ", ".join(df.loc[df["cutoff"].isna(), "pool_address"]))
    for i in df.index[df["win_start"] == ""]:  # ca theo ngày sự kiện (wash/lpi/rug) chưa có cửa sổ: mặc định đúng ngày đó
        d0, d1 = day_span(df.at[i, "event_day"])
        df.at[i, "win_start"], df.at[i, "win_end"] = ymd(d0), ymd(d1)
    df["facts"] = [uniform_facts(r, ret_map.get(r["pool_address"])) for _, r in df.iterrows()]  # mẫu câu chung mọi tầng
    ids = df.apply(lambda r: "S" + hashlib.sha1("|".join(
        [r["chain"], r["pool_address"], r["indicator"], r["event_type"], r["event_day"]]).encode()).hexdigest()[:6], axis=1)
    if ids.duplicated().any() or (existing_ids and set(ids) & existing_ids):
        raise RuntimeError("sample_id trùng")
    df.insert(0, "sample_id", ids)
    return df


def lr_outcome_ids(a: argparse.Namespace, df: pd.DataFrame) -> dict[str, list[str]]:
    """sample_id của MỌI token A/B (train + validation) bỏ sót sụp giá (nhãn 1, LR không cao) hoặc báo nhầm (nhãn 0, LR cao)
    có trong mẫu, kể cả token nằm ở tầng khác. Chỉ cho người phân tích (sample_meta.json)."""
    pr = read(Path(a.predictions)) if a.predictions else pd.DataFrame()
    if pr.empty:
        return {}
    pr = pr[pr["split"].isin(SPLITS) & pr["group"].isin(["A", "B"]) & pr["label"].notna()]
    ids = lambda pools: sorted(df.loc[df["pool_address"].isin(pools), "sample_id"])  # noqa: E731
    return {"lr_missed_crash": ids(pr[(pr["label"] == 1) & (pr[a.flag_col].astype(int) == 0)]["pool_address"]),
            "lr_false_alarm": ids(pr[(pr["label"] == 0) & (pr[a.flag_col].astype(int) == 1)]["pool_address"])}


# ---------------------------------------------------------------- main
def cap_unverifiable(df: pd.DataFrame, rng: np.random.Generator, max_ab: int, max_c: int) -> pd.DataFrame:
    """Giữ ngẫu nhiên tối đa 1 ca/token cho ngày wash chưa xác minh, phân tầng theo nhóm (A/B giữ trước, riêng hạn mức với C)."""
    m = df["event_type"] == "wash_flagged_unverifiable"
    drop = []
    for is_c, cap in ((False, max_ab), (True, max_c)):
        g = df[m & ((df["group"] == "C") == is_c)]
        g = g.iloc[rng.permutation(len(g))].drop_duplicates("pool_address")  # 1 ca/token
        drop += list(set(df[m & ((df["group"] == "C") == is_c)].index) - set(g.head(cap).index))
    return df.drop(index=drop)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--n-total", type=int, default=65, help="số ca của mẫu (đề bài tối thiểu 60)")
    ap.add_argument("--n-both", type=int, default=25, help="số ca chung do cả 2 người gán độc lập (tính kappa)")
    ap.add_argument("--n-negative", type=int, default=10)
    ap.add_argument("--n-rise", type=int, default=12, help="trần tầng tăng mạnh nhưng không cờ (lấy hết ứng viên nếu ít hơn)")
    ap.add_argument("--n-lr-high-noflag", type=int, default=4, help="trần tầng LR cao nhưng không indicator nào gắn cờ")
    ap.add_argument("--n-lr-low-flagged", type=int, default=4, help="trần tầng LR không cao nhưng có ca indicator")
    ap.add_argument("--weights", type=float, nargs=3, default=[0.5, 0.2, 0.3], metavar=("STRONG", "PHASE2", "NEAR"),
                    help="chia phần ngân sách còn lại cho strong_positive / phase2_rejected / near_threshold")
    ap.add_argument("--max-pre-pd", type=int, default=12, help="số đợt pump & dump trước cutoff tối đa (mỗi pool một đợt)")
    ap.add_argument("--max-unverifiable-ab", type=int, default=6)
    ap.add_argument("--max-unverifiable-c", type=int, default=4)
    ap.add_argument("--predictions", default=str(ROOT / "data" / "processed" / "model" / "predictions.csv"))
    ap.add_argument("--score-col", default="lr_prob", help="cột điểm A/B (lr_prob: train là in-sample; lr_oof_prob chỉ có ở train)")
    ap.add_argument("--flag-col", default="lr_flag", help="cột cờ 'cao' A/B (0/1)")
    ap.add_argument("--c-scores", default=str(ROOT / "data" / "processed" / "model" / "group_c_scores.csv"))
    ap.add_argument("--c-score-col", default="lr_vptg_prob")
    ap.add_argument("--c-flag-col", default="lr_vptg_flag")
    ap.add_argument("--flips", default=str(ROOT / "data" / "processed" / "model" / "label_silent14_flips.csv"))
    ap.add_argument("--no-supplement", action="store_true", help="không thêm 3 tầng bổ sung (chỉ sinh 65 ca lõi)")
    ap.add_argument("--n-c-low-control", type=int, default=4, help="số ca token C có LR không gắn cao (đối chứng c_lr_high)")
    ap.add_argument("--skip-sensitivity", action="store_true", help="bỏ bước chạy lại lưới độ nhạy wash (nhanh hơn)")
    ap.add_argument("--out", default=str(ROOT / "validation" / "sample.csv"))
    ap.add_argument("--force", action="store_true", help="cho phép ghi đè file đã có (mất nhãn đã điền!)")
    a = ap.parse_args()
    out = Path(a.out)
    blind_outs = [out.with_name(f"blind_annotator{w}.csv") for w in (1, 2)]
    if any(f.exists() for f in [out, *blind_outs]) and not a.force:
        sys.exit(f"{out} hoặc blind_annotator*.csv đã có. Chạy lại sẽ mất nhãn đã điền; dùng --force nếu chắc chắn, hoặc --out file khác.")
    rng = np.random.default_rng(a.seed)
    cfg = yaml.safe_load((ROOT / "configs" / "thresholds.yaml").read_text())

    cases: list[dict] = []
    for gc in (False, True):
        cases += wash_cases(gc, cfg["wash_trading"]) + lpi_cases(gc)
        if not a.skip_sensitivity:
            cases += wash_sensitivity_only(gc, cfg)
    cases += rug_cases() + pump_dump_cases() + pump_dump_pre_cutoff_cases(rng, a.max_pre_pd, cfg)

    df = pd.DataFrame(cases)
    df = df.drop_duplicates(["pool_address", "indicator", "event_day", "event_type"])
    # ngày wash đã có dòng wash_event/flagged thì không thêm dòng sensitivity cho cùng pool-ngày
    key = df["pool_address"] + "|" + df["event_day"]
    wash_main = set(key[df["event_type"].isin(["wash_event", "wash_flagged_phase2_rejected", "wash_flagged_unverifiable"])])
    df = df[~((df["event_type"] == "wash_sensitivity_only") & key.isin(wash_main))]
    df = cap_unverifiable(df.reset_index(drop=True), rng, a.max_unverifiable_ab, a.max_unverifiable_c)
    df = pd.concat([df, pd.DataFrame(clean_cases(set(df["pool_address"])))], ignore_index=True)

    feats = feature_rows()
    model = load_model(a)
    df = select_cases(df, model, feats, a, rng)
    df["win_start"] = df["win_start"].fillna("")
    df["win_end"] = df["win_end"].fillna("")
    ret_map = feats.set_index("pool_address")["vp_ret_total"]
    # (c) pool 'sạch' không có ca nào khác trong mẫu
    clean_tiers = df["stratum"].isin(["rise_low_risk", "negative", "lr_high_no_flag"]) & (df["indicator"] == "none")
    others = set(df.loc[~clean_tiers, "pool_address"])
    if (clean_tiers & df["pool_address"].isin(others)).any():
        raise RuntimeError("Pool của tầng 'sạch' trùng với ca khác trong mẫu")
    df = complete_rows(df, feats, ret_map)
    order = {s: i for i, s in enumerate(STRATA_MANDATORY + ["lr_high_no_flag", "lr_low_flagged", "strong_positive",
                                                            "phase2_rejected", "near_threshold", "negative"])}
    order["c_lr_high"] = -1
    order.update({"c_lr_low_control": -0.5, "lr_missed_crash": 3.5, "lr_false_alarm": 3.6})
    df["_o"] = df["stratum"].map(order).fillna(99)
    df = df.sort_values(["_o", "indicator", "chain", "pool_address", "event_day"]).drop(columns="_o").reset_index(drop=True)
    df = assign_annotators(df, a.n_both, rng)
    for c in set(FULL_COLUMNS) - set(df.columns):
        df[c] = ""
    df["dossier"] = "validation/dossiers/" + df["sample_id"] + ".md"
    df["model_score"] = df["model_score"].round(4)
    n_core = len(df)
    sup_stats: dict = {}
    if not a.no_supplement:  # 3 tầng bổ sung: rng riêng, không đổi gì của ca lõi
        df, sup_stats = add_supplement(df, model, feats, a, ret_map)
        df["_o"] = df["stratum"].map(order).fillna(99)
        df = df.sort_values(["_o", "indicator", "chain", "pool_address", "event_day"]).drop(columns="_o").reset_index(drop=True)

    out.parent.mkdir(parents=True, exist_ok=True)
    df[FULL_COLUMNS].to_csv(out, index=False)
    for who, bo in zip((1, 2), blind_outs):
        mine = df[df["assigned_to"].isin([f"annotator{who}", "both"])].copy()
        mine.sort_values("sample_id")[blind_columns(who)].to_csv(bo, index=False)  # thứ tự băm: không lộ tầng
    alloc = pd.crosstab(df["stratum"], df["assigned_to"]).reindex(columns=["annotator1", "annotator2", "both"], fill_value=0)
    alloc["tổng"] = alloc.sum(axis=1)
    meta = {"created_at": datetime.now(timezone.utc).isoformat(), "seed": a.seed,
            "params": {k: getattr(a, k) for k in ("n_total", "n_both", "n_negative", "n_rise", "n_lr_high_noflag",
                                                  "n_lr_low_flagged", "weights", "max_pre_pd", "max_unverifiable_ab",
                                                  "max_unverifiable_c", "predictions", "score_col", "flag_col", "c_scores",
                                                  "c_score_col", "c_flag_col", "flips", "skip_sensitivity")},
            "splits": SPLITS, "n_cases": len(df), "n_core_cases": n_core, "supplement": sup_stats,
            "lr_outcome_sample_ids": lr_outcome_ids(a, df), "n_mandatory_model_cases": int(df.attrs.get("n_mandatory", 0)),
            "by_stratum": df["stratum"].value_counts().to_dict(),
            "allocation_stratum_x_assigned": json.loads(alloc.to_json(orient="index")),
            "by_assigned": df["assigned_to"].value_counts().to_dict(),
            "by_indicator_event": df.groupby(["indicator", "event_type"]).size().rename("n").reset_index().to_dict("records"),
            "by_group": df["group"].value_counts().to_dict(), "by_chain": df["chain"].value_counts().to_dict(),
            "n_tokens": int(df["pool_address"].nunique()),
            "relabel_count": {f"annotator{w}": int(df[f"relabel_annotator{w}"].sum()) for w in (1, 2)},
            "c_lr_high_tokens_in_sample": int(((df["stratum"] == "c_lr_high")).sum()),
            "c_lr_high_tokens_expected": int(((model["model_src"] == "c") & (model["model_flag"] == 1)).sum()) if len(model) else 0,
            "label_flip_tokens_in_sample": int((df["stratum"] == "label_flip").sum()),
            "files": {"full": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
                      "blind": [str(b.relative_to(ROOT)) if b.is_relative_to(ROOT) else str(b) for b in blind_outs]},
            "input_files": PINNED}
    (out.parent / "sample_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in meta.items() if k != "input_files"}, indent=2, ensure_ascii=False))
    print("\nPhân bổ tầng x người gán:\n" + alloc.to_string())


if __name__ == "__main__":
    main()
