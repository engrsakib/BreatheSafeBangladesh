from pathlib import Path
import pandas as pd
from .artifacts import save_production_artifacts
from .config import PipelineConfig
from .data_loader import build_training_tables, load_training_frames
from .features import build_hourly_features, chronological_split, numeric_feature_names
from .preprocessing import TabularPreprocessor
from .reproducibility import seed_everything
from .training import train_lightgbm


HOURLY_EXCLUDE = ["timestamp", "date", "city", "station_name", "source_dataset", "sensor_type", "quality_flag", "aqi_category", "target_category_next", "target_pm25_next", "target_aqi_next"]


def train_production_model(config: PipelineConfig | None = None) -> Path:
    config = (config or PipelineConfig()).resolve(); config.ensure_output_dirs(); seed_everything(config.seeds)
    frames = load_training_frames(config); hourly_table, _ = build_training_tables(frames); hourly = build_hourly_features(hourly_table)
    ready = hourly.dropna(subset=["pm25", "target_pm25_next"]); train, valid, _ = chronological_split(ready)
    features = numeric_feature_names(train, HOURLY_EXCLUDE); preprocessor = TabularPreprocessor(features)
    X_train = preprocessor.fit_transform(train); X_valid = preprocessor.transform(valid)
    model = train_lightgbm(X_train, train["target_pm25_next"].to_numpy(), X_valid, valid["target_pm25_next"].to_numpy(), seed=84)
    output = config.output_root / "production_model"; save_production_artifacts(model, preprocessor, output, "target_pm25_next", 84, len(train))
    return output
