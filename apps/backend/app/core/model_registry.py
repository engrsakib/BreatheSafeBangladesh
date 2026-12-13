from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from fastapi import HTTPException, Request

from app.core.model_artifacts import ArtifactLoader, ArtifactValidationError


class ModelSelectionError(ValueError):
    pass


@dataclass(frozen=True)
class RegisteredModel:
    name: str
    kind: str
    status: str
    version: str
    artifact_path: Path | None = None
    reason: str | None = None


class ModelRegistry:
    """The single allow-list for prediction models exposed by the API."""

    def __init__(self, production: ArtifactLoader):
        self.production = production
        root = Path(os.getenv("MODEL_RESEARCH_DIR", "results/breathesafe_outputs/all_models"))
        self.root = root if root.is_absolute() else Path.cwd() / root
        self._models = self._discover()

    def _discover(self) -> dict[str, RegisteredModel]:
        models: dict[str, RegisteredModel] = {
            "lightgbm": RegisteredModel(
                "lightgbm", "production", "available", self.production.status.model_version
            )
        }
        for name in ("random_forest", "gru", "lstm", "tcn"):
            directory = self.root / name / "seed_84"
            model_file = directory / ("model.pkl" if name == "random_forest" else f"{name}_seed_42.pt")
            if model_file.is_file():
                status = "research" if name != "random_forest" else "available"
                reason = None if name == "random_forest" else "Neural inference adapter is not enabled in this deployment"
                models[name] = RegisteredModel(name, "research", status, "seed-84" if name == "random_forest" else "seed-42", model_file, reason)
            else:
                models[name] = RegisteredModel(name, "research", "unavailable", "unavailable", reason="Research artifact is not installed")
        return models

    def names(self) -> tuple[str, ...]:
        return tuple(self._models)

    def resolve(self, requested: str | None) -> RegisteredModel:
        name = (requested or "lightgbm").strip().lower()
        if name not in self._models:
            raise ModelSelectionError(f"Unknown model '{name}'. Choose one of: {', '.join(self.names())}")
        model = self._models[name]
        if model.status == "unavailable":
            raise ModelSelectionError(f"Model '{name}' is unavailable: {model.reason}")
        if model.reason:
            raise ModelSelectionError(f"Model '{name}' is not enabled for inference: {model.reason}")
        return model

    def predict(self, requested: str | None, frame: pd.DataFrame) -> tuple[Any, RegisteredModel]:
        model = self.resolve(requested)
        if model.name == "lightgbm":
            return self.production.predict(frame), model
        if model.name == "random_forest":
            if model.artifact_path is None:
                raise ModelSelectionError("Random Forest artifact is unavailable")
            try:
                estimator = joblib.load(model.artifact_path)
                schema = json.loads((model.artifact_path.parent / "feature_schema.json").read_text(encoding="utf-8"))
                missing = [feature for feature in schema if feature not in frame.columns]
                if missing:
                    raise ModelSelectionError(f"Random Forest input is missing features: {missing}")
                output = estimator.predict(frame.loc[:, schema])
            except ModelSelectionError:
                raise
            except Exception as exc:
                raise ModelSelectionError(f"Could not run research model '{model.name}': {exc}") from exc
            return output, model
        raise ModelSelectionError(f"Model '{model.name}' has no inference adapter")


def get_registry(request: Request):
    registry = getattr(request.app.state, "model_registry", None)
    if registry is None:
        raise HTTPException(status_code=503, detail="Model registry is not ready")
    return registry
