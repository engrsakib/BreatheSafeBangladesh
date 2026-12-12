import numpy as np
import pandas as pd


def make_aqi_category(values: pd.Series) -> pd.Series:
    bins = [-np.inf, 50, 100, 150, 200, 300, np.inf]
    labels = ["Good", "Moderate", "Unhealthy for Sensitive Groups", "Unhealthy", "Very Unhealthy", "Hazardous"]
    return pd.cut(values, bins=bins, labels=labels)


def build_hourly_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy().sort_values(["city", "timestamp"]).reset_index(drop=True)
    result["hour"] = result["timestamp"].dt.hour
    result["day_of_week"] = result["timestamp"].dt.dayofweek
    result["month"] = result["timestamp"].dt.month
    result["hour_sin"] = np.sin(2 * np.pi * result["hour"] / 24)
    result["hour_cos"] = np.cos(2 * np.pi * result["hour"] / 24)
    grouped_pm25 = result.groupby("city", dropna=False)["pm25"]
    grouped_aqi = result.groupby("city", dropna=False)["aqi"]
    result["pm25_lag_1"] = grouped_pm25.shift(1)
    result["pm25_lag_3"] = grouped_pm25.shift(3)
    result["pm25_roll_6"] = grouped_pm25.rolling(6).mean().reset_index(level=0, drop=True)
    result["target_pm25_next"] = grouped_pm25.shift(-1)
    result["target_aqi_next"] = grouped_aqi.shift(-1)
    result["target_category_next"] = make_aqi_category(result["target_aqi_next"])
    return result


def build_daily_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy().sort_values(["station_name", "timestamp"]).reset_index(drop=True)
    grouped = result.groupby("station_name", dropna=False)
    result["target_pm25_next"] = grouped["pm25"].shift(-1)
    if "aqi_pm25" in result:
        result["target_aqi_next"] = grouped["aqi_pm25"].shift(-1)
        result["target_category_next"] = make_aqi_category(result["target_aqi_next"])
    else:
        result["target_aqi_next"] = np.nan
        result["target_category_next"] = np.nan
    return result


def chronological_split(frame: pd.DataFrame, time_column: str = "timestamp", train_ratio: float = .70, valid_ratio: float = .15):
    ordered = frame.sort_values(time_column).reset_index(drop=True)
    train_cutoff = ordered[time_column].quantile(train_ratio)
    valid_cutoff = ordered[time_column].quantile(train_ratio + valid_ratio)
    return (ordered[ordered[time_column] < train_cutoff].copy(), ordered[(ordered[time_column] >= train_cutoff) & (ordered[time_column] < valid_cutoff)].copy(), ordered[ordered[time_column] >= valid_cutoff].copy())


def numeric_feature_names(frame: pd.DataFrame, exclude: list[str]) -> list[str]:
    return [column for column in frame.columns if column not in exclude and pd.api.types.is_numeric_dtype(frame[column])]


def make_sequences(frame: pd.DataFrame, feature_columns: list[str], target_column: str, lookback: int = 24, max_sequences: int = 300_000):
    sequences, targets = [], []
    for _, group in frame.sort_values(["city", "timestamp"]).groupby("city", dropna=True):
        group = group.reset_index(drop=True)
        if len(group) <= lookback:
            continue
        values = group[feature_columns].to_numpy(dtype=np.float32)
        target = group[target_column].to_numpy(dtype=np.float32)
        for index in range(lookback, len(group)):
            if np.isnan(target[index]):
                continue
            sequences.append(values[index - lookback:index]); targets.append(target[index])
            if len(sequences) >= max_sequences:
                break
        if len(sequences) >= max_sequences:
            break
    return np.asarray(sequences, dtype=np.float32), np.asarray(targets, dtype=np.float32)
