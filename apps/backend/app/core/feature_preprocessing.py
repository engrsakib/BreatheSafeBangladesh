from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

import joblib
import numpy as np
import pandas as pd


class FeatureContractError(ValueError):
    """Raised when model input does not match the training feature contract."""


class SharedFeaturePreprocessor:
    """Loads and validates the preprocessing contract shared by every model."""

    def __init__(self, artifact_dir: str | Path):
        self.artifact_dir = Path(artifact_dir).expanduser().resolve()
        if not self.artifact_dir.is_dir():
            raise FeatureContractError(f"Artifact directory does not exist: {self.artifact_dir}")
        self.features = self._load_schema()
        self.imputer = self._load_pickle("imputer.pkl")
        self.scaler = self._load_pickle("scaler.pkl")
        self._validate_transformer("imputer", self.imputer)
        self._validate_transformer("scaler", self.scaler)

    def _load_schema(self) -> tuple[str, ...]:
        path = self.artifact_dir / "feature_schema.json"
        try:
            values = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise FeatureContractError(f"Could not read feature schema: {path}") from exc
        if not isinstance(values, list) or not values or any(not isinstance(v, str) or not v.strip() for v in values):
            raise FeatureContractError("feature_schema.json must be a non-empty list of feature names")
        if len(set(values)) != len(values):
            raise FeatureContractError("feature_schema.json contains duplicate feature names")
        return tuple(values)

    def _load_pickle(self, name: str) -> Any:
        path = self.artifact_dir / name
        if not path.is_file():
            raise FeatureContractError(f"Missing shared preprocessing artifact: {path}")
        try:
            transformer = joblib.load(path)
            # scikit-learn 1.9 renamed this private field on SimpleImputer;
            # artifacts trained with the pinned 1.6 runtime still need it.
            if name.startswith("imputer") and not hasattr(transformer, "_fill_dtype") and hasattr(transformer, "_fit_dtype"):
                transformer._fill_dtype = transformer._fit_dtype
            return transformer
        except Exception as exc:
            raise FeatureContractError(f"Could not load {name}: {exc}") from exc

    def _validate_transformer(self, name: str, transformer: Any) -> None:
        if not callable(getattr(transformer, "transform", None)):
            raise FeatureContractError(f"{name} must expose transform()")
        if getattr(transformer, "n_features_in_", None) != len(self.features):
            raise FeatureContractError(f"{name} feature count does not match schema")
        names = getattr(transformer, "feature_names_in_", None)
        if names is not None and tuple(names) != self.features:
            raise FeatureContractError(f"{name} feature order does not match schema")

    def _frame(self, rows: pd.DataFrame | Iterable[dict[str, Any]]) -> pd.DataFrame:
        frame = rows.copy() if isinstance(rows, pd.DataFrame) else pd.DataFrame(list(rows))
        if frame.empty:
            raise FeatureContractError("At least one feature row is required")
        if frame.columns.duplicated().any():
            raise FeatureContractError("Feature input contains duplicate columns")
        missing = [name for name in self.features if name not in frame.columns]
        if missing:
            raise FeatureContractError(f"Feature input is missing required features: {missing}")
        aligned = frame.loc[:, self.features].apply(pd.to_numeric, errors="coerce")
        if aligned.isna().all(axis=1).any():
            raise FeatureContractError("At least one feature row contains no usable numeric values")
        return aligned

    def transform_tabular(self, rows: pd.DataFrame | Iterable[dict[str, Any]]) -> np.ndarray:
        frame = self._frame(rows)
        transformed = self.scaler.transform(self.imputer.transform(frame))
        values = np.asarray(transformed, dtype=np.float32)
        if values.shape != (len(frame), len(self.features)) or not np.isfinite(values).all():
            raise FeatureContractError("Tabular preprocessing returned an invalid tensor")
        return values

    def transform_sequence(self, rows: pd.DataFrame | Iterable[dict[str, Any]], lookback: int = 24) -> np.ndarray:
        if lookback < 1:
            raise FeatureContractError("lookback must be positive")
        frame = rows if isinstance(rows, pd.DataFrame) else list(rows)
        if len(frame) != lookback:
            raise FeatureContractError(f"Sequence requires exactly {lookback} rows, received {len(frame)}")
        values = self.transform_tabular(frame)
        return values.reshape(1, lookback, len(self.features))
