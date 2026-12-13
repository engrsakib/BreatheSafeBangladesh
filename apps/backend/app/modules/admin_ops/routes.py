from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import AirQualityReading, PredictionLog
from app.modules.auth.dependencies import require_admin

router = APIRouter(prefix="/admin/ops", tags=["admin-operations"])

@router.get("/data-health")
async def data_health(request: Request, db: AsyncSession = Depends(get_db), _=Depends(require_admin)):
    latest = (await db.execute(select(func.max(AirQualityReading.recorded_at)))).scalar_one()
    prediction_count = (await db.execute(select(func.count(PredictionLog.id)))).scalar_one()
    age = None
    if latest:
        latest = latest.replace(tzinfo=timezone.utc) if latest.tzinfo is None else latest
        age = round((datetime.now(timezone.utc) - latest).total_seconds() / 60, 1)
    ready = getattr(getattr(request.app, "state", None), "artifact_loader", None)
    return {"status": "healthy" if age is not None and age <= 180 else "degraded", "latest_reading": latest, "age_minutes": age, "prediction_logs": prediction_count, "model_ready": bool(ready and ready.status)}
