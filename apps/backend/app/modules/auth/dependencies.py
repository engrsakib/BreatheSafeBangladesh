import hashlib
import os
from datetime import datetime, timezone
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import Session, User

SESSION_COOKIE = "breathesafe_session"

def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

async def get_current_session(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE), db: AsyncSession = Depends(get_db)) -> tuple[Session, User]:
    if not session_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    result = await db.execute(select(Session, User).join(User, User.id == Session.user_id).where(Session.token_hash == _hash(session_token)))
    row = result.first()
    now = datetime.now(timezone.utc)
    if not row or row[0].revoked_at is not None or row[0].expires_at <= now or row[1].status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    row[0].last_seen_at = now
    row[1].last_seen_at = now
    await db.commit()
    return row[0], row[1]

async def require_guest(current=Depends(get_current_session)) -> tuple[Session, User]:
    if current[1].role not in {"guest", "user", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return current

async def require_admin(current=Depends(get_current_session)) -> tuple[Session, User]:
    if current[1].role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current
