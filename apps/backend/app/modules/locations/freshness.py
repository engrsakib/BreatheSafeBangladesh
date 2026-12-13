from datetime import datetime, timezone
from typing import Literal

Freshness = Literal["fresh", "stale"]


def as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def classify_freshness(observed_at: datetime, now: datetime, *, fresh_minutes: int = 60, unavailable_minutes: int = 360) -> Freshness | None:
    age_minutes = max(0, (as_utc(now) - as_utc(observed_at)).total_seconds() / 60)
    if age_minutes > unavailable_minutes:
        return None
    return "fresh" if age_minutes <= fresh_minutes else "stale"
