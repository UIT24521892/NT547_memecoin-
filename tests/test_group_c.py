"""Test logic nhóm C: gán cutoff ngẫu nhiên và lọc tiêu chí (dữ liệu giả lập)."""
import random
from datetime import date, timedelta

import pytest

from memecoin.model.group_c import SETS, draw_cutoff, evaluate, set_days
from memecoin.model.sampling import split_of

SPLIT = {
    "data_start": "2026-05-26",
    "sets": {"train": {"cutoff_start": "2026-06-09", "cutoff_end": "2026-07-13"},
             "validation": {"cutoff_start": "2026-08-13", "cutoff_end": "2026-08-30"},
             "test": {"cutoff_start": "2026-09-30", "cutoff_end": "2026-10-23"}},
    "gaps": [["2026-07-14", "2026-08-12"], ["2026-08-31", "2026-09-29"]],
    "sampling": {"active_window_days": 7},
    "group_c": {"pool_created_before_data_start_days": 0, "min_candle_coverage": 0.95,
                "min_active_mean_volume_usd": 10000, "min_pool_liquidity_usd": 100000},
}


def candles(first: date, last: date, volume: float = 50000.0, skip: set[date] = frozenset()):
    out, day = [], first
    while day <= last:
        if day not in skip:
            out.append({"ts": f"{day.isoformat()}T00:00:00+00:00", "close": 1.0, "volume_usd": volume})
        day += timedelta(days=1)
    return out


def test_draw_cutoff_never_in_gap_and_reproducible():
    results = []
    for seed in range(200):
        name, day = draw_cutoff(random.Random(seed), {"train": 9, "validation": 5, "test": 6}, SPLIT)
        assert split_of(day, SPLIT) == name and name in SETS
        results.append((name, day))
    assert results == [draw_cutoff(random.Random(s), {"train": 9, "validation": 5, "test": 6}, SPLIT)
                       for s in range(200)]
    assert len({r[0] for r in results}) == 3


def test_draw_cutoff_respects_remaining_and_raises_when_empty():
    assert draw_cutoff(random.Random(1), {"train": 0, "validation": 0, "test": 3}, SPLIT)[0] == "test"
    with pytest.raises(ValueError):
        draw_cutoff(random.Random(1), {"train": 0}, SPLIT)
    assert len(set_days("validation", SPLIT)) == 18


POOL_OK = {"created": date(2026, 3, 1), "liquidity_usd": 500000.0}


def test_evaluate_passes_good_token():
    cutoff = date(2026, 7, 1)
    ok, reasons, stats = evaluate(candles(date(2026, 5, 26), date(2026, 8, 1)), cutoff, POOL_OK, SPLIT)
    assert ok and reasons == [] and stats["coverage"] == 1.0


@pytest.mark.parametrize("pool,cs,expected", [
    ({"created": date(2026, 6, 1), "liquidity_usd": 5e5}, None, "pool_too_new_or_unknown"),
    ({"created": date(2026, 3, 1), "liquidity_usd": 5e3}, None, "low_liquidity"),
    (POOL_OK, candles(date(2026, 5, 26), date(2026, 7, 1), skip={date(2026, 6, d) for d in range(1, 12)}), "candle_gap"),
    (POOL_OK, candles(date(2026, 5, 26), date(2026, 7, 1), volume=100.0), "inactive_at_cutoff"),
])
def test_evaluate_rejects(pool, cs, expected):
    cs = cs or candles(date(2026, 5, 26), date(2026, 7, 1))
    ok, reasons, _ = evaluate(cs, date(2026, 7, 1), pool, SPLIT)
    assert not ok and expected in reasons


def test_evaluate_ignores_candles_after_cutoff():
    # Nến sau cutoff (volume cao) không được cứu token đã chết tại cutoff.
    cs = candles(date(2026, 5, 26), date(2026, 6, 30), volume=1.0) + candles(date(2026, 7, 2), date(2026, 8, 1))
    ok, reasons, _ = evaluate(cs, date(2026, 7, 1), POOL_OK, SPLIT)
    assert not ok and "inactive_at_cutoff" in reasons
