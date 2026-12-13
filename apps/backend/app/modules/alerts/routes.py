from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import AlertSubscription
from app.modules.auth.dependencies import get_current_session

router = APIRouter(prefix="/alerts", tags=["alerts"])

class AlertInput(BaseModel):
    location_id: int
    threshold_aqi: float = Field(default=100, ge=1, le=500)
    channel: str = Field(default="browser", pattern="^(browser|email)$")

@router.get("")
async def list_alerts(current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    user = current[1]
    rows = (await db.execute(select(AlertSubscription).where(AlertSubscription.user_id == user.id).order_by(AlertSubscription.created_at.desc()))).scalars().all()
    return [{"id": row.id, "location_id": row.location_id, "threshold_aqi": row.threshold_aqi, "enabled": row.enabled, "channel": row.channel} for row in rows]

@router.post("", status_code=201)
async def create_alert(payload: AlertInput, current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    user = current[1]
    existing = (await db.execute(select(AlertSubscription).where(AlertSubscription.user_id == user.id, AlertSubscription.location_id == payload.location_id))).scalar_one_or_none()
    if existing:
        existing.threshold_aqi, existing.channel, existing.enabled = payload.threshold_aqi, payload.channel, True
        row = existing
    else:
        row = AlertSubscription(user_id=user.id, **payload.model_dump())
        db.add(row)
    await db.commit(); await db.refresh(row)
    return {"id": row.id, "location_id": row.location_id, "threshold_aqi": row.threshold_aqi, "enabled": row.enabled, "channel": row.channel}

@router.delete("/{alert_id}", status_code=204)
async def delete_alert(alert_id: int, current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(AlertSubscription).where(AlertSubscription.id == alert_id, AlertSubscription.user_id == current[1].id))).scalar_one_or_none()
    if not row: raise HTTPException(status_code=404, detail="Alert not found")
    await db.delete(row); await db.commit()
