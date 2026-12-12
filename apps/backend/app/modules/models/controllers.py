from fastapi import APIRouter, Depends
from app.modules.predictions.dependencies import get_artifact

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
async def active_model(artifact=Depends(get_artifact)):
    status = artifact.status
    return {"items": [{"model": status.model, "model_version": status.model_version, "target": status.target, "feature_count": status.feature_count, "training_rows": status.training_rows, "seed": status.seed, "status": "active"}]}


@router.get("/comparison")
async def model_comparison(artifact=Depends(get_artifact)):
    status = artifact.status
    return {"active_model": status.model, "active_model_version": status.model_version, "metrics_available": False, "items": [], "message": "Comparison metrics are not bundled into the serving image."}
