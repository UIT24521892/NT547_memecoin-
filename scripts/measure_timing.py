"""Mô tả khoảng cách tới lần giảm giá đầu tiên, chỉ đọc kết quả đã khóa.

Không huấn luyện, chấm lại mô hình, tạo nhãn hay ghi vào thư mục test.
Chạy từ gốc repo bằng .venv/bin/python scripts/measure_timing.py
"""

import hashlib
import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEST = DATA / "processed/test_run"
KEY = ["chain", "pool_address"]
DAY = pd.Timedelta(days=1)


def read_inputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chỉ dùng các token đã có nhãn, đồng thời kiểm tra nguồn nến và cấu hình."""
    if json.loads((TEST / "LOCK.json").read_text())["status"] != "completed":
        raise ValueError("Chưa có kết quả test hoàn tất.")
    frozen = json.loads((TEST / "results/run.json").read_text())["frozen_files"]
    for name, digest in frozen.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Tệp đã đổi từ lần chạy test: {name}")

    dev = pd.read_csv(DATA / "processed/model/predictions.csv")
    test = pd.read_csv(TEST / "results/predictions.csv")
    rows = pd.concat([dev, test], ignore_index=True)
    if rows.duplicated(KEY).any() or not rows["group"].isin(["A", "B"]).all():
        raise ValueError("Cần đúng một quan sát cho mỗi pool A/B.")
    rows["cutoff"] = pd.to_datetime(rows["cutoff"], utc=True)

    # Thứ tự giữ nến đợt 1 khi hai nguồn trùng ngày, giống TEST_PROTOCOL.
    paths = [DATA / f"interim/task2/screening/{c}/ohlcv_day.csv" for c in rows["chain"].unique()]
    paths.append(DATA / "interim/ohlcv_sample/round2/ohlcv.csv")
    daily = pd.concat([pd.read_csv(f, usecols=KEY + ["timeframe", "ts", "close"]) for f in paths])
    daily = daily.loc[daily.timeframe.eq("day")].copy()
    daily["ts"] = pd.to_datetime(daily["ts"], utc=True)
    return rows, daily.drop_duplicates(KEY + ["ts"], keep="first")


def observed_delays(rows: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    """Tìm ngày giá đóng vượt ngưỡng giảm cho các ca đã ghi nhận trong predictions."""
    horizon = yaml.safe_load((ROOT / "configs/split.yaml").read_text())["horizon_days"]
    drop = yaml.safe_load((ROOT / "configs/thresholds.yaml").read_text())["target"]["severe_crash_min_drop"]
    prices = rows[KEY + ["cutoff", "label_min_drop"]].merge(daily, on=KEY, validate="1:m")
    prices["day"] = (prices.ts - prices.cutoff) / DAY
    window = prices.loc[prices.day.between(1, horizon)]
    counts = window.groupby(KEY).size().rename("observed_days")
    base = prices.loc[prices.day.eq(0), KEY + ["close"]].rename(columns={"close": "anchor"})
    subset = window.loc[window.label_min_drop.le(-drop)].merge(base, on=KEY, validate="m:1")
    first = subset.loc[(subset.close / subset.anchor - 1).le(-drop)].groupby(KEY).day.min()
    result = rows.join(counts, on=KEY).join(first.rename("delay"), on=KEY)
    if result.observed_days.isna().any() or not result.delay.notna().eq(rows.label_min_drop.le(-drop)).all():
        raise ValueError("Không đối chiếu được cửa sổ với giá giảm đã lưu.")
    return result


def summarize() -> None:
    """Tách phần đã biết trước cutoff khỏi thời gian còn lại sau khi chấm điểm."""
    rows = observed_delays(*read_inputs())
    for period, folder in [("development", "indicators"), ("test", "indicators_test")]:
        cohort = rows.loc[rows.split.eq("test") == (period == "test")].copy()
        positive = cohort.delay.dropna()
        print(period, "n", len(cohort), "đủ 30 ngày", cohort.observed_days.eq(30).sum())
        print("Số ngày từ cutoff đến giảm giá", positive.describe().to_dict())
        print("Theo ngày", positive.value_counts().sort_index().to_dict())
        # Không trộn điểm trong mẫu trên train với dự đoán ngoài mẫu của test.
        for flag in (["lr_flag", "gb_flag", "naive_flag"] if period == "test" else []):
            delays = cohort.loc[cohort[flag].eq(1), "delay"].dropna()
            print(flag, "n dương", len(delays), "trung vị", delays.median())
        for name, file, condition in [
            ("wash_screen", "wash_trading/flagged_days", None),
            ("wash_event", "wash_trading/events", "is_event"),
            ("lpi_screen", "lpi/events", "flagged"),
            ("lpi_event", "lpi/events", "confirmed"),
        ]:
            days = pd.read_csv(DATA / f"interim/{folder}/{file}.csv")
            if condition:
                days = days.loc[days[condition].eq(True)]
            days = days.loc[days.split.isin(cohort.split.unique())].copy()
            days["day"] = pd.to_datetime(days.day, utc=True)
            if (days.day > pd.to_datetime(days.cutoff, utc=True)).any():
                raise ValueError("Có ngày chỉ báo sau cutoff.")
            first = days.groupby(KEY).day.min().rename("first")
            hit = cohort.join(first, on=KEY).dropna(subset=["first"])
            joint = hit.dropna(subset=["delay"])
            lead = (joint.cutoff - joint["first"]) / DAY + joint.delay
            print(name, "có cờ", len(hit), "cùng sụp", len(joint),
                  "trung vị từ tín hiệu", lead.median(), "từ cutoff", joint.delay.median())


if __name__ == "__main__":
    summarize()
