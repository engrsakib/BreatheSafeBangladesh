from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import os
from typing import Any, Protocol

import httpx


class StationProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class StationObservation:
    station_id: str
    recorded_at: datetime
    pm25: float
    aqi: float


class StationProvider(Protocol):
    name: str

    async def fetch(self, station_id: str) -> list[StationObservation]:
        ...


def _timestamp(value: Any) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise StationProviderError("station observation recorded_at must be an ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise StationProviderError("station observation recorded_at is not valid ISO-8601") from exc
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def _finite_number(value: Any, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise StationProviderError(f"station observation {field} must be numeric") from exc
    if number != number or number in {float("inf"), float("-inf")}:
        raise StationProviderError(f"station observation {field} must be finite")
    if number < 0:
        raise StationProviderError(f"station observation {field} cannot be negative")
    return number


def _parse_observation(item: Any, requested_station_id: str) -> StationObservation:
    if not isinstance(item, dict):
        raise StationProviderError("station provider observations must be JSON objects")
    station_id = item.get("station_id", requested_station_id)
    if not isinstance(station_id, str) or not station_id.strip():
        raise StationProviderError("station observation station_id is required")
    if station_id != requested_station_id:
        raise StationProviderError("station provider returned an observation for a different station")
    return StationObservation(
        station_id=station_id,
        recorded_at=_timestamp(item.get("recorded_at")),
        pm25=_finite_number(item.get("pm25"), "pm25"),
        aqi=_finite_number(item.get("aqi"), "aqi"),
    )


class ConfiguredStationProvider:
    name = "configured_station_source"

    def __init__(self, url: str, api_key: str | None = None):
        self.url = url
        self.api_key = api_key

    async def fetch(self, station_id: str) -> list[StationObservation]:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(self.url, params={"station_id": station_id}, headers=headers)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise StationProviderError(f"station provider request failed: {exc}") from exc

        observations = payload.get("observations") if isinstance(payload, dict) else None
        if not isinstance(observations, list):
            raise StationProviderError("station provider response must contain an observations list")
        return [_parse_observation(item, station_id) for item in observations]


def configured_station_provider() -> StationProvider:
    url = os.getenv("STATION_SOURCE_URL")
    if not url:
        raise StationProviderError("STATION_SOURCE_URL is not configured; station ingestion is disabled")
    return ConfiguredStationProvider(url, os.getenv("STATION_SOURCE_API_KEY"))
