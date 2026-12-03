"""Feature volume–price: ví dụ tính tay trên nến giả (chỉ dùng trong test)."""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest
import yaml

from memecoin.features.volume_price import (hourly_volatility, max_drawdown, price_as_of,
                                            volume_price_features)

TH = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs" / "thresholds.yaml").read_text(encoding="utf-8"))
CUTOFF = "2026-06-10"


def day_candles(rows: list[tuple[str, float, float]]) -> pd.DataFrame:
    return pd.DataFrame([{"ts": f"{day}T00:00:00+00:00", "close": close, "volume_usd": volume}
                         for day, close, volume in rows])


def hour_candles(start: str, closes: list[float], volume: float = 100.0) -> pd.DataFrame:
    first = pd.Timestamp(start, tz="UTC")
    return pd.DataFrame([{"ts": (first + pd.Timedelta(hours=i)).isoformat(), "close": close, "volume_usd": volume}
                         for i, close in enumerate(closes)])


DAILY = day_candles([
    ("2026-06-03", 1.0, 1000), ("2026-06-04", 2.0, 2000), ("2026-06-05", 4.0, 1000),
    # 06-06 không có nến (không giao dịch)
    ("2026-06-07", 1.0, 500), ("2026-06-08", 1.0, 4000), ("2026-06-09", 2.0, 1000), ("2026-06-10", 3.0, 3000),
    ("2026-06-11", 300.0, 9e9),  # sau cutoff: không được ảnh hưởng kết quả
])
HOURLY = hour_candles("2026-06-09T00:00:00", [1.0 + 0.01 * (i % 5) for i in range(48)])


def test_giá_và_return_tính_tay() -> None:
    f = volume_price_features(DAILY, HOURLY, CUTOFF, TH)
    assert f["vp_available"] == 1
    assert f["vp_ret_total"] == pytest.approx(3.0 / 1.0 - 1)      # so với nến đầu tiên
    assert f["vp_ret_1d"] == pytest.approx(3.0 / 2.0 - 1)
    assert f["vp_ret_3d"] == pytest.approx(3.0 / 1.0 - 1)         # 3 ngày trước là 06-07, giá 1,0
    assert volume_price_features(DAILY, HOURLY, CUTOFF, TH, first_close=0.5)["vp_ret_total"] == pytest.approx(5.0)


def test_ngày_thiếu_nến_giữ_giá_cũ_và_volume_0() -> None:
    daily = volume_price_features(DAILY, HOURLY, "2026-06-06", TH)
    assert daily["vp_ret_1d"] == pytest.approx(0.0)               # giá 06-06 = giá đóng cửa 06-05
    assert daily["vp_missing_day_share"] == pytest.approx(1 / 4)  # 03,04,05 có nến; 06 thiếu
    f = volume_price_features(DAILY, HOURLY, CUTOFF, TH)
    # cửa sổ 04..10: 2000+1000+0+500+4000+1000+3000 = 11.500 → trung bình /7
    assert f["vp_log_volume_7d"] == pytest.approx(math.log1p(11500 / 7))
    assert f["vp_missing_day_share"] == pytest.approx(1 / 8)


def test_volume_change_và_drawdown() -> None:
    f = volume_price_features(DAILY, HOURLY, CUTOFF, TH)
    assert f["vp_volume_change_max"] == pytest.approx(4000 / 500 - 1)   # 07 → 08; cặp 05 → 07 không liền ngày
    assert f["vp_max_drawdown"] == pytest.approx(1 - 1.0 / 4.0)         # đỉnh 4 rồi về 1
    assert max_drawdown(pd.Series([1.0, 2.0, 3.0])) == 0.0              # ca âm tính: giá chỉ tăng


def test_amihud_tính_tay() -> None:
    f = volume_price_features(DAILY, HOURLY, CUTOFF, TH)
    # cặp liền ngày trong cửa sổ 04..10: 04 (|1|/2000), 05 (|1|/1000), 08 (0/4000), 09 (1/1000), 10 (0,5/3000)
    expected = (1 / 2000 + 1 / 1000 + 0 + 1 / 1000 + 0.5 / 3000) / 5
    assert f["vp_amihud_7d"] == pytest.approx(expected)


def test_bộ_lọc_wash_dương_tính_và_âm_tính() -> None:
    wash = day_candles([("2026-06-08", 1.0, 100), ("2026-06-09", 1.01, 700), ("2026-06-10", 1.0, 700)])
    assert volume_price_features(wash, HOURLY, CUTOFF, TH)["vp_n_wash_screen_days"] == 1   # volume +600%, giá +1%
    calm = day_candles([("2026-06-08", 1.0, 100), ("2026-06-09", 1.01, 150), ("2026-06-10", 1.0, 160)])
    assert volume_price_features(calm, HOURLY, CUTOFF, TH)["vp_n_wash_screen_days"] == 0


def test_bộ_lọc_lpi_dương_tính_và_âm_tính() -> None:
    lpi = day_candles([("2026-06-09", 1.0, 500), ("2026-06-10", 2.5, 550)])       # giá +150%, volume +10%
    assert volume_price_features(lpi, HOURLY, CUTOFF, TH)["vp_n_lpi_screen_days"] == 1
    real = day_candles([("2026-06-09", 1.0, 5000), ("2026-06-10", 2.5, 50000)])   # giá tăng kèm volume ×10
    assert volume_price_features(real, HOURLY, CUTOFF, TH)["vp_n_lpi_screen_days"] == 0


def test_độ_biến_động_theo_giờ() -> None:
    flat = hour_candles("2026-06-08T00:00:00", [1.0] * 60)
    start = pd.Timestamp("2026-06-04", tz="UTC")
    assert hourly_volatility(flat.assign(ts=pd.to_datetime(flat["ts"], utc=True)), start, 24) == pytest.approx(0.0)
    few = hour_candles("2026-06-10T00:00:00", [1.0, 2.0, 1.0])
    assert math.isnan(volume_price_features(DAILY, few, CUTOFF, TH)["vp_volatility_1h_7d"])   # quá ít nến
    assert volume_price_features(DAILY, HOURLY, CUTOFF, TH)["vp_volatility_1h_7d"] > 0


def test_rsi_tăng_liên_tục_là_100_và_thiếu_nến_là_nan() -> None:
    rising = hour_candles("2026-06-10T00:00:00", [1.0 + 0.1 * i for i in range(12)])
    assert volume_price_features(DAILY, rising, CUTOFF, TH)["vp_rsi_at_cutoff"] == pytest.approx(100.0)
    short = hour_candles("2026-06-10T00:00:00", [1.0, 1.1])
    assert math.isnan(volume_price_features(DAILY, short, CUTOFF, TH)["vp_rsi_at_cutoff"])


def test_không_có_nến_thì_để_trống_không_điền_0() -> None:
    empty = DAILY.iloc[0:0]
    f = volume_price_features(empty, HOURLY.iloc[0:0], CUTOFF, TH)
    assert f["vp_available"] == 0 and f["max_input_ts"] is None
    for name in ("vp_ret_total", "vp_ret_1d", "vp_log_volume_7d", "vp_max_drawdown", "vp_missing_day_share"):
        assert math.isnan(f[name]), name


def test_price_as_of() -> None:
    daily = DAILY.assign(ts=pd.to_datetime(DAILY["ts"], utc=True))
    assert price_as_of(daily, pd.Timestamp("2026-06-06", tz="UTC")) == 4.0
    assert math.isnan(price_as_of(daily, pd.Timestamp("2026-06-01", tz="UTC")))
