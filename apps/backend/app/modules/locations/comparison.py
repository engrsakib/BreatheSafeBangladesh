from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import AirQualityReading, Location
from app.modules.predictions.dependencies import get_artifact
from .live_data import fetch_live_air_quality
from .schemas import (
    ComparisonAgreement,
    ComparisonPoint,
    ForecastComparisonResponse,
    ForecastComparisonSource,
)

router = APIRouter(prefix="/{location_id}/forecast-comparison", tags=["locations"])


def _aqi_category(aqi: float) -> str:
    return "Good" if aqi <= 50 else "Moderate" if aqi <= 100 else "Unhealthy for sensitive groups" if aqi <= 150 else "Unhealthy"


def _pm25_to_aqi(pm25: float) -> float:
    value = max(0.0, min(float(pm25), 500.4))
    bands = [(0.0, 12.0, 0, 50), (12.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 150.4, 151, 200), (150.5, 250.4, 201, 300), (250.5, 500.4, 301, 500)]
    for low, high, low_aqi, high_aqi in bands:
        if value <= high:
            return round((high_aqi - low_aqi) / (high - low) * (value - low) + low_aqi, 1)
    return 500.0


def _agreement(values: list[float]) -> ComparisonAgreement:
    if len(values) < 2:
        return ComparisonAgreement(status="unavailable", compared_sources=len(values), spread=None, label=None)
    spread = round(max(values) - min(values), 2)
    label = "strong" if spread <= 10 else "moderate" if spread <= 25 else "weak"
    return ComparisonAgreement(status="available", compared_sources=len(values), spread=spread, label=label)


def _point(source: str, status: str, value: float | None, *, unit: str, observed_at: datetime | None = None, generated_at: datetime | None = None, model: str | None = None, model_version: str | None = None, reason: str | None = None) -> ComparisonPoint:
    return ComparisonPoint(source=source, status=status, value=value, unit=unit, observed_at=observed_at, generated_at=generated_at, model=model, model_version=model_version, reason=reason)


@router.get("", response_model=ForecastComparisonResponse)
async def forecast_comparison(
    location_id: int,
    horizon_hours: int = Query(default=1, ge=1, le=24),
    db: AsyncSession = Depends(get_db),
    artifact=Depends(get_artifact),
):
    location = await db.get(Location, location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")

    generated_at = datetime.now(timezone.utc)
    reading = (await db.execute(select(AirQualityReading).where(AirQualityReading.location_id == location_id).order_by(AirQualityReading.recorded_at.desc()))).scalars().first()
    provider = await fetch_live_air_quality(location.latitude, location.longitude)
    observed_value = float(reading.aqi) if reading else (float(provider["aqi"]) if provider else None)
    observed_at = reading.recorded_at if reading else (provider["recorded_at"] if provider else None)

    observed = _point("observed", "available" if observed_value is not None else "unavailable", observed_value, unit="AQI", observed_at=observed_at, reason=None if observed_value is not None else "no current observation")
    provider_point = _point("provider", "available" if provider else "unavailable", float(provider["aqi"]) if provider else None, unit="AQI", observed_at=provider["recorded_at"] if provider else None, reason=None if provider else "provider unavailable")
    persistence = _point("persistence", "available" if observed_value is not None else "unavailable", observed_value, unit="AQI", generated_at=generated_at, reason=None if observed_value is not None else "requires a current observation")

    ml_points: list[ComparisonPoint] = []
    if provider or reading:
        pm25 = float(reading.pm25) if reading else float(provider["pm25"])
        current_aqi = float(reading.aqi) if reading else float(provider["aqi"])
        now = generated_at
        row = {feature: None for feature in artifact.features}
        row.update({"location_id": location.id, "latitude": location.latitude, "longitude": location.longitude, "pm25": pm25, "aqi": current_aqi, "hour": now.hour, "day_of_week": now.weekday(), "month": now.month, "hour_sin": math.sin(2 * math.pi * now.hour / 24), "hour_cos": math.cos(2 * math.pi * now.hour / 24), "pm25_lag_1": pm25, "pm25_lag_3": pm25, "pm25_roll_6": pm25})
        for step in range(1, horizon_hours + 1):
            valid_at = now + timedelta(hours=step)
            row.update({"hour": valid_at.hour, "day_of_week": valid_at.weekday(), "month": valid_at.month, "hour_sin": math.sin(2 * math.pi * valid_at.hour / 24), "hour_cos": math.cos(2 * math.pi * valid_at.hour / 24)})
            prediction = float(artifact.predict(pd.DataFrame([row]))[0])
            ml_points.append(_point("lightgbm", "available", _pm25_to_aqi(prediction), unit="AQI", generated_at=generated_at, model=artifact.status.model, model_version=artifact.status.model_version))
    else:
        ml_points.append(_point("lightgbm", "unavailable", None, unit="AQI", generated_at=generated_at, model=artifact.status.model, model_version=artifact.status.model_version, reason="requires a current observation"))

    comparison_values = [point.value for point in [observed, provider_point, persistence, *ml_points] if point.status == "available" and point.value is not None]
    agreement = _agreement(comparison_values)
    confidence = "high" if agreement.label == "strong" and len(comparison_values) >= 3 else "medium" if len(comparison_values) >= 2 else "low" if comparison_values else "unavailable"
    return ForecastComparisonResponse(location_id=location_id, generated_at=generated_at, horizon_hours=horizon_hours, observed=observed, provider=provider_point, lightgbm=ml_points, persistence=persistence, agreement=agreement, confidence=confidence, confidence_basis="availability_and_AQI_spread; not a calibrated probability")
