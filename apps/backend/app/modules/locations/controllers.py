from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import Location
from .schemas import LocationCreate, LocationResponse

router = APIRouter(prefix="/locations", tags=["locations"])
@router.get("", response_model=list[LocationResponse])
async def list_locations(city: str | None = None, db: AsyncSession = Depends(get_db)):
    query = select(Location).order_by(Location.name)
    if city: query = query.where(Location.city.ilike(f"%{city}%"))
    return (await db.execute(query)).scalars().all()
@router.post("", response_model=LocationResponse, status_code=201)
async def create_location(payload: LocationCreate, db: AsyncSession = Depends(get_db)):
    location = Location(**payload.model_dump()); db.add(location); await db.commit(); await db.refresh(location); return location
