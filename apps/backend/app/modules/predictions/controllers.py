from datetime import datetime, timezone
import pandas as pd
from fastapi import APIRouter, Depends
from app.core.model_artifacts import ArtifactLoader
from app.db import get_db
from app.modules.predictions.logging import log_prediction
from sqlalchemy.ext.asyncio import AsyncSession
from .dependencies import get_artifact
from .schemas import HourlyPredictionRequest, PredictionResponse


router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post("/hourly", response_model=PredictionResponse)
async def predict_hourly(payload: HourlyPredictionRequest, artifact: ArtifactLoader = Depends(get_artifact), db: AsyncSession = Depends(get_db)):
    frame = pd.DataFrame([payload.features]).reindex(columns=artifact.features)
    prediction = float(artifact.predict(frame)[0])
    status = artifact.status
    generated_at = datetime.now(timezone.utc)
    await log_prediction(db, prediction_type="hourly", location_id=payload.location_id, data_timestamp=payload.data_timestamp, generated_at=generated_at, prediction=prediction, horizon="next_hour", model=status.model, model_version=status.model_version, target=status.target)
    return PredictionResponse(location_id=payload.location_id, prediction=prediction, model=status.model, model_version=status.model_version, generated_at=generated_at, data_timestamp=payload.data_timestamp)
