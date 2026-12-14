from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestRegressor
from torch.utils.data import DataLoader, Dataset

from .metrics import regression_metrics


class AQISequenceDataset(Dataset):
    """Torch dataset for fixed-length air-quality sequences."""

    def __init__(self, features: np.ndarray, targets: np.ndarray) -> None:
        self.features = torch.as_tensor(features, dtype=torch.float32)
        self.targets = torch.as_tensor(targets, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.targets)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor]:
        return self.features[index], self.targets[index]


def train_lightgbm(
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    X_valid: pd.DataFrame | None = None,
    y_valid: np.ndarray | None = None,
    seed: int = 84,
) -> lgb.LGBMRegressor:
    model = lgb.LGBMRegressor(
        objective="regression",
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=64,
        random_state=seed,
        n_jobs=-1,
        force_col_wise=True,
    )
    evaluation = None
    callbacks = None
    if X_valid is not None and y_valid is not None:
        evaluation = [(X_valid, y_valid)]
        callbacks = [lgb.early_stopping(30, verbose=False)]
    model.fit(X_train, y_train, eval_set=evaluation, callbacks=callbacks)
    return model


def train_random_forest(
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    seed: int = 84,
) -> RandomForestRegressor:
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=24,
        min_samples_leaf=2,
        random_state=seed,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    return model


def _mean_loss(model: torch.nn.Module, loader: DataLoader, device: torch.device, loss_fn: torch.nn.Module) -> float:
    total_loss = 0.0
    batches = 0
    with torch.no_grad():
        for features, targets in loader:
            prediction = model(features.to(device))
            total_loss += float(loss_fn(prediction, targets.to(device)).item())
            batches += 1
    return total_loss / max(1, batches)


def train_torch_model(
    model: torch.nn.Module,
    train_loader: DataLoader,
    valid_loader: DataLoader,
    device: str = "cpu",
    epochs: int = 10,
    learning_rate: float = 1e-3,
) -> tuple[torch.nn.Module, pd.DataFrame]:
    target_device = torch.device(device)
    model = model.to(target_device)
    loss_fn = torch.nn.MSELoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    history: list[dict[str, float | int]] = []

    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        batches = 0
        for features, targets in train_loader:
            optimizer.zero_grad(set_to_none=True)
            prediction = model(features.to(target_device))
            loss = loss_fn(prediction, targets.to(target_device))
            loss.backward()
            optimizer.step()
            train_loss += float(loss.item())
            batches += 1

        model.eval()
        history.append({
            "epoch": epoch + 1,
            "train_loss": train_loss / max(1, batches),
            "valid_loss": _mean_loss(model, valid_loader, target_device, loss_fn),
        })

    return model, pd.DataFrame(history)


def predict_torch_model(
    model: torch.nn.Module,
    data_loader: DataLoader,
    device: str = "cpu",
) -> np.ndarray:
    target_device = torch.device(device)
    model = model.to(target_device)
    model.eval()
    predictions: list[np.ndarray] = []
    with torch.no_grad():
        for features, _ in data_loader:
            output = model(features.to(target_device)).detach().cpu().numpy()
            predictions.append(output)
    return np.concatenate(predictions) if predictions else np.empty(0)


def evaluate(model, features: pd.DataFrame, targets: np.ndarray) -> dict[str, float]:
    return regression_metrics(targets, model.predict(features))
