from fastapi import APIRouter, Depends
from app.modules.auth.dependencies import require_admin
from app.modules.predictions.dependencies import get_artifact
from .metrics import configured_comparison_report, load_comparison

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", dependencies=[Depends(require_admin)])
async def active_model(artifact=Depends(get_artifact)):
    status = artifact.status
    return {"items": [{"model": status.model, "model_version": status.model_version, "target": status.target, "feature_count": status.feature_count, "training_rows": status.training_rows, "seed": status.seed, "status": "active"}]}


@router.get("/comparison", dependencies=[Depends(require_admin)])
async def model_comparison(artifact=Depends(get_artifact)):
    status = artifact.status
    report_path = configured_comparison_report(artifact.artifact_dir)
    items, error = load_comparison(report_path)
    return {"active_model": status.model, "active_model_version": status.model_version, "metrics_available": bool(items), "items": items, "source": report_path.name, "health": "ok" if items else "unavailable", "message": error or "Verified multi-seed validation metrics."}
