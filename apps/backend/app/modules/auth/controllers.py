import hashlib
import os
import secrets
import time
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import GuestCredential, SavedLocation, Session, User
from .dependencies import SESSION_COOKIE, _hash, get_current_session
from .schemas import AuthResponse, GuestCodeRequest, GuestCreateResponse, GuestUserResponse, MeResponse

router = APIRouter(prefix="/auth", tags=["auth"])
SESSION_DAYS = 14
_login_attempts: dict[str, list[float]] = {}

def _allow_login(key: str) -> bool:
    now = time.time()
    recent = [stamp for stamp in _login_attempts.get(key, []) if now - stamp < 900]
    if len(recent) >= 10:
        _login_attempts[key] = recent
        return False
    recent.append(now)
    _login_attempts[key] = recent
    return True

def _new_code() -> str:
    return "".join(str(secrets.randbelow(10)) for _ in range(16))

def _new_token() -> str:
    return secrets.token_urlsafe(32)

def _expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)

def _user(user: User) -> GuestUserResponse:
    return GuestUserResponse(id=user.id, role=user.role, auth_type=user.auth_type)

def _set_cookie(response: Response, token: str, expires: datetime) -> None:
    response.set_cookie(SESSION_COOKIE, token, httponly=True, secure=os.getenv("COOKIE_SECURE", "false").lower() == "true", samesite="lax", expires=expires, max_age=SESSION_DAYS * 86400, path="/")

@router.post("/guest", response_model=GuestCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_guest(response: Response, db: AsyncSession = Depends(get_db)):
    code = _new_code()
    user = User(role="guest", auth_type="guest", status="active")
    db.add(user)
    await db.flush()
    db.add(GuestCredential(user_id=user.id, code_hash=_hash(code), code_last4=code[-4:]))
    token = _new_token(); expires = _expiry()
    db.add(Session(user_id=user.id, token_hash=_hash(token), expires_at=expires))
    await db.commit(); await db.refresh(user)
    _set_cookie(response, token, expires)
    return GuestCreateResponse(user=_user(user), guest_code=code, code_display=f"{code[:4]} {code[4:8]} {code[8:12]} {code[12:]}", session_expires_at=expires)

@router.post("/guest/login", response_model=AuthResponse)
async def login_guest(payload: GuestCodeRequest, response: Response, db: AsyncSession = Depends(get_db)):
    from fastapi import HTTPException
    if not _allow_login(payload.guest_code[:4]):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    result = await db.execute(select(GuestCredential, User).join(User, User.id == GuestCredential.user_id).where(GuestCredential.code_hash == _hash(payload.guest_code)))
    row = result.first(); now = datetime.now(timezone.utc)
    if not row or row[0].revoked_at is not None or (row[0].expires_at and row[0].expires_at <= now) or row[1].status != "active":
        raise HTTPException(status_code=401, detail="Invalid guest code")
    token = _new_token(); expires = _expiry()
    row[0].last_used_at = now; row[1].last_seen_at = now
    db.add(Session(user_id=row[1].id, token_hash=_hash(token), expires_at=expires))
    await db.commit(); _set_cookie(response, token, expires)
    return AuthResponse(user=_user(row[1]), session_expires_at=expires)

@router.get("/me", response_model=MeResponse)
async def me(current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    session, user = current
    saved = (await db.execute(select(SavedLocation).where(SavedLocation.user_id == user.id).order_by(SavedLocation.is_default.desc(), SavedLocation.created_at))).scalars().first()
    return MeResponse(user=_user(user), saved_location_id=saved.location_id if saved else None, session_expires_at=session.expires_at)

@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response, current=Depends(get_current_session), db: AsyncSession = Depends(get_db)):
    current[0].revoked_at = datetime.now(timezone.utc)
    await db.commit(); response.delete_cookie(SESSION_COOKIE, path="/")
