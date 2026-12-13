from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import AirQualityReading, Location
from app.modules.auth.dependencies import require_admin
from app.modules.auth.audit import add_audit_event
from .station_data import StationProviderError, configured_station_provider


router = APIRouter(prefix="/{location_id}/ingestion", tags=["locations"])


class StationIngestionRequest(BaseModel):
    station_id: str = Field(min_length=1, max_length=120)


class StationIngestionResponse(BaseModel):
    location_id: int
    station_id: str
    provider: str
    received: int
    inserted: int
    skipped_existing: int


@router.post("/station", response_model=StationIngestionResponse)
async def ingest_station_data(
    location_id: int,
    payload: StationIngestionRequest,
    current=Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    if not await db.get(Location, location_id):
        raise HTTPException(status_code=404, detail="Location not found")
    try:
        provider = configured_station_provider()
        observations = await provider.fetch(payload.station_id)
    except StationProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    inserted = 0
    skipped_existing = 0
    for observation in observations:
        exists = await db.scalar(
            select(AirQualityReading.id).where(
                AirQualityReading.location_id == location_id,
                AirQualityReading.source_station_id == observation.station_id,
                AirQualityReading.recorded_at == observation.recorded_at,
            )
        )
        if exists is not None:
            skipped_existing += 1
            continue
        db.add(
            AirQualityReading(
                location_id=location_id,
                aqi=observation.aqi,
                pm25=observation.pm25,
                recorded_at=observation.recorded_at,
                source=provider.name,
                source_station_id=observation.station_id,
                ingested_at=datetime.now(timezone.utc),
            )
        )
        inserted += 1
    try:
        add_audit_event(
            db,
            current[1],
            action="station.ingest",
            resource_type="location",
            resource_id=location_id,
            details={"station_id": payload.station_id, "provider": provider.name, "received": len(observations), "inserted": inserted},
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Station observations conflicted with an existing ingestion") from exc
    return StationIngestionResponse(
        location_id=location_id,
        station_id=payload.station_id,
        provider=provider.name,
        received=len(observations),
        inserted=inserted,
        skipped_existing=skipped_existing,
    )
