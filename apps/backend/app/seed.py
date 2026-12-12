import asyncio
from datetime import datetime, timezone
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Location, User, AirQualityReading

async def seed():
    async with SessionLocal() as session:
        if not (await session.execute(select(Location))).scalars().first():
            location = Location(name="Banani Campus", city="Dhaka", latitude=23.7937, longitude=90.4066)
            session.add_all([location, User(email="admin@breathesafe.bd", role="admin")])
            await session.flush()
            session.add(AirQualityReading(location_id=location.id, aqi=96, pm25=34.2, recorded_at=datetime.now(timezone.utc).replace(tzinfo=None)))
            await session.commit()

if __name__ == "__main__": asyncio.run(seed())
