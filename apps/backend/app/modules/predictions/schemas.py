from datetime import datetime
from pydantic import BaseModel, Field


class HourlyPredictionRequest(BaseModel):
    location_id: int
    data_timestamp: datetime
    features: dict[str, float | None] = Field(default_factory=dict)
    model: str | None = Field(default=None, min_length=1, max_length=40)


class PredictionResponse(BaseModel):
    location_id: int
    prediction: float
    unit: str = "µg/m³"
    horizon: str = "next_hour"
    model: str
    model_version: str
    generated_at: datetime
    data_timestamp: datetime
    status: str = "prediction"
    source: str = "BreatheSafe LightGBM production artifact"
