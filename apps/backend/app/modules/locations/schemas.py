from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
class LocationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    city: str = Field(min_length=2, max_length=80)
    latitude: float
    longitude: float
class LocationResponse(LocationCreate):
    id: int
    model_config = {"from_attributes": True}

class SavedLocationRequest(BaseModel):
    location_id: int

class SavedLocationResponse(BaseModel):
    location: LocationResponse
    saved: bool = True

class AirQualityResponse(BaseModel):
    location_id: int
    aqi: float
    category: str
    pm25: float
    observed_at: datetime
    source: str
    unit: str = "µg/m³"
    freshness: Literal["fresh", "stale"]
    model: str | None = None
    model_version: str | None = None

class ForecastItem(BaseModel):
    valid_at: datetime
    aqi: float
    pm25: float
    category: str

class ForecastResponse(BaseModel):
    location_id: int
    generated_at: datetime
    model: str
    model_version: str
    items: list[ForecastItem]

class ComparisonPoint(BaseModel):
    source: str
    status: Literal["available", "unavailable"]
    value: float | None
    unit: str
    observed_at: datetime | None = None
    generated_at: datetime | None = None
    model: str | None = None
    model_version: str | None = None
    reason: str | None = None

class ForecastComparisonSource(ComparisonPoint):
    pass

class ComparisonAgreement(BaseModel):
    status: Literal["available", "unavailable"]
    compared_sources: int
    spread: float | None
    label: Literal["strong", "moderate", "weak"] | None

class ForecastComparisonResponse(BaseModel):
    location_id: int
    generated_at: datetime
    horizon_hours: int
    observed: ComparisonPoint
    provider: ComparisonPoint
    lightgbm: list[ComparisonPoint]
    persistence: ComparisonPoint
    agreement: ComparisonAgreement
    confidence: Literal["high", "medium", "low", "unavailable"]
    confidence_basis: str
