from __future__ import annotations

import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler


class TabularPreprocessor:
    def __init__(self, feature_names: list[str]) -> None:
        if not feature_names:
            raise ValueError('feature_names cannot be empty')
        self.feature_names = list(feature_names)
        self.imputer = SimpleImputer(strategy='median')
        self.scaler = StandardScaler()

    def fit_transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        values = self.imputer.fit_transform(frame[self.feature_names])
        values = self.scaler.fit_transform(values)
        return pd.DataFrame(values, columns=self.feature_names, index=frame.index)

    def transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        values = self.imputer.transform(frame.reindex(columns=self.feature_names))
        values = self.scaler.transform(values)
        return pd.DataFrame(values, columns=self.feature_names, index=frame.index)


__all__ = ['TabularPreprocessor']
