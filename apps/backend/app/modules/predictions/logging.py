from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PredictionLog


PredictionType = Literal["hourly", "forecast"]


async def log_prediction(
    session: AsyncSession,
    *,
    prediction_type: PredictionType,
    location_id: int,
    data_timestamp: datetime,
    generated_at: datetime,
    prediction: float,
    horizon: str,
    model: str,
    model_version: str,
    target: str,
    forecast_step: int | None = None,
    input_features: dict[str, Any] | None = None,
) -> PredictionLog:
    if prediction_type not in {"hourly", "forecast"}:
        raise ValueError("prediction_type must be 'hourly' or 'forecast'")

    record = PredictionLog(
        prediction_type=prediction_type,
        location_id=location_id,
        data_timestamp=data_timestamp,
        generated_at=generated_at,
        prediction=prediction,
        horizon=horizon,
        forecast_step=forecast_step,
        model=model,
        model_version=model_version,
        target=target,
        input_features=input_features,
    )
    session.add(record)
    try:
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    await session.refresh(record)
    return record
