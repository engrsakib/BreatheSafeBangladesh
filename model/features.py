from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


AQI_BINS = [-np.inf, 50, 100, 150, 200, 300, np.inf]
AQI_LABELS = ["Good", "Moderate", "Unhealthy for Sensitive Groups", "Unhealthy", "Very Unhealthy", "Hazardous"]


def make_aqi_category(values: pd.Series) -> pd.Series:
    return pd.cut(values, bins=AQI_BINS, labels=AQI_LABELS)


def _add_time_features(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame["hour"] = frame["timestamp"].dt.hour
    frame["day_of_week"] = frame["timestamp"].dt.dayofweek
    frame["month"] = frame["timestamp"].dt.month
    frame["hour_sin"] = np.sin(2 * np.pi * frame["hour"] / 24)
    frame["hour_cos"] = np.cos(2 * np.pi * frame["hour"] / 24)
    return frame


def build_hourly_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.sort_values(["city", "timestamp"]).reset_index(drop=True)
    result = _add_time_features(result)
    grouped = result.groupby("city", dropna=False)
    result["pm25_lag_1"] = grouped["pm25"].shift(1)
    result["pm25_lag_3"] = grouped["pm25"].shift(3)
    result["pm25_roll_6"] = grouped["pm25"].transform(lambda values: values.rolling(6).mean())
    result["target_pm25_next"] = grouped["pm25"].shift(-1)
    result["target_aqi_next"] = grouped["aqi"].shift(-1)
    result["target_category_next"] = make_aqi_category(result["target_aqi_next"])
    return result


def build_daily_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.sort_values(["station_name", "timestamp"]).reset_index(drop=True)
    grouped = result.groupby("station_name", dropna=False)
    result["target_pm25_next"] = grouped["pm25"].shift(-1)
    if "aqi_pm25" in result:
        result["target_aqi_next"] = grouped["aqi_pm25"].shift(-1)
        result["target_category_next"] = make_aqi_category(result["target_aqi_next"])
    else:
        result["target_aqi_next"] = np.nan
        result["target_category_next"] = np.nan
    return result


def chronological_split(
    frame: pd.DataFrame,
    time_column: str = "timestamp",
    train_ratio: float = 0.70,
    valid_ratio: float = 0.15,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not 0 < train_ratio < 1 or not 0 < valid_ratio < 1 or train_ratio + valid_ratio >= 1:
        raise ValueError("train_ratio and valid_ratio must leave a non-empty test split")
    ordered = frame.sort_values(time_column).reset_index(drop=True)
    train_cutoff = ordered[time_column].quantile(train_ratio)
    valid_cutoff = ordered[time_column].quantile(train_ratio + valid_ratio)
    train = ordered[ordered[time_column] < train_cutoff]
    valid = ordered[(ordered[time_column] >= train_cutoff) & (ordered[time_column] < valid_cutoff)]
    test = ordered[ordered[time_column] >= valid_cutoff]
    return train.copy(), valid.copy(), test.copy()


def numeric_feature_names(frame: pd.DataFrame, exclude: Iterable[str]) -> list[str]:
    excluded = set(exclude)
    return [column for column in frame.columns if column not in excluded and pd.api.types.is_numeric_dtype(frame[column])]


def make_sequences(
    frame: pd.DataFrame,
    feature_columns: list[str],
    target_column: str,
    lookback: int = 24,
    max_sequences: int = 300_000,
) -> tuple[np.ndarray, np.ndarray]:
    if lookback < 1 or max_sequences < 1:
        raise ValueError("lookback and max_sequences must be positive")
    sequences: list[np.ndarray] = []
    targets: list[float] = []
    groups = frame.sort_values(["city", "timestamp"]).groupby("city", dropna=True)
    for _, group in groups:
        if len(group) <= lookback:
            continue
        values = group[feature_columns].to_numpy(dtype=np.float32)
        target_values = group[target_column].to_numpy(dtype=np.float32)
        for index in range(lookback, len(group)):
            if np.isnan(target_values[index]):
                continue
            sequences.append(values[index - lookback:index])
            targets.append(float(target_values[index]))
            if len(sequences) >= max_sequences:
                return np.asarray(sequences, dtype=np.float32), np.asarray(targets, dtype=np.float32)
    return np.asarray(sequences, dtype=np.float32), np.asarray(targets, dtype=np.float32)
