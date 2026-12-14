from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestRegressor
from torch.utils.data import DataLoader, Dataset

from ..metrics import regression_metrics


class AQISequenceDataset(Dataset):
    def __init__(self, features: np.ndarray, targets: np.ndarray) -> None:
        self.features = torch.as_tensor(features, dtype=torch.float32)
        self.targets = torch.as_tensor(targets, dtype=torch.float32)

    def __len__(self) -> int:
        return len(self.targets)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor]:
        return self.features[index], self.targets[index]


def train_lightgbm(X_train, y_train, X_valid=None, y_valid=None, seed: int = 84):
    model = lgb.LGBMRegressor(objective='regression', n_estimators=300, learning_rate=0.05, num_leaves=64, random_state=seed, n_jobs=-1, force_col_wise=True)
    evaluation = [(X_valid, y_valid)] if X_valid is not None and y_valid is not None else None
    callbacks = [lgb.early_stopping(30, verbose=False)] if evaluation else None
    model.fit(X_train, y_train, eval_set=evaluation, callbacks=callbacks)
    return model


def train_random_forest(X_train, y_train, seed: int = 84):
    model = RandomForestRegressor(n_estimators=100, max_depth=24, min_samples_leaf=2, random_state=seed, n_jobs=-1)
    model.fit(X_train, y_train)
    return model


def _mean_loss(model, loader, device, loss_fn) -> float:
    total = 0.0
    batches = 0
    with torch.no_grad():
        for features, targets in loader:
            total += float(loss_fn(model(features.to(device)), targets.to(device)).item())
            batches += 1
    return total / max(1, batches)


def train_torch_model(model, train_loader, valid_loader, device: str = 'cpu', epochs: int = 10, learning_rate: float = 1e-3):
    target_device = torch.device(device)
    model = model.to(target_device)
    loss_fn = torch.nn.MSELoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    history = []
    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        batches = 0
        for features, targets in train_loader:
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(features.to(target_device)), targets.to(target_device))
            loss.backward()
            optimizer.step()
            train_loss += float(loss.item())
            batches += 1
        model.eval()
        history.append({'epoch': epoch + 1, 'train_loss': train_loss / max(1, batches), 'valid_loss': _mean_loss(model, valid_loader, target_device, loss_fn)})
    return model, pd.DataFrame(history)


def predict_torch_model(model, data_loader, device: str = 'cpu') -> np.ndarray:
    target_device = torch.device(device)
    model = model.to(target_device)
    model.eval()
    predictions = []
    with torch.no_grad():
        for features, _ in data_loader:
            predictions.append(model(features.to(target_device)).detach().cpu().numpy())
    return np.concatenate(predictions) if predictions else np.empty(0)


def evaluate(model, features, targets) -> dict[str, float]:
    return regression_metrics(targets, model.predict(features))


__all__ = ['AQISequenceDataset', 'evaluate', 'predict_torch_model', 'train_lightgbm', 'train_random_forest', 'train_torch_model']
