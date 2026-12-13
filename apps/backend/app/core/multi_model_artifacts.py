from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from .feature_preprocessing import FeatureContractError, SharedFeaturePreprocessor


class ModelArtifactError(RuntimeError):
    pass


@dataclass(frozen=True)
class ModelArtifactStatus:
    name: str
    kind: str
    status: str
    artifact_dir: str
    feature_count: int
    lookback: int | None = None
    reason: str | None = None


class ModelArtifact:
    def __init__(self, name: str, artifact_dir: Path, preprocessor: SharedFeaturePreprocessor):
        self.name = name
        self.artifact_dir = artifact_dir
        self.preprocessor = preprocessor

    @property
    def status(self) -> ModelArtifactStatus:
        raise NotImplementedError


class RandomForestArtifact(ModelArtifact):
    def __init__(self, artifact_dir: Path, preprocessor: SharedFeaturePreprocessor):
        super().__init__("random_forest", artifact_dir, preprocessor)
        try:
            self.model = joblib.load(artifact_dir / "model.pkl")
            self._validate()
        except Exception as exc:
            raise ModelArtifactError(str(exc)) from exc

    def _validate(self) -> None:
        if getattr(self.model, "n_features_in_", None) != len(self.preprocessor.features):
            raise ModelArtifactError("Random Forest feature count does not match shared schema")
        names = getattr(self.model, "feature_names_in_", None)
        if names is not None and tuple(names) != self.preprocessor.features:
            raise ModelArtifactError("Random Forest feature order does not match shared schema")
        self.predict([dict.fromkeys(self.preprocessor.features, 0.0)])

    @property
    def status(self) -> ModelArtifactStatus:
        return ModelArtifactStatus(self.name, "tabular", "validated", str(self.artifact_dir), len(self.preprocessor.features))

    def predict(self, rows: Any) -> np.ndarray:
        values = self.preprocessor.transform_tabular(rows)
        output = np.asarray(self.model.predict(values), dtype=np.float32)
        if len(output) != len(values) or not np.isfinite(output).all():
            raise ModelArtifactError("Random Forest returned an invalid prediction")
        return output


class SequenceArtifact(ModelArtifact):
    def __init__(self, name: str, artifact_dir: Path, preprocessor: SharedFeaturePreprocessor):
        super().__init__(name, artifact_dir, preprocessor)
        try:
            import torch
            from torch import nn
        except ImportError as exc:
            raise ModelArtifactError("PyTorch is required for sequence model inference") from exc
        self.torch = torch
        self.nn = nn
        self.lookback = 24
        self.model = self._build_model()
        self._load_checkpoint()
        self.model.eval()
        self._smoke_test()

    def _checkpoint(self) -> dict[str, Any]:
        path = self.artifact_dir / f"{self.name}_seed_42.pt"
        if not path.is_file():
            raise ModelArtifactError(f"Missing checkpoint: {path}")
        checkpoint = self.torch.load(path, map_location="cpu", weights_only=True)
        if not isinstance(checkpoint, dict):
            raise ModelArtifactError("Sequence checkpoint must be a state_dict")
        return checkpoint

    def _build_model(self):
        if self.name == "gru":
            return _GRU(len(self.preprocessor.features), self.nn)
        if self.name == "lstm":
            return _LSTM(len(self.preprocessor.features), self.nn)
        if self.name == "tcn":
            return _TCN(len(self.preprocessor.features), self.nn)
        raise ModelArtifactError(f"Unsupported sequence model: {self.name}")

    def _load_checkpoint(self) -> None:
        checkpoint = self._checkpoint()
        if set(checkpoint) != set(self.model.state_dict()):
            raise ModelArtifactError(f"{self.name} checkpoint architecture does not match loader")
        self.model.load_state_dict(checkpoint, strict=True)

    def _smoke_test(self) -> None:
        rows = [dict.fromkeys(self.preprocessor.features, 0.0) for _ in range(self.lookback)]
        output = self.predict(rows)
        if output.shape != (1,) or not np.isfinite(output).all():
            raise ModelArtifactError(f"{self.name} smoke prediction is invalid")

    @property
    def status(self) -> ModelArtifactStatus:
        return ModelArtifactStatus(self.name, "sequence", "validated", str(self.artifact_dir), len(self.preprocessor.features), self.lookback)

    def predict(self, rows: Any) -> np.ndarray:
        values = self.preprocessor.transform_sequence(rows, self.lookback)
        tensor = self.torch.from_numpy(values)
        with self.torch.inference_mode():
            output = self.model(tensor).detach().cpu().numpy().reshape(-1).astype(np.float32)
        if not np.isfinite(output).all():
            raise ModelArtifactError(f"{self.name} returned a non-finite prediction")
        return output


class ModelArtifactCatalog:
    """Lazy, validated catalog for non-production model artifacts."""

    def __init__(self, catalog_dir: str | Path | None = None, preprocessing_dir: str | Path | None = None):
        self.catalog_dir = Path(catalog_dir or os.getenv("MODEL_CATALOG_DIR", "results/breathesafe_outputs/model_artifacts")).expanduser().resolve()
        production_dir = Path(preprocessing_dir or os.getenv("MODEL_ARTIFACT_DIR", "results/breathesafe_outputs/production_model")).expanduser().resolve()
        self.preprocessor = SharedFeaturePreprocessor(production_dir)
        self._models: dict[str, ModelArtifact] = {}

    def get(self, name: str) -> ModelArtifact:
        key = name.strip().lower()
        if key in self._models:
            return self._models[key]
        try:
            if key == "random_forest":
                directory = self.catalog_dir.parent / "all_models" / "random_forest" / "seed_84"
                artifact = RandomForestArtifact(directory, self.preprocessor)
            elif key in {"gru", "lstm", "tcn"}:
                artifact = SequenceArtifact(key, self.catalog_dir, self.preprocessor)
            else:
                raise ModelArtifactError(f"Unsupported model: {name}")
        except (OSError, ValueError, FeatureContractError, ModelArtifactError) as exc:
            raise ModelArtifactError(f"Could not validate {key} artifacts: {exc}") from exc
        self._models[key] = artifact
        return artifact

    def statuses(self) -> list[ModelArtifactStatus]:
        result = []
        for name in ("random_forest", "gru", "lstm", "tcn"):
            try:
                result.append(self.get(name).status)
            except ModelArtifactError as exc:
                kind = "tabular" if name == "random_forest" else "sequence"
                result.append(ModelArtifactStatus(name, kind, "unavailable", "", len(self.preprocessor.features), 24 if kind == "sequence" else None, str(exc)))
        return result


class _GRU:
    def __new__(cls, input_size, nn):
        class Model(nn.Module):
            def __init__(self):
                super().__init__()
                self.gru = nn.GRU(input_size, 64, num_layers=2, batch_first=True)
                self.output = nn.Linear(64, 1)
            def forward(self, x):
                out, _ = self.gru(x)
                return self.output(out[:, -1, :]).squeeze(1)
        return Model()


class _LSTM:
    def __new__(cls, input_size, nn):
        class Model(nn.Module):
            def __init__(self):
                super().__init__()
                self.lstm = nn.LSTM(input_size, 64, num_layers=2, batch_first=True)
                self.output = nn.Linear(64, 1)
            def forward(self, x):
                out, _ = self.lstm(x)
                return self.output(out[:, -1, :]).squeeze(1)
        return Model()


class _TCN:
    def __new__(cls, input_size, nn):
        class Model(nn.Module):
            def __init__(self):
                super().__init__()
                self.network = nn.Sequential(nn.Conv1d(input_size, 64, 3, padding=1), nn.ReLU(), nn.Conv1d(64, 64, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool1d(1))
                self.output = nn.Linear(64, 1)
            def forward(self, x):
                return self.output(self.network(x.transpose(1, 2)).squeeze(-1)).squeeze(1)
        return Model()
