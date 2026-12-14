from __future__ import annotations

from pathlib import Path

import pandas as pd

from .artifacts import save_production_artifacts
from .config import PipelineConfig
from .data_loader import build_training_tables, load_training_frames
from .features import build_hourly_features, chronological_split, numeric_feature_names
from .preprocessing import TabularPreprocessor
from .reproducibility import seed_everything
from .training import train_lightgbm


HOURLY_TARGET = "target_pm25_next"
HOURLY_EXCLUDED_COLUMNS = {
    "timestamp",
    "date",
    "city",
    "station_name",
    "source_dataset",
    "sensor_type",
    "quality_flag",
    "aqi_category",
    "target_category_next",
    "target_pm25_next",
    "target_aqi_next",
}


def prepare_hourly_training_table(config: PipelineConfig) -> pd.DataFrame:
    frames = load_training_frames(config)
    hourly, _ = build_training_tables(frames)
    featured = build_hourly_features(hourly)
    return featured.dropna(subset=["pm25", HOURLY_TARGET]).reset_index(drop=True)


def split_hourly_data(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return chronological_split(frame)


def train_production_model(config: PipelineConfig | None = None) -> Path:
    settings = (config or PipelineConfig()).resolve()
    settings.ensure_output_dirs()
    seed_everything(settings.seeds)

    ready = prepare_hourly_training_table(settings)
    train, valid, _ = split_hourly_data(ready)
    feature_names = numeric_feature_names(train, list(HOURLY_EXCLUDED_COLUMNS))

    preprocessor = TabularPreprocessor(feature_names)
    train_values = preprocessor.fit_transform(train)
    valid_values = preprocessor.transform(valid)
    model = train_lightgbm(
        train_values,
        train[HOURLY_TARGET].to_numpy(),
        valid_values,
        valid[HOURLY_TARGET].to_numpy(),
        seed=84,
    )

    output_dir = settings.output_root / "production_model"
    save_production_artifacts(
        model=model,
        preprocessor=preprocessor,
        output_dir=output_dir,
        target=HOURLY_TARGET,
        seed=84,
        training_rows=len(train),
    )
    return output_dir
