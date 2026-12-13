from datetime import datetime, timezone
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.model_artifacts import ArtifactLoader
from app.db import get_db
from app.modules.predictions.logging import log_prediction
from sqlalchemy.ext.asyncio import AsyncSession
from .dependencies import get_artifact
from app.core.model_registry import ModelSelectionError, get_registry
from .schemas import HourlyPredictionRequest, PredictionResponse


router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post("/hourly", response_model=PredictionResponse)
async def predict_hourly(payload: HourlyPredictionRequest, model: str | None = Query(default=None), artifact: ArtifactLoader = Depends(get_artifact), registry=Depends(get_registry), db: AsyncSession = Depends(get_db)):
    if model and payload.model and model.lower() != payload.model.lower():
        raise HTTPException(status_code=400, detail="Query model and body model must match")
    selected = model or payload.model
    frame = pd.DataFrame([payload.features])
    try:
        values, registered = registry.predict(selected, frame)
    except ModelSelectionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    prediction = float(values[0])
    status = artifact.status
    generated_at = datetime.now(timezone.utc)
    await log_prediction(db, prediction_type="hourly", location_id=payload.location_id, data_timestamp=payload.data_timestamp, generated_at=generated_at, prediction=prediction, horizon="next_hour", model=status.model, model_version=status.model_version, target=status.target)
    return PredictionResponse(location_id=payload.location_id, prediction=prediction, model=registered.name, model_version=registered.version, generated_at=generated_at, data_timestamp=payload.data_timestamp, source=f"BreatheSafe {registered.name} {registered.kind} model")
