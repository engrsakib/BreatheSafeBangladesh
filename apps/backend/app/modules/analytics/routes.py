from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import AirQualityReading, PredictionLog, SavedLocation, User
from app.modules.auth.dependencies import require_admin

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/overview")
async def overview(db: AsyncSession = Depends(get_db), _=Depends(require_admin)):
    users = (await db.execute(select(func.count(User.id)))).scalar_one()
    predictions = (await db.execute(select(func.count(PredictionLog.id)))).scalar_one()
    saved = (await db.execute(select(func.count(SavedLocation.id)))).scalar_one()
    readings = (await db.execute(select(func.count(AirQualityReading.id)))).scalar_one()
    return {"users": users, "predictions": predictions, "saved_locations": saved, "current_readings": readings}
