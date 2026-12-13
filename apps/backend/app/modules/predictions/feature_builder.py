from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.core.research_model_registry import FEATURE_SCHEMA


def build_feature_row(current: dict[str, Any], *, observed_at: datetime | None = None) -> dict[str, float | None]:
    """Build one model-ready row without inventing missing measurements."""
    timestamp = observed_at or datetime.now(timezone.utc)
    row: dict[str, float | None] = {name: None for name in FEATURE_SCHEMA}
    aliases = {"pm25": "pm2_5", "pm10": "pm10", "aqi": "aqi", "temperature": "temperature_2m", "humidity": "relative_humidity_2m", "wind_speed": "wind_speed_10m"}
    for source, target in aliases.items():
        if target in row and current.get(source) is not None:
            row[target] = float(current[source])
    for key, value in current.items():
        if key in row and value is not None:
            row[key] = float(value)
    if "hour" in row:
        row["hour"] = float(timestamp.hour)
    if "day_of_week" in row:
        row["day_of_week"] = float(timestamp.weekday())
    return row


def confidence_and_recommendation(*, current_aqi: float | None, forecast_aqi: float | None, data_age_minutes: float | None, model_agreement: float | None = None) -> dict[str, Any]:
    values = [value for value in (current_aqi, forecast_aqi) if value is not None]
    freshness = 1.0 if data_age_minutes is not None and data_age_minutes <= 60 else 0.5 if data_age_minutes is not None and data_age_minutes <= 180 else 0.0
    agreement = 1.0 if model_agreement is None else max(0.0, min(1.0, model_agreement))
    availability = min(1.0, len(values) / 2)
    score = round((freshness * 0.4 + agreement * 0.3 + availability * 0.3) * 100)
    level = "high" if score >= 80 else "medium" if score >= 50 else "low"
    risk = forecast_aqi if forecast_aqi is not None else current_aqi
    if risk is None:
        advice = "Wait for a measured reading before making an outdoor-air decision."
    elif risk >= 151:
        advice = "Avoid prolonged outdoor activity; keep vulnerable people indoors and use filtered air where available."
    elif risk >= 101:
        advice = "Limit strenuous outdoor activity and consider a lower-exposure time or route."
    elif risk >= 51:
        advice = "Sensitive people should take breaks from prolonged outdoor activity."
    else:
        advice = "Air conditions are relatively favourable for normal activity; continue checking the next update."
    return {"score": score, "level": level, "basis": "freshness_availability_model_agreement", "recommendation": advice, "is_medical_advice": False}
