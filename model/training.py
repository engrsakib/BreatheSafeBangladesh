import pandas as pd
import torch
from torch.utils.data import DataLoader, Dataset
from sklearn.ensemble import RandomForestRegressor
import lightgbm as lgb
from .metrics import regression_metrics


class AQISequenceDataset(Dataset):
    def __init__(self, X, y):
        self.X = torch.tensor(X, dtype=torch.float32)
        self.y = torch.tensor(y, dtype=torch.float32)
    def __len__(self): return len(self.y)
    def __getitem__(self, index): return self.X[index], self.y[index]


def train_lightgbm(X_train, y_train, X_valid=None, y_valid=None, seed: int = 84):
    model = lgb.LGBMRegressor(objective="regression", n_estimators=300, learning_rate=.05, num_leaves=64, random_state=seed, n_jobs=-1, force_col_wise=True)
    eval_set = [(X_valid, y_valid)] if X_valid is not None else None
    callbacks = [lgb.early_stopping(30, verbose=False)] if eval_set else None
    model.fit(X_train, y_train, eval_set=eval_set, callbacks=callbacks)
    return model


def train_random_forest(X_train, y_train, seed: int = 84):
    model = RandomForestRegressor(n_estimators=100, max_depth=24, min_samples_leaf=2, random_state=seed, n_jobs=-1)
    model.fit(X_train, y_train)
    return model


def train_torch_model(model, train_loader, valid_loader, device: str = "cpu", epochs: int = 10, learning_rate: float = 1e-3):
    model = model.to(device); criterion = torch.nn.MSELoss(); optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate); history = []
    for epoch in range(epochs):
        model.train(); train_loss = 0.0
        for X_batch, y_batch in train_loader:
            X_batch, y_batch = X_batch.to(device), y_batch.to(device); optimizer.zero_grad(); loss = criterion(model(X_batch), y_batch); loss.backward(); optimizer.step(); train_loss += loss.item()
        model.eval(); valid_loss = 0.0
        with torch.no_grad():
            for X_batch, y_batch in valid_loader:
                valid_loss += criterion(model(X_batch.to(device)), y_batch.to(device)).item()
        history.append({"epoch": epoch + 1, "train_loss": train_loss / max(1, len(train_loader)), "valid_loss": valid_loss / max(1, len(valid_loader))})
    return model, pd.DataFrame(history)


def predict_torch_model(model, data_loader, device: str = "cpu"):
    model.eval(); predictions = []
    with torch.no_grad():
        for X_batch, _ in data_loader:
            predictions.append(model(X_batch.to(device)).detach().cpu().numpy())
    return __import__("numpy").concatenate(predictions)


def evaluate(model, X, y) -> dict[str, float]:
    return regression_metrics(y, model.predict(X))
