from fastapi import APIRouter, Depends, Request
from app.modules.auth.dependencies import require_admin
from app.modules.predictions.dependencies import get_artifact
from .metrics import configured_comparison_report, load_comparison
from .registry import router as registry_router

router = APIRouter(prefix="/models", tags=["models"])
router.include_router(registry_router)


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


@router.get("/research", dependencies=[Depends(require_admin)])
async def research_model_registry(request: Request):
    registry = request.app.state.research_model_registry
    items = [registry.as_dict(status) for status in registry.statuses()]
    return {
        "items": items,
        "ready": sum(item["status"] == "ready" for item in items),
        "total": len(items),
        "fallback": None,
        "message": "Each model reports its own validation result; unavailable models are never replaced silently.",
    }


@router.get("/research/{model_name}", dependencies=[Depends(require_admin)])
async def research_model_status(model_name: str, request: Request):
    registry = request.app.state.research_model_registry
    return registry.as_dict(registry.get(model_name))
