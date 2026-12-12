import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler


class TabularPreprocessor:
    def __init__(self, feature_names: list[str]):
        self.feature_names = feature_names
        self.imputer = SimpleImputer(strategy="median")
        self.scaler = StandardScaler()

    def fit_transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        values = self.imputer.fit_transform(frame[self.feature_names])
        values = self.scaler.fit_transform(values)
        return pd.DataFrame(values, columns=self.feature_names, index=frame.index)

    def transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        values = self.imputer.transform(frame.reindex(columns=self.feature_names))
        values = self.scaler.transform(values)
        return pd.DataFrame(values, columns=self.feature_names, index=frame.index)
