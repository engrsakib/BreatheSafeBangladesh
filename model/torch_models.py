import torch
from torch import nn


class GRURegressor(nn.Module):
    def __init__(self, input_size: int, hidden_size: int = 64):
        super().__init__()
        self.gru = nn.GRU(input_size, hidden_size, batch_first=True)
        self.output = nn.Linear(hidden_size, 1)

    def forward(self, x):
        output, _ = self.gru(x)
        return self.output(output[:, -1, :]).squeeze(1)


class LSTMRegressor(nn.Module):
    def __init__(self, input_size: int, hidden_size: int = 64):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, batch_first=True)
        self.output = nn.Linear(hidden_size, 1)

    def forward(self, x):
        output, _ = self.lstm(x)
        return self.output(output[:, -1, :]).squeeze(1)


class TCNRegressor(nn.Module):
    def __init__(self, input_size: int, channels: int = 64):
        super().__init__()
        self.network = nn.Sequential(nn.Conv1d(input_size, channels, 3, padding=1), nn.ReLU(), nn.Conv1d(channels, channels, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool1d(1))
        self.output = nn.Linear(channels, 1)

    def forward(self, x):
        x = self.network(x.transpose(1, 2)).squeeze(-1)
        return self.output(x).squeeze(1)
