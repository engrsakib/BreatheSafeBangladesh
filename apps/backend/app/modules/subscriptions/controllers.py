from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Coupon, CouponRedemption, Plan, Subscription
from app.modules.auth.dependencies import get_current_session


router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


class PlanResponse(BaseModel):
    code: str
    name: str
    description: str
    active: bool


class SubscriptionResponse(BaseModel):
    plan: PlanResponse
    status: str
    current_period_start: datetime
    current_period_end: datetime


class CouponRedeemRequest(BaseModel):
    code: str = Field(min_length=1, max_length=40)


class CouponRedeemResponse(BaseModel):
    redeemed: bool
    idempotent: bool
    subscription: SubscriptionResponse


async def _free_plan(db: AsyncSession) -> Plan:
    plan = await db.scalar(select(Plan).where(Plan.code == "free", Plan.active.is_(True)))
    if plan is None:
        raise HTTPException(status_code=503, detail="Free plan is not configured")
    return plan


def _subscription_response(subscription: Subscription, plan: Plan) -> SubscriptionResponse:
    return SubscriptionResponse(
        plan=PlanResponse(code=plan.code, name=plan.name, description=plan.description, active=plan.active),
        status=subscription.status,
        current_period_start=subscription.current_period_start,
        current_period_end=subscription.current_period_end,
    )


@router.get("/plans", response_model=list[PlanResponse], dependencies=[Depends(get_current_session)])
async def list_plans(db: AsyncSession = Depends(get_db)):
    plans = (await db.execute(select(Plan).where(Plan.active.is_(True)).order_by(Plan.id))).scalars().all()
    return [PlanResponse(code=plan.code, name=plan.name, description=plan.description, active=plan.active) for plan in plans]


@router.get("/me", response_model=SubscriptionResponse)
async def my_subscription(current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    row = (
        await db.execute(
            select(Subscription, Plan).join(Plan, Plan.id == Subscription.plan_id).where(Subscription.user_id == current[1].id)
        )
    ).first()
    if row:
        return _subscription_response(row[0], row[1])
    now = datetime.now(timezone.utc)
    free = await _free_plan(db)
    return SubscriptionResponse(
        plan=PlanResponse(code=free.code, name=free.name, description=free.description, active=free.active),
        status="active",
        current_period_start=now,
        current_period_end=datetime.max.replace(tzinfo=timezone.utc),
    )


@router.post("/coupons/redeem", response_model=CouponRedeemResponse)
async def redeem_coupon(payload: CouponRedeemRequest, current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    code = payload.code.strip().upper()
    now = datetime.now(timezone.utc)
    coupon = await db.scalar(select(Coupon).where(Coupon.code == code).with_for_update())
    if coupon is None:
        raise HTTPException(status_code=404, detail="Coupon not found or no longer available")

    existing = await db.scalar(
        select(CouponRedemption).where(CouponRedemption.coupon_id == coupon.id, CouponRedemption.user_id == current[1].id)
    )
    if existing:
        row = (await db.execute(select(Subscription, Plan).join(Plan, Plan.id == Subscription.plan_id).where(Subscription.id == existing.subscription_id))).first()
        if row is None:
            raise HTTPException(status_code=409, detail="Coupon redemption has no subscription")
        return CouponRedeemResponse(redeemed=True, idempotent=True, subscription=_subscription_response(row[0], row[1]))

    if not coupon.active or coupon.valid_from > now or (coupon.valid_until and coupon.valid_until <= now):
        raise HTTPException(status_code=404, detail="Coupon not found or no longer available")

    if coupon.max_redemptions is not None and coupon.redemption_count >= coupon.max_redemptions:
        raise HTTPException(status_code=409, detail="Coupon redemption limit reached")
    plan = await db.get(Plan, coupon.plan_id)
    if plan is None or not plan.active:
        raise HTTPException(status_code=409, detail="Coupon plan is unavailable")

    subscription = await db.scalar(select(Subscription).where(Subscription.user_id == current[1].id).with_for_update())
    period_start = now
    period_end = now + timedelta(days=coupon.duration_days)
    if subscription:
        subscription.plan_id = plan.id
        subscription.status = "active"
        subscription.current_period_start = period_start
        subscription.current_period_end = period_end
    else:
        subscription = Subscription(user_id=current[1].id, plan_id=plan.id, status="active", current_period_start=period_start, current_period_end=period_end)
        db.add(subscription)
        await db.flush()
    coupon.redemption_count += 1
    db.add(CouponRedemption(coupon_id=coupon.id, user_id=current[1].id, subscription_id=subscription.id))
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Coupon redemption conflicted with another request") from exc
    await db.refresh(subscription)
    return CouponRedeemResponse(redeemed=True, idempotent=False, subscription=_subscription_response(subscription, plan))
