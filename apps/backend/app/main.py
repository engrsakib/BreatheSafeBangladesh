import os
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.modules.health.controllers import router as health_router
from app.modules.locations.controllers import router as locations_router
from app.modules.auth.controllers import router as auth_router

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3005,http://localhost:3006").split(",")
    if origin.strip()
]

app = FastAPI(title="BreatheSafe Bangladesh API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(health_router, prefix="/api/v1")
app.include_router(locations_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")

@app.get("/", include_in_schema=False)
async def root():
    return {"service": "BreatheSafe Bangladesh", "docs": "/docs"}
