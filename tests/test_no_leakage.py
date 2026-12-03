"""Kiểm tra rò rỉ tương lai cho feature wash trading (as-of cutoff).

Các feature khác thêm kiểm tra của mình vào file này khi được viết.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from memecoin.indicators import lpi, pump_dump as pdm, rugpull
from memecoin.indicators import wash_trading as wt
from test_wash_trading import TH, candles, days_df, swap

CUTOFF = "2026-06-03"


def build() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ohlcv = candles([("2026-06-01", 1.0, 100), ("2026-06-02", 1.0, 900),
                     ("2026-06-03", 1.0, 100), ("2026-06-04", 1.0, 900), ("2026-06-05", 1.0, 9000)])
    swaps = pd.DataFrame([
        swap("2026-06-02", "A", "buy", 10), swap("2026-06-02", "A", "sell", 10),
        swap("2026-06-03", "B", "buy", 1, hour=23),
        swap("2026-06-04", "A", "buy", 10), swap("2026-06-04", "A", "sell", 10),  # sau cutoff
    ])
    return ohlcv, swaps, days_df("2026-06-02", "2026-06-04")


def test_as_of_ignores_future_rows() -> None:
    o, s, v = build()
    f = wt.wash_features_as_of(o, s, v, "pool1", CUTOFF, TH)
    assert f["max_input_ts"] < wt.cutoff_end(CUTOFF)
    assert f["n_screened_days"] == 1 and f["n_wash_event_days"] == 1
    # bỏ hẳn dữ liệu tương lai thì feature phải y hệt
    past_o = o[pd.to_datetime(o["ts"]) < wt.cutoff_end(CUTOFF)]
    past_s = s[pd.to_datetime(s["block_time"]) < wt.cutoff_end(CUTOFF)]
    g = wt.wash_features_as_of(past_o, past_s, v, "pool1", CUTOFF, TH)
    assert f == g


def test_as_of_includes_last_second_of_cutoff_day() -> None:
    o, s, v = build()
    s2 = pd.concat([s, pd.DataFrame([swap("2026-06-03", "B", "sell", 1, hour=23)])])
    f = wt.wash_features_as_of(o, s2, v, "pool1", CUTOFF, TH)
    assert f["max_input_ts"].day == 3 and f["max_input_ts"].hour == 23


def test_assert_as_of_raises_on_future_row() -> None:
    o, s, _ = build()
    with pytest.raises(wt.LeakageError):
        wt.assert_as_of(s, "block_time", CUTOFF)
    wt.assert_as_of(wt.filter_as_of(s, "block_time", CUTOFF), "block_time", CUTOFF)


def test_filter_handles_epoch_seconds() -> None:
    df = pd.DataFrame({"block_time": [1780358400, 1780444800]})  # 2026-06-02, 2026-06-03 00:00 UTC
    assert len(wt.filter_as_of(df, "block_time", "2026-06-02")) == 1


def test_apply_cutoffs_per_pool() -> None:
    o, s, _ = build()
    s2 = pd.concat([s, s.assign(pool_address="pool2")])
    cut = pd.Series({"pool1": pd.Timestamp("2026-06-03", tz="UTC"), "pool2": pd.Timestamp("2026-06-02", tz="UTC")})
    out = wt.apply_cutoffs(s2, "block_time", cut)
    assert wt.to_utc_ts(out[out.pool_address == "pool1"]["block_time"]).max().day == 3
    assert wt.to_utc_ts(out[out.pool_address == "pool2"]["block_time"]).max().day == 2


# ---- đường nạp dữ liệu của script chạy thật (scripts/run_wash_trading.py)
def _runner(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "run_wash_trading", Path(__file__).resolve().parents[1] / "scripts" / "run_wash_trading.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "INTERIM", tmp_path / "interim")
    mod.PINNED.clear()
    return mod


def _fixture(mod, n_manifest: int) -> pd.DataFrame:
    """3 chuỗi, mỗi chuỗi 1 pool; nến và swap đều có dòng SAU cutoff 2026-06-03."""
    sel_rows = []
    for chain, pool in (("ethereum", "0xe"), ("base", "0xb"), ("solana", "SOLPOOL")):
        d = mod.INTERIM / "task2" / "screening" / chain
        d.mkdir(parents=True)
        sel_rows.append({"chain": chain, "pool_address": pool, "token_address": "t", "split": "train",
                         "selected_group": "B", "cutoff": CUTOFF})
        pd.DataFrame([sel_rows[-1]]).to_csv(d / "selected.csv", index=False)
        pd.DataFrame({"chain": chain, "pool_address": pool,
                      "ts": [f"2026-06-0{i}T00:00:00+00:00" for i in (1, 2, 3, 4, 5)],
                      "close": 1.0, "volume_usd": 1.0}).to_csv(d / "ohlcv_day.csv", index=False)
    sw = mod.INTERIM / "solana_swaps"
    sw.mkdir(parents=True)
    t = lambda day: int(pd.Timestamp(f"2026-06-{day}T12:00:00", tz="UTC").timestamp())
    pd.DataFrame({"pool_address": "SOLPOOL", "tx_hash": "h", "block_time": [t("02"), t("04")],
                  "trader": "A", "side": "buy", "amount_quote": 1.0}).to_csv(sw / "SOLPOOL.csv", index=False)
    pd.DataFrame([{"pool_address": "SOLPOOL", "window_start": t("01") - 43200,
                   "window_end_exclusive": t("06") - 43200, "swaps": n_manifest,
                   "swaps_partial": False, "covered_from": None}]).to_csv(sw / "manifest.csv", index=False)
    return pd.DataFrame(sel_rows).assign(cutoff=lambda x: pd.to_datetime(x["cutoff"], utc=True))


def test_runner_loading_path_drops_post_cutoff_rows(tmp_path, monkeypatch) -> None:
    mod = _runner(tmp_path, monkeypatch)
    sel = _fixture(mod, n_manifest=2)
    ohlcv, _ = mod.load_ohlcv(sel)
    assert wt.to_utc_ts(ohlcv["ts"]).max() < wt.cutoff_end(CUTOFF) and len(ohlcv) == 9
    swaps, cov, ver, _ = mod.load_swaps(sel)
    assert len(swaps) == 1 and wt.to_utc_ts(swaps["block_time"]).max() < wt.cutoff_end(CUTOFF)
    wt.assert_as_of(swaps, "block_time", CUTOFF)


def test_runner_skips_pool_when_swap_rows_disagree_with_manifest(tmp_path, monkeypatch) -> None:
    mod = _runner(tmp_path, monkeypatch)
    sel = _fixture(mod, n_manifest=5)
    swaps, cov, ver, _ = mod.load_swaps(sel)
    st = cov.set_index("pool_address")["status"]["SOLPOOL"]
    assert st.startswith("row_count_mismatch") and swaps.empty and ver.empty


# --- LPI (feature, <= cutoff) và hai nhãn kết cục (trong (cutoff, cutoff + H]); gộp từ test_no_leakage_outcomes 2026-11-30
LPI_TH = {"prev_volume_zero": "as_infinite", "return_pct_gt": 100, "volume_change_pct_le": 20, "low_volume_usd_lt": 1000}
RUG_TH = {"return_pct_lt": -99, "window_days": 3, "later_volume_max_ratio": 0.01,
          "volume_reference": "drop_day", "missing_candle_is_zero_volume": False}
PD_TH = {"rsi_min": 80, "rsi_period_hours": 6, "pump_min_return_pct": 50, "pump_max_duration_hours": 24,
         "pump_min_volume_increase_pct": 500, "dump_min_drop_pct": 30, "dump_search_hours": 48,
         "post_dump_volume_max_ratio": 0.5, "comparison": ">=", "lookback_basis": "time",
         "lookback_candles_artifact": 23, "merge_overlapping_events": True}
OUT_CUTOFF = pd.Timestamp("2026-07-10", tz="UTC")
OUT_H = 5


def daily(seed: int, n: int = 40) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 1.0 * np.exp(rng.normal(0, 1.2, n).cumsum())
    return pd.DataFrame({"ts": pd.date_range("2026-06-20", periods=n, freq="D", tz="UTC"),
                         "close": close, "volume_usd": rng.uniform(0, 3000, n)})


def corrupt_after(df: pd.DataFrame, limit: pd.Timestamp) -> pd.DataFrame:
    """Phá dữ liệu có ts >= limit (giá x1e6 và x1e-6 xen kẽ, volume cực lớn)."""
    out = df.copy()
    mask = pd.to_datetime(out["ts"], utc=True) >= limit
    out.loc[mask, "close"] = out.loc[mask, "close"].to_numpy() * np.where(np.arange(mask.sum()) % 2, 1e6, 1e-6)
    out.loc[mask, "volume_usd"] = 1e12
    return out


def test_lpi_asof_ignores_future_and_returns_only_past_days():
    for seed in range(20):
        df = daily(seed)
        base = lpi.lpi_asof(df, OUT_CUTOFF, LPI_TH)
        assert base.equals(lpi.lpi_asof(corrupt_after(df, OUT_CUTOFF + pd.Timedelta(days=1)), OUT_CUTOFF, LPI_TH))
        assert (base["day"] <= OUT_CUTOFF).all()


def test_rug_label_window_ignores_data_after_cutoff_plus_h():
    end = OUT_CUTOFF + pd.Timedelta(days=OUT_H)
    for seed in range(30):
        df = daily(seed)
        df.loc[df["ts"] == OUT_CUTOFF + pd.Timedelta(days=2), "close"] = 1e-9  # ép vài ca sập
        a = rugpull.rug_pull_in_window(df, OUT_CUTOFF, OUT_H, RUG_TH)
        b = rugpull.rug_pull_in_window(corrupt_after(df, end + pd.Timedelta(days=1)), OUT_CUTOFF, OUT_H, RUG_TH)
        assert a.equals(b)
        assert ((a["day"] > OUT_CUTOFF) & (a["day"] <= end)).all()


def hourly(seed: int, n: int = 24 * 12) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 1.0 * np.exp(rng.normal(0, 0.25, n).cumsum())
    return pd.DataFrame({"ts": pd.date_range("2026-07-05", periods=n, freq="h", tz="UTC"),
                         "close": close, "volume_usd": rng.uniform(0, 5000, n) * (1 + 20 * (rng.random(n) < 0.1))})


def test_pump_dump_label_window_ignores_future_and_stays_inside_window():
    start = OUT_CUTOFF + pd.Timedelta(days=1)
    end = OUT_CUTOFF + pd.Timedelta(days=OUT_H + 1)
    total = 0
    for seed in range(40):
        df = hourly(seed)
        a = pdm.pump_dump_in_window(df, OUT_CUTOFF, OUT_H, PD_TH)
        b = pdm.pump_dump_in_window(corrupt_after(df, end), OUT_CUTOFF, OUT_H, PD_TH)
        assert a.equals(b)
        assert (a["pump_start"] >= start).all() and (a["dump_end"] < end).all()
        total += len(a)
    assert total >= 0  # chỉ cần chạy hết; ca có sự kiện nằm ở test_pump_dump.py


def test_naive_and_aware_cutoff_give_same_windows():
    df, hdf = daily(1), hourly(1)
    naive = OUT_CUTOFF.tz_localize(None)
    assert lpi.lpi_asof(df, naive, LPI_TH).equals(lpi.lpi_asof(df, OUT_CUTOFF, LPI_TH))
    assert rugpull.rug_pull_in_window(df, naive, OUT_H, RUG_TH).equals(rugpull.rug_pull_in_window(df, OUT_CUTOFF, OUT_H, RUG_TH))
    assert pdm.pump_dump_in_window(hdf, naive, OUT_H, PD_TH).equals(pdm.pump_dump_in_window(hdf, OUT_CUTOFF, OUT_H, PD_TH))


# ------------------------------------------------------------ feature volume–price
def test_volume_price_features_ignore_rows_after_cutoff():
    """Thêm hoặc bóp méo nến sau cutoff không được đổi bất kỳ feature `vp_` nào."""
    from pathlib import Path

    import yaml

    from memecoin.features.volume_price import volume_price_features

    th = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "thresholds.yaml").read_text(encoding="utf-8"))
    rng = np.random.default_rng(7)
    cutoff = pd.Timestamp("2026-06-20", tz="UTC")
    for _ in range(10):
        days = pd.date_range("2026-06-05", "2026-07-10", freq="D", tz="UTC")
        day = pd.DataFrame({"ts": days, "close": rng.lognormal(0, 0.6, len(days)),
                            "volume_usd": rng.lognormal(7, 1.5, len(days))})
        hours = pd.date_range("2026-06-06", "2026-07-10", freq="h", tz="UTC")
        hour = pd.DataFrame({"ts": hours, "close": rng.lognormal(0, 0.3, len(hours)),
                             "volume_usd": rng.lognormal(4, 1.5, len(hours))})
        base = volume_price_features(day, hour, cutoff, th)
        past_day, past_hour = day[day["ts"] <= cutoff], hour[hour["ts"] < cutoff + pd.Timedelta(days=1)]
        bent_day = pd.concat([past_day, day[day["ts"] > cutoff].assign(close=1e9, volume_usd=1e12)])
        bent_hour = pd.concat([past_hour, hour[hour["ts"] >= cutoff + pd.Timedelta(days=1)].assign(close=1e9)])
        for other in (volume_price_features(past_day, past_hour, cutoff, th),
                      volume_price_features(bent_day, bent_hour, cutoff, th)):
            assert set(other) == set(base)
            for name, value in base.items():
                same = other[name] == value or (isinstance(value, float) and np.isnan(value) and np.isnan(other[name]))
                assert same, name
        assert base["max_input_ts"] < cutoff + pd.Timedelta(days=1)


# ------------------------------------------------------------ feature trading graph
def test_trading_graph_features_ignore_swaps_after_cutoff():
    """Swap sau cutoff (dù rất lớn) không được đổi feature `tg_`; `max_input_ts` nằm trong ngày cutoff."""
    from pathlib import Path

    import yaml

    from memecoin.features.trading_graph import trading_graph_features

    th = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "thresholds.yaml").read_text(encoding="utf-8"))
    rng = np.random.default_rng(11)
    cutoff = pd.Timestamp("2026-06-20", tz="UTC")
    end = cutoff + pd.Timedelta(days=1)
    for _ in range(10):
        n = 300
        times = pd.Timestamp("2026-06-10", tz="UTC") + pd.to_timedelta(rng.integers(0, 20 * 86400, n), unit="s")
        swaps = pd.DataFrame({"block_time": times, "trader": rng.choice(list("ABCDEFGH"), n),
                              "side": rng.choice(["buy", "sell"], n), "amount_quote": rng.lognormal(0, 1, n)})
        past = swaps[swaps["block_time"] < end]
        bent = pd.concat([past, swaps[swaps["block_time"] >= end].assign(amount_quote=1e12, trader="Z")])
        base = trading_graph_features(swaps, cutoff, th, window_complete=True, volume_usd_window=5000.0)
        for other in (trading_graph_features(past, cutoff, th, window_complete=True, volume_usd_window=5000.0),
                      trading_graph_features(bent, cutoff, th, window_complete=True, volume_usd_window=5000.0)):
            for name, value in base.items():
                same = other[name] == value or (isinstance(value, float) and np.isnan(value) and np.isnan(other[name]))
                assert same, name
        assert base["max_input_ts"] < end


# ------------------------------------------------- feature holder, creator, liquidity
def test_onchain_features_ignore_rows_after_cutoff_and_reject_late_snapshot():
    """Lệnh chuyển / sự kiện thanh khoản sau cutoff không đổi feature; snapshot chụp sau cutoff bị từ chối."""
    import test_features_creator as tc
    import test_features_holder as th_
    import test_features_liquidity as tl
    from memecoin.features.creator import creator_features
    from memecoin.features.holder import holder_features, holder_growth

    cutoff, end = tc.CUTOFF, wt.cutoff_end(tc.CUTOFF)
    late_move = pd.DataFrame([tc.move("2026-06-20T00:00:00+00:00", "0xcreator", "0xpool", 10**6)])
    base = creator_features(tc.HISTORY, tc.MOVES, tc.SNAP, cutoff, quality="exact")
    assert creator_features(tc.HISTORY, pd.concat([tc.MOVES, late_move]), tc.SNAP, cutoff, quality="exact") == base
    assert base["max_input_ts"] < end

    moves = tc.MOVES[["block_ts", "from_address", "to_address", "amount_raw"]]
    growth = holder_growth(moves, tc.SNAP, cutoff, th_.TH)
    assert holder_growth(pd.concat([moves, late_move]), tc.SNAP, cutoff, th_.TH) == growth

    late_event = pd.DataFrame([tl.event("2026-06-20T00:00:00+00:00", "sync", 1, 1), tl.event("2026-06-20T00:00:00+00:00", "burn", index=1)])
    liq = tl.features(tl.THIN)
    assert tl.features(pd.concat([tl.THIN, late_event])) == liq and liq["max_input_ts"] < end

    late_snapshot = th_.snapshot([("0xa", 10, "")], time="2026-06-11T00:00:00+00:00")
    with pytest.raises(wt.LeakageError):
        holder_features(late_snapshot, cutoff, th_.TH, quality="exact")


# ------------------------------------------------- holder snapshot Solana (dựng từ giao dịch của mint)
def test_solana_holder_replay_never_uses_transactions_after_cutoff():
    """Giao dịch có blockTime ≥ đầu ngày sau cutoff không đổi số dư dựng lại; đối chiếu không chọn giao dịch sau cutoff."""
    import test_solana_holders as tsh
    from memecoin.collect.solana_holders import HolderReplay, signatures_before

    cutoff = "2026-06-10"
    end = int(wt.cutoff_end(cutoff).timestamp())
    shifted = [dict(t, blockTime=end - 10_000 + t["blockTime"]) for t in tsh.history()]
    late = tsh.tx("late", end, ["CREATOR", "CREATOR_ATA", "POOL_VAULT"],
                  [tsh.bal(1, "CREATOR", 400), tsh.bal(2, "POOL", 100)], [tsh.bal(1, "CREATOR", 0), tsh.bal(2, "POOL", 500)])

    def run(txs):
        replay = HolderReplay(mint=tsh.MINT, cutoff_end=end)
        for t in txs:
            replay.add(t)
        return replay

    base, with_late = run(shifted), run(shifted + [late])
    assert with_late.last == base.last and with_late.supply == base.supply
    assert with_late.ignored_after_cutoff == 1 and with_late.max_block_time < end
    # Giây cuối của ngày cutoff vẫn được dùng.
    edge = tsh.tx("edge", end - 1, ["USER", "USER_ATA"], [tsh.bal(1, "USER", 150)], [tsh.bal(1, "USER", 140)])
    assert run(shifted + [edge]).last["USER_ATA"] == 140
    kept = signatures_before([{"signature": "late", "blockTime": end, "err": None},
                              {"signature": "ok", "blockTime": end - 1, "err": None}], end)
    assert [e["signature"] for e in kept] == ["ok"]


def test_solana_holder_check_raises_if_provider_returns_post_cutoff_transaction():
    import test_solana_holders as tsh
    from memecoin.collect.http import CollectionError

    page = [{"signature": f"f{i}", "blockTime": 5_000, "err": None} for i in range(1000)]
    late = tsh.tx("late", 2_000, ["POOL_VAULT"], [], [tsh.bal(0, "POOL", 1)])
    api, _ = tsh.api_with({"getSignaturesForAddress": [page], "getTransactionsForAddress": [{"data": [late]}]})
    with pytest.raises(CollectionError):
        api.balance_at("POOL_VAULT", tsh.MINT, tsh.CUTOFF_END, None, 0)


# ------------------------------------------------- ví mới (fresh address) và serial deployer
def test_fresh_wallet_and_serial_deployer_ignore_data_after_cutoff():
    """Lệnh chuyển, bản ghi hoạt động và token tạo sau cutoff không đổi feature; snapshot sau cutoff bị từ chối."""
    import test_features_creator as tc
    import test_features_fresh_wallet as tf
    from memecoin.collect.evm_wallets import summarize_creator
    from memecoin.features.creator import creator_deploy_features
    from memecoin.features.fresh_wallet import first_receipts, fresh_wallet_features

    cutoff, end = tf.CUTOFF, wt.cutoff_end(tf.CUTOFF)
    base = tf.feats()
    assert base["max_input_ts"] < end
    # lệnh chuyển sau cutoff (kể cả tới ví mới toanh) không đổi lần nhận đầu tiên
    late_moves = pd.concat([tf.MOVES, pd.DataFrame([tf.move("2026-06-12T00:00:00+00:00", "0xa"),
                                                    tf.move("2026-06-12T00:00:00+00:00", "0xnew")])])
    assert first_receipts(late_moves, cutoff) == tf.RECEIPTS
    # Blockscout trả bản ghi "đầu tiên" sau cutoff cho một ví: bị bỏ, feature y hệt
    odd = tf.ACTIVITY.copy()
    odd.loc[odd["address"] == "0xb", "first_activity_ts"] = tf.ts("2026-07-01T00:00:00+00:00")
    assert tf.feats(activity=odd) == base
    # contract tạo SAU cutoff vẫn là ví thường tại cutoff
    later = tf.ACTIVITY.copy()
    later.loc[later["address"] == "0xa", "contract_creation_ts"] = tf.ts("2026-06-20T00:00:00+00:00")
    assert tf.feats(activity=later) == base
    late_snapshot = tf.snapshot([("0xa", 10, "")], time="2026-06-11T00:00:00+00:00")
    with pytest.raises(wt.LeakageError):
        fresh_wallet_features(late_snapshot, tf.ACTIVITY, tf.RECEIPTS, cutoff, tf.TH, quality="exact")

    # serial deployer: thêm token tạo sau cutoff không đổi số đếm
    f = creator_deploy_features(tc.DEPLOY, tc.CUTOFF, tc.TH)
    more = dict(tc.DEPLOY, other_token_ts=tc.DEPLOY["other_token_ts"] + f";{int(wt.cutoff_end(tc.CUTOFF).timestamp())}")
    assert creator_deploy_features(more, tc.CUTOFF, tc.TH) == f
    assert f["max_input_ts"] < wt.cutoff_end(tc.CUTOFF)
    # bộ thu: giao dịch tạo contract từ đúng mốc hết ngày cutoff trở đi không được đếm
    e = int(wt.cutoff_end(tc.CUTOFF).timestamp())
    txs = [{"hash": "0x1", "timeStamp": str(e - 1), "to": "", "contractAddress": "0xold", "isError": "0"},
           {"hash": "0x2", "timeStamp": str(e), "to": "", "contractAddress": "0xnew", "isError": "0"}]
    s = summarize_creator(txs, [{"contractAddress": "0xold", "timeStamp": str(e - 1)},
                                {"contractAddress": "0xnew", "timeStamp": str(e)}], "0xself", "0x9", e)
    assert s["other_token_ts"] == [e - 1] and s["other_contract_ts"] == [e - 1]


def test_holder_features_solana_snapshot_after_cutoff_rejected_and_case_kept():
    """Snapshot Solana chụp sau cutoff bị từ chối; địa chỉ Solana phân biệt hoa thường (hai ví chỉ khác chữ hoa là hai ví)."""
    import test_features_holder as th_
    from memecoin.features.holder import holder_features

    cutoff = pd.Timestamp("2026-06-10", tz="UTC")
    late = th_.snapshot([("AbCd", 10, "")], time="2026-06-11T00:00:00+00:00")
    with pytest.raises(wt.LeakageError):
        holder_features(late, cutoff, th_.TH, quality="exact")
    ok = th_.snapshot([("AbCd", 10, ""), ("abcd", 10, "")], time="2026-06-10T23:59:59+00:00")
    assert holder_features(ok, cutoff, th_.TH, quality="exact")["hc_n_holders"] == 2


def test_model_features_and_flags_exclude_label_columns():
    """Bước mô hình: mọi feature/cờ phải có tiền tố nhóm hợp lệ và không phải cột nhãn (label*)."""
    from memecoin.collect.common import load_config
    cfg, cfg2 = load_config("thresholds.yaml")["risk_score"], load_config("thresholds.yaml")["risk_score_v2"]
    names = [c for cols in cfg["model_features"].values() for c in cols] + [f["feature"] for f in cfg["flags"]] \
        + [f["feature"] for f in cfg2["candidates"]]
    assert names and all(n.startswith(("vp_", "tg_", "hc_", "lq_", "cr_")) for n in names)
    assert not [n for n in names if n.startswith("label") or n in {"y", "target"}]
