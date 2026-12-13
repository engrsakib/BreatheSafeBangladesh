import os
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.modules.health.controllers import router as health_router
from app.modules.locations.controllers import router as locations_router
from app.modules.locations.ingestion import router as station_ingestion_router
from app.modules.auth.controllers import router as auth_router
from app.modules.predictions.controllers import router as predictions_router
from app.modules.models.controllers import router as models_router
from app.modules.subscriptions.controllers import router as subscriptions_router
from app.core.model_artifacts import ArtifactLoader, configured_artifact_dir
from app.core.model_registry import ModelRegistry
from app.core.research_model_registry import ResearchModelRegistry
from app.modules.rag.routes import router as rag_router
from app.modules.analytics.routes import router as analytics_router
from app.modules.admin_ops.routes import router as admin_ops_router
from app.modules.alerts.routes import router as alerts_router

@asynccontextmanager
async def lifespan(application: FastAPI):
    loader = ArtifactLoader(configured_artifact_dir())
    loader.load()
    application.state.artifact_loader = loader
    research_registry = ResearchModelRegistry()
    research_registry.load_all()
    application.state.research_model_registry = research_registry
    application.state.model_registry = ModelRegistry(loader, research_registry)
    yield

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3005,http://localhost:3006").split(",")
    if origin.strip()
]

tags_metadata = [
    {"name": "health", "description": "Liveness, readiness and runtime health checks."},
    {"name": "auth", "description": "Guest-code authentication and secure session lifecycle."},
    {"name": "locations", "description": "Bangladesh locations, saved places and current air quality."},
    {"name": "predictions", "description": "Validated model inference and prediction logging."},
    {"name": "models", "description": "Model registry, validation and comparison operations."},
    {"name": "alerts", "description": "AQI threshold alert subscriptions."},
    {"name": "rag", "description": "Cited knowledge assistant and admin document indexing."},
    {"name": "analytics", "description": "Admin-only product usage summaries."},
    {"name": "admin-operations", "description": "Admin-only data freshness and runtime health."},
]

app = FastAPI(
    title="BreatheSafe Bangladesh API",
    summary="Bangladesh-focused air-quality forecasting and decision support API",
    description=(
        "Use this API to inspect current observations, historical context, validated model forecasts, "
        "recommendations, alerts and cited air-quality knowledge. Live measurements and predictions are "
        "always kept separate from RAG knowledge answers."
    ),
    version="1.0.0",
    openapi_tags=tags_metadata,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(health_router, prefix="/api/v1")
app.include_router(locations_router, prefix="/api/v1")
app.include_router(station_ingestion_router, prefix="/api/v1/locations")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(predictions_router, prefix="/api/v1")
app.include_router(models_router, prefix="/api/v1")
app.include_router(rag_router, prefix="/api/v1")
app.include_router(subscriptions_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(admin_ops_router, prefix="/api/v1")
app.include_router(alerts_router, prefix="/api/v1")

@app.get("/", include_in_schema=False)
async def root():
    return {
        "service": "BreatheSafe Bangladesh API",
        "version": app.version,
        "status": "online",
        "developer": "Md. Nazmus Sakib",
        "developer_url": "https://engrsakib.com",
        "documentation": {
            "swagger_ui": "/docs",
            "redoc": "/redoc",
            "openapi_schema": "/openapi.json",
        },
        "quick_checks": {
            "health": "/api/v1/health",
            "readiness": "/api/v1/health/ready",
        },
    }
