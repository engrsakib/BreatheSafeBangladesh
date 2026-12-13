from datetime import datetime, timedelta, timezone
import math
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import AirQualityReading, Location, SavedLocation
from app.modules.auth.dependencies import get_current_session, require_admin
from app.modules.auth.audit import add_audit_event
from app.modules.predictions.dependencies import get_artifact
from .schemas import AirQualityResponse, ForecastItem, ForecastResponse, LocationCreate, LocationResponse, SavedLocationRequest, SavedLocationResponse
from .live_data import fetch_live_air_quality
from .freshness import as_utc, classify_freshness
from app.modules.predictions.logging import log_prediction
from app.core.model_registry import ModelSelectionError, get_registry
from .history import legacy_router as legacy_history_router, router as history_router
from .ingestion import router as ingestion_router
from .comparison import router as comparison_router

router = APIRouter(prefix="/locations", tags=["locations"])
router.include_router(history_router)
router.include_router(legacy_history_router)
router.include_router(ingestion_router)
router.include_router(comparison_router)

def _pm25_to_aqi(pm25: float) -> float:
    value = max(0.0, min(float(pm25), 500.4))
    bands = [(0.0, 12.0, 0, 50), (12.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 150.4, 151, 200), (150.5, 250.4, 201, 300), (250.5, 500.4, 301, 500)]
    for low, high, aqi_low, aqi_high in bands:
        if value <= high:
            return round((aqi_high - aqi_low) / (high - low) * (value - low) + aqi_low, 1)
    return 500.0

def _aqi_category(aqi: float) -> str:
    return "Good" if aqi <= 50 else "Moderate" if aqi <= 100 else "Unhealthy for sensitive groups" if aqi <= 150 else "Unhealthy"
@router.get("", response_model=list[LocationResponse])
async def list_locations(city: str | None = None, db: AsyncSession = Depends(get_db)):
    query = select(Location).order_by(Location.name)
    if city: query = query.where(Location.city.ilike(f"%{city}%"))
    return (await db.execute(query)).scalars().all()
@router.post("", response_model=LocationResponse, status_code=201)
async def create_location(payload: LocationCreate, current=Depends(require_admin), db: AsyncSession = Depends(get_db)):
    location = Location(**payload.model_dump())
    db.add(location)
    await db.flush()
    add_audit_event(db, current[1], action="location.create", resource_type="location", resource_id=location.id, details={"city": location.city})
    await db.commit()
    await db.refresh(location)
    return location

@router.post("/me/custom", response_model=SavedLocationResponse, status_code=201)
async def create_custom_location(payload: LocationCreate, current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    location = Location(**payload.model_dump())
    db.add(location)
    await db.flush()
    db.add(SavedLocation(user_id=current[1].id, location_id=location.id, is_default=True))
    await db.commit()
    await db.refresh(location)
    return SavedLocationResponse(location=location)

@router.put("/me", response_model=SavedLocationResponse)
async def save_location(payload: SavedLocationRequest, current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    user = current[1]
    location = await db.get(Location, payload.location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    saved = (await db.execute(select(SavedLocation).where(SavedLocation.user_id == user.id, SavedLocation.location_id == location.id))).scalars().first()
    if not saved:
        saved = SavedLocation(user_id=user.id, location_id=location.id, is_default=True)
        db.add(saved); await db.commit()
    return SavedLocationResponse(location=location)

@router.get("/me/saved", response_model=list[LocationResponse])
async def saved_locations(current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    query = select(Location).join(SavedLocation, SavedLocation.location_id == Location.id).where(SavedLocation.user_id == current[1].id).order_by(Location.name)
    return (await db.execute(query)).scalars().all()

@router.delete("/me/{location_id}", status_code=204)
async def remove_saved_location(location_id: int, current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(SavedLocation).where(SavedLocation.user_id == current[1].id, SavedLocation.location_id == location_id))
    await db.commit()

@router.get("/{location_id}/air-quality/current", response_model=AirQualityResponse)
async def current_air_quality(location_id: int, db: AsyncSession = Depends(get_db)):
    reading = (await db.execute(select(AirQualityReading).where(AirQualityReading.location_id == location_id).order_by(AirQualityReading.recorded_at.desc()))).scalars().first()
    location = await db.get(Location, location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    if reading:
        live = {"aqi": reading.aqi, "pm25": reading.pm25, "recorded_at": reading.recorded_at, "source": "database reading"}
    else:
        live = await fetch_live_air_quality(location.latitude, location.longitude)
        if not live:
            raise HTTPException(status_code=503, detail="Live air-quality data is temporarily unavailable")
    category = _aqi_category(live["aqi"])
    observed_at = as_utc(live["recorded_at"])
    freshness = classify_freshness(observed_at, datetime.now(timezone.utc))
    if freshness is None:
        raise HTTPException(status_code=503, detail={"status": "unavailable", "reason": "air_quality_data_too_old", "observed_at": observed_at})
    return AirQualityResponse(location_id=location_id, aqi=live["aqi"], category=category, pm25=live["pm25"], observed_at=observed_at, source=live["source"], freshness=freshness)

@router.get("/{location_id}/forecast", response_model=ForecastResponse)
async def forecast(location_id: int, hours: int = 6, model: str | None = Query(default=None), db: AsyncSession = Depends(get_db), artifact=Depends(get_artifact), registry=Depends(get_registry)):
    reading = (await db.execute(select(AirQualityReading).where(AirQualityReading.location_id == location_id).order_by(AirQualityReading.recorded_at.desc()))).scalars().first()
    location = await db.get(Location, location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    if reading:
        current_pm25, current_aqi = reading.pm25, reading.aqi
    else:
        live = await fetch_live_air_quality(location.latitude, location.longitude)
        if not live:
            raise HTTPException(status_code=503, detail="Forecast unavailable while live air-quality data is unavailable")
        current_pm25, current_aqi = live["pm25"], live["aqi"]
    hours = max(1, min(hours, 24))
    now = datetime.now(timezone.utc)
    selected = registry.resolve(model)
    features = artifact.features
    row = {feature: None for feature in features}
    row.update({"location_id": location.id, "latitude": location.latitude, "longitude": location.longitude, "pm25": current_pm25, "aqi": current_aqi, "hour": now.hour, "day_of_week": now.weekday(), "month": now.month, "hour_sin": math.sin(2 * math.pi * now.hour / 24), "hour_cos": math.cos(2 * math.pi * now.hour / 24), "pm25_lag_1": current_pm25, "pm25_lag_3": current_pm25, "pm25_roll_6": current_pm25})
    items = []
    for index in range(1, hours + 1):
        forecast_time = now + timedelta(hours=index)
        row["hour"] = forecast_time.hour
        row["day_of_week"] = forecast_time.weekday()
        row["month"] = forecast_time.month
        row["hour_sin"] = math.sin(2 * math.pi * forecast_time.hour / 24)
        row["hour_cos"] = math.cos(2 * math.pi * forecast_time.hour / 24)
        try:
            values, selected = registry.predict(model, pd.DataFrame([row]))
        except ModelSelectionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        prediction = float(values[0])
        forecast_aqi = _pm25_to_aqi(prediction)
        await log_prediction(db, prediction_type="forecast", location_id=location_id, data_timestamp=now, generated_at=now, prediction=prediction, horizon="next_hour", forecast_step=index, model=selected.name, model_version=selected.version, target=artifact.status.target)
        items.append(ForecastItem(valid_at=forecast_time, aqi=forecast_aqi, pm25=prediction, category=_aqi_category(forecast_aqi)))
    return ForecastResponse(location_id=location_id, generated_at=now, model=selected.name, model_version=selected.version, items=items)
