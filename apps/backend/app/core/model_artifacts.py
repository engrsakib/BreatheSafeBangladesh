from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import os
import stat
from typing import Any

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd


class ArtifactValidationError(RuntimeError):
    pass


@dataclass(frozen=True)
class ArtifactStatus:
    model: str
    model_version: str
    target: str
    feature_count: int
    training_rows: int | None
    seed: int | None
    artifact_dir: str


class ArtifactLoader:
    required_files = (
        "lightgbm_model.txt",
        "scaler.pkl",
        "imputer.pkl",
        "feature_schema.json",
        "model_metadata.json",
    )

    def __init__(self, artifact_dir: str | Path):
        self.artifact_dir = self._resolve_directory(artifact_dir)
        self.model: lgb.Booster | None = None
        self.scaler: Any = None
        self.imputer: Any = None
        self.features: tuple[str, ...] = ()
        self.metadata: dict[str, Any] = {}
        self.status: ArtifactStatus | None = None

    @staticmethod
    def _resolve_directory(value: str | Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
        path = path.resolve()
        if not path.is_dir():
            raise ArtifactValidationError(f"Model artifact directory does not exist: {path}")
        return path

    def _file(self, name: str) -> Path:
        candidate = self.artifact_dir / name
        if candidate.is_symlink():
            raise ArtifactValidationError(f"Symbolic-link artifacts are not allowed: {candidate}")
        path = candidate.resolve()
        if path.parent != self.artifact_dir:
            raise ArtifactValidationError(f"Artifact path escapes the configured directory: {name}")
        if not path.is_file():
            raise ArtifactValidationError(f"Required model artifact is missing: {path}")
        if stat.S_ISLNK(path.stat().st_mode):
            raise ArtifactValidationError(f"Symbolic-link artifacts are not allowed: {path}")
        return path

    def load(self) -> ArtifactStatus:
        for name in self.required_files:
            self._file(name)

        try:
            self.metadata = json.loads(self._file("model_metadata.json").read_text(encoding="utf-8"))
            schema = json.loads(self._file("feature_schema.json").read_text(encoding="utf-8"))
            self.model = lgb.Booster(model_file=str(self._file("lightgbm_model.txt")))
            self.imputer = joblib.load(self._file("imputer.pkl"))
            self.scaler = joblib.load(self._file("scaler.pkl"))
        except Exception as exc:
            raise ArtifactValidationError(f"Could not load production model artifacts: {exc}") from exc

        self._validate_schema(schema)
        self._validate_transformers()
        self._validate_metadata()

        self.status = ArtifactStatus(
            model=str(self.metadata["model"]),
            model_version=str(self.metadata.get("model_version", "production")),
            target=str(self.metadata["target"]),
            feature_count=len(self.features),
            training_rows=self.metadata.get("training_rows"),
            seed=self.metadata.get("seed"),
            artifact_dir=str(self.artifact_dir),
        )
        return self.status

    def _validate_schema(self, schema: Any) -> None:
        if not isinstance(schema, list) or not schema or not all(isinstance(item, str) and item.strip() for item in schema):
            raise ArtifactValidationError("feature_schema.json must contain a non-empty list of feature names")
        if len(set(schema)) != len(schema):
            raise ArtifactValidationError("feature_schema.json contains duplicate feature names")
        if len(schema) != self.model.num_feature():
            raise ArtifactValidationError(f"Feature count mismatch: schema={len(schema)}, LightGBM={self.model.num_feature()}")
        model_features = tuple(self.model.feature_name())
        if model_features and model_features != tuple(schema):
            raise ArtifactValidationError("Feature order mismatch between feature_schema.json and LightGBM model")
        self.features = tuple(schema)

    def _validate_transformers(self) -> None:
        expected = len(self.features)
        for name, transformer in (("imputer", self.imputer), ("scaler", self.scaler)):
            actual = getattr(transformer, "n_features_in_", None)
            if actual != expected:
                raise ArtifactValidationError(f"Feature count mismatch: {name}={actual}, schema={expected}")
            transformer_features = getattr(transformer, "feature_names_in_", None)
            if transformer_features is not None and tuple(transformer_features) != self.features:
                raise ArtifactValidationError(f"Feature order mismatch: {name} and feature_schema.json")
        if not hasattr(self.imputer, "transform") or not hasattr(self.scaler, "transform"):
            raise ArtifactValidationError("Serialized preprocessing objects must expose transform()")

    def _validate_metadata(self) -> None:
        required = ("model", "target", "features")
        missing = [key for key in required if key not in self.metadata]
        if missing:
            raise ArtifactValidationError(f"model_metadata.json is missing: {', '.join(missing)}")
        if str(self.metadata["model"]).lower() != "lightgbm":
            raise ArtifactValidationError(f"Unsupported production model: {self.metadata['model']}")
        metadata_features = self.metadata["features"]
        if not isinstance(metadata_features, list) or not all(isinstance(item, str) for item in metadata_features):
            raise ArtifactValidationError("model_metadata.json features must be a list of strings")
        if metadata_features != list(self.features):
            raise ArtifactValidationError("Feature order mismatch between model_metadata.json and feature_schema.json")

        sample = pd.DataFrame(np.zeros((1, len(self.features))), columns=self.features)
        try:
            transformed = self.scaler.transform(self.imputer.transform(sample))
            prediction = self.model.predict(transformed)
        except Exception as exc:
            raise ArtifactValidationError(f"Artifact smoke prediction failed: {exc}") from exc
        if not np.isfinite(prediction).all():
            raise ArtifactValidationError("Artifact smoke prediction returned a non-finite value")

    def predict(self, frame):
        if self.model is None or self.status is None:
            raise ArtifactValidationError("Production model artifacts have not been loaded")
        if not isinstance(frame, pd.DataFrame):
            raise ArtifactValidationError("Prediction input must be a pandas DataFrame")
        if frame.columns.duplicated().any():
            raise ArtifactValidationError("Prediction input contains duplicate column names")
        missing = [feature for feature in self.features if feature not in frame.columns]
        if missing:
            raise ArtifactValidationError(f"Prediction input is missing required features: {missing}")
        aligned = frame.loc[:, self.features]
        transformed = self.scaler.transform(self.imputer.transform(aligned))
        prediction = self.model.predict(transformed)
        if len(prediction) != len(frame) or not np.isfinite(prediction).all():
            raise ArtifactValidationError("Prediction output is invalid")
        return prediction


def configured_artifact_dir() -> Path:
    value = os.getenv("MODEL_ARTIFACT_DIR")
    if value:
        path = Path(value).expanduser()
        return path if path.is_absolute() else Path.cwd() / path

    relative_artifact_dir = Path("results") / "breathesafe_outputs" / "production_model"
    for parent in (Path(__file__).resolve().parent, *Path(__file__).resolve().parents):
        candidate = parent / relative_artifact_dir
        if candidate.is_dir():
            return candidate
    return Path.cwd() / relative_artifact_dir
