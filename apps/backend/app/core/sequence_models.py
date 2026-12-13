from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import torch
from torch import Tensor, nn


class SequenceModelValidationError(RuntimeError):
    """Raised when a neural checkpoint cannot be trusted for inference."""


@dataclass(frozen=True)
class SequenceModelStatus:
    name: str
    artifact: str
    input_size: int
    sequence_length: int
    output_size: int
    device: str


class _GRUNetwork(nn.Module):
    def __init__(self, input_size: int, hidden_size: int, layers: int) -> None:
        super().__init__()
        self.gru = nn.GRU(input_size, hidden_size, num_layers=layers, batch_first=True)
        self.output = nn.Linear(hidden_size, 1)

    def forward(self, values: Tensor) -> Tensor:
        sequence, _ = self.gru(values)
        return self.output(sequence[:, -1, :])


class _LSTMNetwork(nn.Module):
    def __init__(self, input_size: int, hidden_size: int, layers: int) -> None:
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers=layers, batch_first=True)
        self.output = nn.Linear(hidden_size, 1)

    def forward(self, values: Tensor) -> Tensor:
        sequence, _ = self.lstm(values)
        return self.output(sequence[:, -1, :])


class _TCNNetwork(nn.Module):
    def __init__(self, input_size: int, channels: int, kernel_size: int = 3) -> None:
        super().__init__()
        padding = kernel_size // 2
        self.network = nn.Sequential(
            nn.Conv1d(input_size, channels, kernel_size, padding=padding),
            nn.ReLU(),
            nn.Conv1d(channels, channels, kernel_size, padding=padding),
            nn.ReLU(),
        )
        self.output = nn.Linear(channels, 1)

    def forward(self, values: Tensor) -> Tensor:
        sequence = self.network(values.transpose(1, 2))
        return self.output(sequence[:, :, -1])


class SequenceModelLoader:
    """Strict CPU inference loader for the shipped GRU/LSTM/TCN checkpoints."""

    model_name: str

    def __init__(
        self,
        artifact_path: str | Path,
        preprocessor_dir: str | Path,
        sequence_length: int = 24,
        device: str = "cpu",
    ) -> None:
        self.artifact_path = Path(artifact_path).resolve()
        self.preprocessor_dir = Path(preprocessor_dir).resolve()
        self.sequence_length = sequence_length
        self.device = torch.device(device)
        self.model: nn.Module | None = None
        self.features: tuple[str, ...] = ()
        self.imputer: Any = None
        self.scaler: Any = None
        self.status: SequenceModelStatus | None = None

    def load(self) -> SequenceModelStatus:
        if not self.artifact_path.is_file():
            raise SequenceModelValidationError(f"Checkpoint not found: {self.artifact_path}")
        schema_path = self.preprocessor_dir / "feature_schema.json"
        if not schema_path.is_file():
            raise SequenceModelValidationError(f"Feature schema not found: {schema_path}")
        import json

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        if not isinstance(schema, list) or not all(isinstance(item, str) for item in schema):
            raise SequenceModelValidationError("feature_schema.json must be a list of feature names")
        self.features = tuple(schema)
        self.imputer = joblib.load(self.preprocessor_dir / "imputer.pkl")
        self.scaler = joblib.load(self.preprocessor_dir / "scaler.pkl")
        expected = len(self.features)
        for name, transformer in (("imputer", self.imputer), ("scaler", self.scaler)):
            if getattr(transformer, "n_features_in_", expected) != expected:
                raise SequenceModelValidationError(f"{name} feature count does not match schema")
        checkpoint = torch.load(self.artifact_path, map_location="cpu", weights_only=True)
        if not isinstance(checkpoint, dict):
            raise SequenceModelValidationError("Checkpoint must contain a state dict")
        self.model = self._build_from_state_dict(checkpoint)
        try:
            self.model.load_state_dict(checkpoint, strict=True)
        except RuntimeError as exc:
            raise SequenceModelValidationError(f"Checkpoint architecture mismatch: {exc}") from exc
        self.model.eval().to(self.device)
        self.status = SequenceModelStatus(self.model_name, str(self.artifact_path), expected, self.sequence_length, 1, str(self.device))
        self._smoke_test()
        return self.status

    def _build_from_state_dict(self, state_dict: dict[str, Tensor]) -> nn.Module:
        raise NotImplementedError

    def _smoke_test(self) -> None:
        sample = np.zeros((1, self.sequence_length, len(self.features)), dtype=np.float32)
        result = self.predict(sample)
        if result.shape != (1,) or not np.isfinite(result).all():
            raise SequenceModelValidationError("Checkpoint smoke prediction returned an invalid value")

    def predict(self, values: np.ndarray) -> np.ndarray:
        if self.model is None or self.status is None:
            raise SequenceModelValidationError("Sequence model has not been loaded")
        array = np.asarray(values, dtype=np.float32)
        if array.ndim != 3 or array.shape[1:] != (self.sequence_length, len(self.features)):
            raise SequenceModelValidationError(
                f"Expected input shape (batch, {self.sequence_length}, {len(self.features)}), got {array.shape}"
            )
        flat = array.reshape(-1, len(self.features))
        flat = self.scaler.transform(self.imputer.transform(flat))
        tensor = torch.as_tensor(flat.reshape(array.shape), dtype=torch.float32, device=self.device)
        with torch.inference_mode():
            prediction = self.model(tensor).reshape(-1).detach().cpu().numpy()
        if not np.isfinite(prediction).all():
            raise SequenceModelValidationError("Sequence model returned a non-finite prediction")
        return prediction


class GRUModelLoader(SequenceModelLoader):
    model_name = "gru"

    def _build_from_state_dict(self, state_dict: dict[str, Tensor]) -> nn.Module:
        input_size = state_dict["gru.weight_ih_l0"].shape[1]
        hidden_size = state_dict["gru.weight_hh_l0"].shape[1]
        layers = max(int(key.rsplit("_l", 1)[1]) for key in state_dict if key.startswith("gru.weight_ih_l")) + 1
        if input_size != len(self.features) or state_dict["output.weight"].shape != (1, hidden_size):
            raise SequenceModelValidationError("GRU checkpoint dimensions do not match the feature schema")
        return _GRUNetwork(input_size, hidden_size, layers)


class LSTMModelLoader(SequenceModelLoader):
    model_name = "lstm"

    def _build_from_state_dict(self, state_dict: dict[str, Tensor]) -> nn.Module:
        input_size = state_dict["lstm.weight_ih_l0"].shape[1]
        hidden_size = state_dict["lstm.weight_hh_l0"].shape[1]
        layers = max(int(key.rsplit("_l", 1)[1]) for key in state_dict if key.startswith("lstm.weight_ih_l")) + 1
        if input_size != len(self.features) or state_dict["output.weight"].shape != (1, hidden_size):
            raise SequenceModelValidationError("LSTM checkpoint dimensions do not match the feature schema")
        return _LSTMNetwork(input_size, hidden_size, layers)


class TCNModelLoader(SequenceModelLoader):
    model_name = "tcn"

    def _build_from_state_dict(self, state_dict: dict[str, Tensor]) -> nn.Module:
        first = state_dict["network.0.weight"]
        second = state_dict["network.2.weight"]
        if first.shape[1] != len(self.features) or first.shape[2] != 3 or second.shape[2] != 3:
            raise SequenceModelValidationError("TCN checkpoint dimensions do not match the expected architecture")
        if state_dict["output.weight"].shape != (1, second.shape[0]):
            raise SequenceModelValidationError("TCN output dimensions are invalid")
        return _TCNNetwork(first.shape[1], first.shape[0], first.shape[2])


def load_sequence_models(model_artifact_dir: str | Path, preprocessor_dir: str | Path) -> dict[str, SequenceModelLoader]:
    root = Path(model_artifact_dir)
    loaders: dict[str, SequenceModelLoader] = {}
    for name, loader_type in (("gru", GRUModelLoader), ("lstm", LSTMModelLoader), ("tcn", TCNModelLoader)):
        loader = loader_type(root / f"{name}_seed_42.pt", preprocessor_dir)
        loader.load()
        loaders[name] = loader
    return loaders
