from datetime import datetime, timezone
import pandas as pd
from fastapi import APIRouter, Depends
from app.core.model_artifacts import ArtifactLoader
from .dependencies import get_artifact
from .schemas import HourlyPredictionRequest, PredictionResponse


router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post("/hourly", response_model=PredictionResponse)
async def predict_hourly(payload: HourlyPredictionRequest, artifact: ArtifactLoader = Depends(get_artifact)):
    frame = pd.DataFrame([payload.features]).reindex(columns=artifact.features)
    prediction = float(artifact.predict(frame)[0])
    status = artifact.status
    return PredictionResponse(location_id=payload.location_id, prediction=prediction, model=status.model, model_version=status.model_version, generated_at=datetime.now(timezone.utc), data_timestamp=payload.data_timestamp)
