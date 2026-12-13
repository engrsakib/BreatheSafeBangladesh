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

app = FastAPI(title="BreatheSafe Bangladesh API", version="0.1.0", lifespan=lifespan)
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
    return {"service": "BreatheSafe Bangladesh", "docs": "/docs"}
