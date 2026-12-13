"""Smoke coverage for the non-production research model artifacts.

These tests deliberately keep the loader harness local to the test suite.  The
runtime API is not changed until each artifact has a validated inference
contract.
"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")
from torch import nn


REPO_ROOT = Path(__file__).resolve().parents[3]
OUTPUTS = REPO_ROOT / "results" / "breathesafe_outputs"
FEATURE_COUNT = 23


class ArtifactLoadError(RuntimeError):
    """Raised by the test loader when an artifact contract is invalid."""


class TwoLayerGRU(nn.Module):
    def __init__(self, input_size: int):
        super().__init__()
        self.gru = nn.GRU(input_size, 64, num_layers=2, batch_first=True)
        self.output = nn.Linear(64, 1)

    def forward(self, x):
        output, _ = self.gru(x)
        return self.output(output[:, -1, :]).squeeze(1)


class TwoLayerLSTM(nn.Module):
    def __init__(self, input_size: int):
        super().__init__()
        self.lstm = nn.LSTM(input_size, 64, num_layers=2, batch_first=True)
        self.output = nn.Linear(64, 1)

    def forward(self, x):
        output, _ = self.lstm(x)
        return self.output(output[:, -1, :]).squeeze(1)


class TCN(nn.Module):
    def __init__(self, input_size: int):
        super().__init__()
        self.network = nn.Sequential(
            nn.Conv1d(input_size, 64, 3, padding=1),
            nn.ReLU(),
            nn.Conv1d(64, 64, 3, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1),
        )
        self.output = nn.Linear(64, 1)

    def forward(self, x):
        return self.output(self.network(x.transpose(1, 2)).squeeze(-1)).squeeze(1)


def _schema(root: Path) -> list[str]:
    path = root / "feature_schema.json"
    if not path.is_file():
        raise ArtifactLoadError(f"missing feature schema: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactLoadError("feature schema is not valid JSON") from exc
    if not isinstance(value, list) or len(value) != FEATURE_COUNT or len(set(value)) != len(value):
        raise ArtifactLoadError("feature schema must contain 23 unique features")
    return value


def _classical_loader(root: Path):
    schema = _schema(root)
    artifact = root / "model.pkl"
    if not artifact.is_file():
        raise ArtifactLoadError(f"missing model artifact: {artifact}")
    try:
        model = joblib.load(artifact)
    except Exception as exc:  # joblib can raise several pickle errors
        raise ArtifactLoadError("classical model cannot be deserialized") from exc
    if not hasattr(model, "predict"):
        raise ArtifactLoadError("classical model must expose predict()")
    return model, schema


def _sequence_loader(root: Path, model_type: str):
    checkpoint = root / f"{model_type}_seed_42.pt"
    if not checkpoint.is_file():
        raise ArtifactLoadError(f"missing checkpoint: {checkpoint}")
    try:
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    except Exception as exc:
        raise ArtifactLoadError("sequence checkpoint cannot be deserialized") from exc
    if not isinstance(state, dict):
        raise ArtifactLoadError("sequence checkpoint must be a state dict")
    constructors = {"gru": TwoLayerGRU, "lstm": TwoLayerLSTM, "tcn": TCN}
    model = constructors[model_type](FEATURE_COUNT)
    try:
        model.load_state_dict(state, strict=True)
    except RuntimeError as exc:
        raise ArtifactLoadError("sequence checkpoint does not match the model architecture") from exc
    model.eval()
    return model


def _available(path: Path) -> Path:
    if not path.is_dir():
        pytest.skip(f"artifact directory is not available: {path}")
    return path


@pytest.fixture
def writable_artifact_dir():
    path = REPO_ROOT / ".pytest-artifact-cases" / uuid4().hex
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def test_random_forest_loader_smoke_prediction():
    root = _available(OUTPUTS / "all_models" / "random_forest" / "seed_42")
    model, schema = _classical_loader(root)
    prediction = model.predict(pd.DataFrame(np.zeros((1, len(schema))), columns=schema))
    assert np.asarray(prediction).shape == (1,)
    assert np.isfinite(prediction).all()


@pytest.mark.parametrize("model_type", ["gru", "lstm", "tcn"])
def test_sequence_loader_smoke_prediction(model_type: str):
    root = _available(OUTPUTS / "model_artifacts")
    model = _sequence_loader(root, model_type)
    sample = torch.zeros((1, 1, FEATURE_COUNT), dtype=torch.float32)
    with torch.inference_mode():
        prediction = model(sample)
    assert tuple(prediction.shape) == (1,)
    assert torch.isfinite(prediction).all()


def test_missing_classical_artifact_is_rejected(writable_artifact_dir):
    (writable_artifact_dir / "feature_schema.json").write_text(json.dumps([f"f{i}" for i in range(FEATURE_COUNT)]))
    with pytest.raises(ArtifactLoadError, match="missing model artifact"):
        _classical_loader(writable_artifact_dir)


def test_corrupt_sequence_artifact_is_rejected(writable_artifact_dir):
    (writable_artifact_dir / "gru_seed_42.pt").write_bytes(b"not-a-torch-checkpoint")
    with pytest.raises(ArtifactLoadError, match="cannot be deserialized"):
        _sequence_loader(writable_artifact_dir, "gru")


def test_sequence_shape_mismatch_is_rejected(writable_artifact_dir):
    model = TwoLayerGRU(FEATURE_COUNT - 1)
    torch.save(model.state_dict(), writable_artifact_dir / "gru_seed_42.pt")
    with pytest.raises(ArtifactLoadError, match="does not match"):
        _sequence_loader(writable_artifact_dir, "gru")


def test_invalid_feature_schema_is_rejected(writable_artifact_dir):
    (writable_artifact_dir / "feature_schema.json").write_text(json.dumps(["duplicate"] * FEATURE_COUNT))
    with pytest.raises(ArtifactLoadError, match="unique features"):
        _schema(writable_artifact_dir)
