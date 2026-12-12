from datetime import datetime, timedelta, timezone
import math
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import AirQualityReading, Location, SavedLocation
from app.modules.auth.dependencies import get_current_session, require_admin
from app.modules.predictions.dependencies import get_artifact
from .schemas import AirQualityResponse, ForecastItem, ForecastResponse, LocationCreate, LocationResponse, SavedLocationRequest, SavedLocationResponse

router = APIRouter(prefix="/locations", tags=["locations"])
@router.get("", response_model=list[LocationResponse])
async def list_locations(city: str | None = None, db: AsyncSession = Depends(get_db)):
    query = select(Location).order_by(Location.name)
    if city: query = query.where(Location.city.ilike(f"%{city}%"))
    return (await db.execute(query)).scalars().all()
@router.post("", response_model=LocationResponse, status_code=201, dependencies=[Depends(require_admin)])
async def create_location(payload: LocationCreate, db: AsyncSession = Depends(get_db)):
    location = Location(**payload.model_dump()); db.add(location); await db.commit(); await db.refresh(location); return location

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
    if not reading:
        raise HTTPException(status_code=404, detail="Air quality reading not found")
    category = "Good" if reading.aqi <= 50 else "Moderate" if reading.aqi <= 100 else "Unhealthy for sensitive groups" if reading.aqi <= 150 else "Unhealthy"
    observed_at = reading.recorded_at.replace(tzinfo=timezone.utc) if reading.recorded_at.tzinfo is None else reading.recorded_at
    age_minutes = max(0, (datetime.now(timezone.utc) - observed_at).total_seconds() / 60)
    freshness = "fresh" if age_minutes <= 60 else "stale" if age_minutes <= 360 else "unavailable"
    return AirQualityResponse(location_id=location_id, aqi=reading.aqi, category=category, pm25=reading.pm25, observed_at=observed_at, source="seeded reading", freshness=freshness)

@router.get("/{location_id}/forecast", response_model=ForecastResponse)
async def forecast(location_id: int, hours: int = 6, db: AsyncSession = Depends(get_db), artifact=Depends(get_artifact)):
    reading = (await db.execute(select(AirQualityReading).where(AirQualityReading.location_id == location_id).order_by(AirQualityReading.recorded_at.desc()))).scalars().first()
    if not reading:
        raise HTTPException(status_code=404, detail="Forecast unavailable for this location")
    hours = max(1, min(hours, 24))
    now = datetime.now(timezone.utc)
    location = await db.get(Location, location_id)
    row = {feature: None for feature in artifact.features}
    row.update({"location_id": location.id, "latitude": location.latitude, "longitude": location.longitude, "pm25": reading.pm25, "aqi": reading.aqi, "hour": now.hour, "day_of_week": now.weekday(), "month": now.month, "hour_sin": math.sin(2 * math.pi * now.hour / 24), "hour_cos": math.cos(2 * math.pi * now.hour / 24), "pm25_lag_1": reading.pm25, "pm25_lag_3": reading.pm25, "pm25_roll_6": reading.pm25})
    prediction = float(artifact.predict(pd.DataFrame([row]))[0])
    category = "Good" if reading.aqi <= 50 else "Moderate" if reading.aqi <= 100 else "Unhealthy for sensitive groups" if reading.aqi <= 150 else "Unhealthy"
    items = [ForecastItem(valid_at=now + timedelta(hours=index), aqi=reading.aqi, pm25=prediction, category=category) for index in range(1, hours + 1)]
    return ForecastResponse(location_id=location_id, generated_at=now, model=artifact.status.model, model_version=artifact.status.model_version, items=items)
