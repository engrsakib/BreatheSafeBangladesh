from fastapi import APIRouter, HTTPException, Request
router = APIRouter(tags=["health"])
@router.get("/health")
async def health(): return {"status": "ok"}

@router.get("/health/live")
async def liveness(): return {"status": "ok"}

@router.get("/health/ready")
async def readiness(request: Request):
    loader = getattr(request.app.state, "artifact_loader", None)
    if loader is None or loader.status is None:
        raise HTTPException(status_code=503, detail={"status": "not_ready", "reason": "model_artifacts_unavailable"})
    status = loader.status
    return {"status": "ready", "model": {"model": status.model, "model_version": status.model_version, "target": status.target, "feature_count": status.feature_count, "training_rows": status.training_rows, "seed": status.seed}}
