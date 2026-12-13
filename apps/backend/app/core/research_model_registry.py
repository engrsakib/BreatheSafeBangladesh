from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import json
import os
from typing import Any

import joblib
import numpy as np

from app.core.sequence_models import (
    GRUModelLoader,
    LSTMModelLoader,
    TCNModelLoader,
    SequenceModelValidationError,
)


class ResearchModelError(RuntimeError):
    """A research artifact failed validation or cannot be loaded."""


@dataclass
class ResearchModelStatus:
    name: str
    kind: str
    status: str
    artifact: str | None = None
    version: str | None = None
    seed: int | None = None
    feature_count: int | None = None
    sequence_length: int | None = None
    metrics: dict[str, float] | None = None
    error: str | None = None


FEATURE_SCHEMA = (
    "location_id", "latitude", "longitude", "pm25", "pm10", "co", "no2", "so2", "o3", "aqi",
    "temperature", "humidity", "wind_speed", "rainfall", "pressure", "hour", "day_of_week", "month",
    "hour_sin", "hour_cos", "pm25_lag_1", "pm25_lag_3", "pm25_roll_6",
)


class ResearchModelRegistry:
    """Explicit registry for non-production models.

    A failed model is reported as unavailable. It is never replaced by another
    model, because doing so would make the prediction provenance incorrect.
    """

    def __init__(self, root: str | Path | None = None, production_dir: str | Path | None = None):
        self.root = Path(root or os.getenv("RESEARCH_MODEL_DIR", "results/breathesafe_outputs")).expanduser().resolve()
        self.production_dir = Path(production_dir or os.getenv("MODEL_ARTIFACT_DIR", "results/breathesafe_outputs/production_model")).expanduser().resolve()
        self._models: dict[str, Any] = {}
        self._statuses: dict[str, ResearchModelStatus] = {}

    def load_all(self) -> list[ResearchModelStatus]:
        self._models.clear()
        self._statuses = {
            "random_forest": self._load_random_forest(),
            "gru": self._load_sequence("gru"),
            "lstm": self._load_sequence("lstm"),
            "tcn": self._load_sequence("tcn"),
        }
        return self.statuses()

    def statuses(self) -> list[ResearchModelStatus]:
        return [self._statuses[name] for name in ("random_forest", "gru", "lstm", "tcn")]

    def get(self, name: str) -> ResearchModelStatus:
        key = name.strip().lower()
        if key not in self._statuses:
            raise ResearchModelError(f"Unknown research model: {name}")
        return self._statuses[key]

    def _base_status(self, name: str, kind: str, artifact: Path | None, seed: int | None = 42) -> ResearchModelStatus:
        return ResearchModelStatus(name=name, kind=kind, status="unavailable", artifact=str(artifact) if artifact else None, seed=seed)

    def _load_random_forest(self) -> ResearchModelStatus:
        artifact_dir = self.root / "all_models" / "random_forest" / "seed_42"
        status = self._base_status("random_forest", "classical", artifact_dir / "model.pkl")
        try:
            model = joblib.load(self._required(artifact_dir / "model.pkl"))
            schema = json.loads(self._required(artifact_dir / "feature_schema.json").read_text(encoding="utf-8"))
            metrics = json.loads(self._required(artifact_dir / "metrics.json").read_text(encoding="utf-8"))
            self._validate_schema(schema, getattr(model, "n_features_in_", None))
            sample = np.zeros((1, len(FEATURE_SCHEMA)), dtype=np.float32)
            output = model.predict(sample)
            self._validate_output(output)
            self._models["random_forest"] = model
            status.status = "ready"
            status.feature_count = len(FEATURE_SCHEMA)
            status.version = "seed_42"
            status.metrics = self._metrics(metrics)
        except Exception as exc:
            status.error = str(exc)
        return status

    def _load_sequence(self, name: str) -> ResearchModelStatus:
        artifact = self.root / "model_artifacts" / f"{name}_seed_42.pt"
        status = self._base_status(name, "sequence", artifact)
        try:
            loader_type = {"gru": GRUModelLoader, "lstm": LSTMModelLoader, "tcn": TCNModelLoader}[name]
            loader = loader_type(artifact, self.production_dir, sequence_length=24)
            loaded = loader.load()
            self._models[name] = loader
            status.status = "ready"
            status.feature_count = loaded.input_size
            status.sequence_length = loaded.sequence_length
            status.version = "seed_42"
        except (Exception, SequenceModelValidationError) as exc:
            status.error = str(exc)
        return status

    @staticmethod
    def _required(path: Path) -> Path:
        if not path.is_file() or path.is_symlink():
            raise ResearchModelError(f"required artifact is missing or unsafe: {path}")
        return path

    @staticmethod
    def _validate_schema(schema: Any, model_features: int | None) -> None:
        if tuple(schema) != FEATURE_SCHEMA:
            raise ResearchModelError("feature schema does not match the shared research schema")
        if model_features is not None and model_features != len(FEATURE_SCHEMA):
            raise ResearchModelError(f"model expects {model_features} features")

    @staticmethod
    def _infer_input_size(name: str, state: dict[str, Any]) -> int:
        key = "gru.weight_ih_l0" if name == "gru" else "lstm.weight_ih_l0" if name == "lstm" else "network.0.weight"
        tensor = state[key]
        return int(tensor.shape[1] if name != "gru" and name != "lstm" else tensor.shape[1]) if name == "tcn" else int(tensor.shape[1])

    @staticmethod
    def _validate_output(output: Any) -> None:
        values = np.asarray(output, dtype=float)
        if values.size == 0 or not np.isfinite(values).all():
            raise ResearchModelError("smoke prediction returned a non-finite or empty result")

    @staticmethod
    def _metrics(payload: dict[str, Any]) -> dict[str, float]:
        return {key: float(payload[key]) for key in ("mae", "rmse", "r2") if payload.get(key) is not None}

    def as_dict(self, status: ResearchModelStatus) -> dict[str, Any]:
        return asdict(status)
