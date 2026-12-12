from datetime import datetime
from pydantic import BaseModel, Field

class GuestCodeRequest(BaseModel):
    guest_code: str = Field(min_length=16, max_length=16, pattern=r"^[0-9]{16}$")

class GuestUserResponse(BaseModel):
    id: int
    role: str
    auth_type: str

class GuestCreateResponse(BaseModel):
    user: GuestUserResponse
    guest_code: str
    code_display: str
    session_expires_at: datetime

class AuthResponse(BaseModel):
    user: GuestUserResponse
    session_expires_at: datetime

class MeResponse(BaseModel):
    user: GuestUserResponse
    saved_location_id: int | None = None
    session_expires_at: datetime
