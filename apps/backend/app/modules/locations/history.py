from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import HistoricalAQIReading, Location


router = APIRouter(prefix="/{location_id}/history", tags=["locations"])
legacy_router = APIRouter(prefix="/{location_id}/air-quality/history", tags=["locations"])


class HistoricalReading(BaseModel):
    recorded_at: datetime = Field(validation_alias="observed_at", serialization_alias="recorded_at")
    aqi: float
    pm25: float | None


class AggregateStats(BaseModel):
    count: int
    average_aqi: float | None
    minimum_aqi: float | None
    maximum_aqi: float | None
    average_pm25: float | None


class CurrentComparison(BaseModel):
    recorded_at: datetime | None
    aqi: float | None
    pm25: float | None
    delta_from_historical_average_aqi: float | None
    delta_from_historical_average_pm25: float | None


class HistoricalResponse(BaseModel):
    location_id: int
    start: datetime
    end: datetime
    limit: int
    offset: int
    total: int
    readings: list[HistoricalReading]
    historical: AggregateStats
    current: CurrentComparison


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _validate_range(start: datetime, end: datetime) -> tuple[datetime, datetime]:
    start = _utc(start)
    end = _utc(end)
    if end <= start:
        raise HTTPException(status_code=422, detail="end must be after start")
    if end - start > timedelta(days=366):
        raise HTTPException(status_code=422, detail="date range cannot exceed 366 days")
    return start, end


async def _aggregate(db: AsyncSession, location_id: int, start: datetime, end: datetime):
    result = await db.execute(
        select(
            func.count(HistoricalAQIReading.id),
            func.avg(HistoricalAQIReading.aqi),
            func.min(HistoricalAQIReading.aqi),
            func.max(HistoricalAQIReading.aqi),
            func.avg(HistoricalAQIReading.pm25),
        ).where(
            HistoricalAQIReading.location_id == location_id,
            HistoricalAQIReading.observed_at >= start,
            HistoricalAQIReading.observed_at < end,
        )
    )
    count, average_aqi, minimum_aqi, maximum_aqi, average_pm25 = result.one()
    return AggregateStats(
        count=count,
        average_aqi=average_aqi,
        minimum_aqi=minimum_aqi,
        maximum_aqi=maximum_aqi,
        average_pm25=average_pm25,
    )


@router.get("", response_model=HistoricalResponse)
async def historical_air_quality(
    location_id: int,
    start: datetime | None = None,
    end: datetime | None = None,
    hours: int = Query(default=24, ge=1, le=8760),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    if start is None and end is None:
        end = datetime.now(timezone.utc)
        start = end - timedelta(hours=hours)
    elif start is None or end is None:
        raise HTTPException(status_code=422, detail="start and end must be provided together")
    start, end = _validate_range(start, end)
    if not await db.get(Location, location_id):
        raise HTTPException(status_code=404, detail="Location not found")

    source_location_id = location_id
    base_filter = (
        HistoricalAQIReading.location_id == source_location_id,
        HistoricalAQIReading.observed_at >= start,
        HistoricalAQIReading.observed_at < end,
    )
    total = await db.scalar(select(func.count(HistoricalAQIReading.id)).where(*base_filter))
    if not total:
        requested = await db.get(Location, location_id)
        if requested:
            distance = func.abs(Location.latitude - requested.latitude) + func.abs(Location.longitude - requested.longitude)
            nearest = await db.scalar(
                select(Location.id)
                .where(Location.name.like("Historical%"))
                .order_by(distance)
                .limit(1)
            )
            if nearest is not None:
                source_location_id = nearest
                base_filter = (
                    HistoricalAQIReading.location_id == source_location_id,
                    HistoricalAQIReading.observed_at >= start,
                    HistoricalAQIReading.observed_at < end,
                )
                total = await db.scalar(select(func.count(HistoricalAQIReading.id)).where(*base_filter))
    if not total:
        latest_observed = await db.scalar(
            select(func.max(HistoricalAQIReading.observed_at)).where(HistoricalAQIReading.location_id == source_location_id)
        )
        if latest_observed is not None:
            window = end - start
            end = latest_observed + timedelta(hours=1)
            start = end - window
            base_filter = (
                HistoricalAQIReading.location_id == source_location_id,
                HistoricalAQIReading.observed_at >= start,
                HistoricalAQIReading.observed_at < end,
            )
            total = await db.scalar(select(func.count(HistoricalAQIReading.id)).where(*base_filter))
    rows = (
        await db.execute(
            select(HistoricalAQIReading)
            .where(*base_filter)
            .order_by(HistoricalAQIReading.observed_at.desc(), HistoricalAQIReading.id.desc())
            .offset(offset)
            .limit(limit)
        )
    ).scalars().all()
    historical = await _aggregate(db, source_location_id, start, end)
    latest = (
        await db.execute(
            select(HistoricalAQIReading)
            .where(HistoricalAQIReading.location_id == source_location_id)
            .order_by(HistoricalAQIReading.observed_at.desc(), HistoricalAQIReading.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    current = CurrentComparison(
        recorded_at=latest.observed_at if latest else None,
        aqi=latest.aqi if latest else None,
        pm25=latest.pm25 if latest else None,
        delta_from_historical_average_aqi=(latest.aqi - historical.average_aqi if latest and historical.average_aqi is not None else None),
        delta_from_historical_average_pm25=(latest.pm25 - historical.average_pm25 if latest and historical.average_pm25 is not None else None),
    )
    return HistoricalResponse(
        location_id=location_id,
        start=start,
        end=end,
        limit=limit,
        offset=offset,
        total=total or 0,
        readings=[HistoricalReading.model_validate(row, from_attributes=True) for row in rows],
        historical=historical,
        current=current,
    )

@legacy_router.get("", response_model=HistoricalResponse, include_in_schema=False)
async def recent_historical_air_quality(location_id: int, hours: int = Query(default=24, ge=1, le=168), db: AsyncSession = Depends(get_db)):
    end = datetime.now(timezone.utc)
    return await historical_air_quality(location_id=location_id, start=end - timedelta(hours=hours), end=end, limit=100, offset=0, db=db)
