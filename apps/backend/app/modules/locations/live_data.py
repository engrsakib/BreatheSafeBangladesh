from datetime import datetime, timezone
import httpx

async def fetch_live_air_quality(latitude: float, longitude: float) -> dict | None:
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    params = {"latitude": latitude, "longitude": longitude, "current": "pm2_5,us_aqi", "timezone": "UTC", "forecast_days": 1}
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            current = response.json().get("current", {})
            if current.get("pm2_5") is None or current.get("us_aqi") is None:
                return None
            return {"pm25": float(current["pm2_5"]), "aqi": float(current["us_aqi"]), "recorded_at": datetime.now(timezone.utc), "source": "Open-Meteo CAMS"}
    except (httpx.HTTPError, ValueError, TypeError):
        return None
