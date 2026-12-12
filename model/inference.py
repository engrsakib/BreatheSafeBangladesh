import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
import lightgbm as lgb
import joblib


def clean_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


class LightGBMArtifact:
    def __init__(self, artifact_dir: Path):
        self.artifact_dir = artifact_dir
        self.model = lgb.Booster(model_file=str(artifact_dir / "lightgbm_model.txt"))
        self.imputer = joblib.load(artifact_dir / "imputer.pkl")
        self.scaler = joblib.load(artifact_dir / "scaler.pkl")
        self.features = json.loads((artifact_dir / "feature_schema.json").read_text(encoding="utf-8"))

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        aligned = frame.reindex(columns=self.features)
        values = self.scaler.transform(self.imputer.transform(aligned))
        return self.model.predict(values)


def load_cams_test_files(test_path: Path) -> pd.DataFrame:
    frames = []
    for file in test_path.rglob("*"):
        if not file.is_file(): continue
        if file.suffix.lower() == ".csv":
            frame = pd.read_csv(file); frame["source_file"] = file.name; frames.append(frame)
        elif file.suffix.lower() in {".xlsx", ".xls"}:
            for sheet_name in pd.ExcelFile(file).sheet_names:
                frame = pd.read_excel(file, sheet_name=sheet_name); frame["station_name"] = sheet_name.strip(); frame["source_file"] = file.name; frames.append(frame)
    if not frames: raise FileNotFoundError(f"No CSV or Excel file found in {test_path}")
    return pd.concat(frames, ignore_index=True)


ALIASES = {"pm25": ["pm25", "pm2_5"], "pm10": ["pm10"], "co": ["co"], "no2": ["no2"], "so2": ["so2"], "o3": ["o3"], "temperature": ["temperature", "temp"], "humidity": ["humidity", "rh"], "wind_speed": ["wind_speed", "ws"], "rainfall": ["rainfall", "rain"], "pressure": ["pressure", "bp"], "wind_dir": ["wind_dir", "wd"], "location_id": ["location_id", "location"], "latitude": ["latitude", "lat"], "longitude": ["longitude", "lon"]}


def build_cams_features(raw: pd.DataFrame, feature_names: list[str]) -> tuple[pd.DataFrame, dict[str, str]]:
    lookup = {clean_name(column): column for column in raw.columns}; features = pd.DataFrame(index=raw.index); mapping = {}
    for feature in feature_names:
        key = clean_name(feature); source = next((lookup[clean_name(candidate)] for candidate in [key, *ALIASES.get(key, [])] if clean_name(candidate) in lookup), None)
        features[feature] = pd.to_numeric(raw[source], errors="coerce") if source else np.nan
        if source: mapping[feature] = source
    date_column = next((column for column in raw.columns if clean_name(column) in {"date_time", "datetime", "timestamp"}), None)
    if date_column:
        timestamps = pd.to_datetime(raw[date_column], errors="coerce")
    elif "Date" in raw and "Time" in raw:
        timestamps = pd.to_datetime(raw["Date"].astype(str) + " " + raw["Time"].astype(str), errors="coerce")
    else:
        timestamps = pd.Series(pd.NaT, index=raw.index)
    if "hour" in features: features["hour"] = timestamps.dt.hour
    if "month" in features: features["month"] = timestamps.dt.month
    if "day_of_week" in features: features["day_of_week"] = timestamps.dt.dayofweek
    if "hour_sin" in features: features["hour_sin"] = np.sin(2 * np.pi * features["hour"].fillna(0) / 24)
    if "hour_cos" in features: features["hour_cos"] = np.cos(2 * np.pi * features["hour"].fillna(0) / 24)
    return features, mapping


def predict_cams(artifact_dir: Path, test_dir: Path, output_dir: Path) -> Path:
    raw = load_cams_test_files(test_dir); artifact = LightGBMArtifact(artifact_dir); features, mapping = build_cams_features(raw, artifact.features)
    output = raw.copy(); output["predicted_pm25_next"] = artifact.predict(features); output["prediction_model"] = "LightGBM"; output["prediction_status"] = "unseen_test"
    output_dir.mkdir(parents=True, exist_ok=True); csv_path = output_dir / "cams_unseen_predictions.csv"; output.to_csv(csv_path, index=False)
    (output_dir / "prediction_metadata.json").write_text(json.dumps({"model": "LightGBM", "status": "unseen_test", "source_files": sorted(raw.get("source_file", pd.Series(dtype=str)).dropna().unique().tolist()), "row_count": len(output), "features": artifact.features, "feature_mapping": mapping, "training_excluded": "CAMS-BD-test", "prediction_column": "predicted_pm25_next"}, indent=2, default=str), encoding="utf-8")
    return csv_path
