from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model_artifacts import ArtifactLoader, ArtifactValidationError
from app.db import get_db
from app.models import ModelRegistryEntry
from app.modules.auth.audit import add_audit_event
from app.modules.auth.dependencies import require_admin
from app.modules.predictions.dependencies import get_artifact

router = APIRouter(prefix="/registry", tags=["model-registry"])


def _safe_artifact_path(value: str) -> Path:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    candidate = candidate.resolve()
    configured = Path(__import__("os").environ.get("MODEL_ARTIFACT_ROOT", "results/breathesafe_outputs")).expanduser()
    if not configured.is_absolute():
        configured = Path.cwd() / configured
    root = configured.resolve()
    if candidate != root and root not in candidate.parents:
        raise ArtifactValidationError("Artifact path is outside MODEL_ARTIFACT_ROOT")
    return candidate


class ModelRegistration(BaseModel):
    model_key: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{1,79}$")
    display_name: str = Field(min_length=2, max_length=120)
    family: str = Field(min_length=2, max_length=40)
    artifact_path: str = Field(min_length=1, max_length=500)
    target: str = Field(min_length=1, max_length=120)
    metadata: dict = Field(default_factory=dict)
    comparison_metrics: dict | None = None


def _serialize(item: ModelRegistryEntry) -> dict:
    return {
        "model_key": item.model_key,
        "display_name": item.display_name,
        "family": item.family,
        "artifact_path": item.artifact_path,
        "target": item.target,
        "lifecycle_status": item.lifecycle_status,
        "validation_status": item.validation_status,
        "validation_error": item.validation_error,
        "metadata": item.metadata_json or {},
        "comparison_metrics": item.comparison_metrics,
        "is_active": item.is_active,
        "validated_at": item.validated_at,
        "activated_at": item.activated_at,
    }


@router.get("", dependencies=[Depends(require_admin)])
async def list_registry(db: AsyncSession = Depends(get_db), artifact=Depends(get_artifact)):
    rows = (await db.execute(select(ModelRegistryEntry).order_by(ModelRegistryEntry.display_name))).scalars().all()
    items = [_serialize(row) for row in rows]
    runtime_key = "lightgbm-production"
    if not any(item["model_key"] == runtime_key for item in items):
        items.insert(0, {
            "model_key": runtime_key,
            "display_name": "LightGBM production",
            "family": "lightgbm",
            "artifact_path": artifact.status.artifact_dir,
            "target": artifact.status.target,
            "lifecycle_status": "active",
            "validation_status": "passed",
            "validation_error": None,
            "metadata": {"model_version": artifact.status.model_version, "feature_count": artifact.status.feature_count},
            "comparison_metrics": None,
            "is_active": True,
            "validated_at": None,
            "activated_at": None,
        })
    return {"items": items, "active_model": next((item["model_key"] for item in items if item["is_active"]), None)}


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
async def register_model(payload: ModelRegistration, db: AsyncSession = Depends(get_db), current=Depends(require_admin)):
    if (await db.execute(select(ModelRegistryEntry).where(ModelRegistryEntry.model_key == payload.model_key))).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Model key is already registered")
    entry = ModelRegistryEntry(
        model_key=payload.model_key,
        display_name=payload.display_name,
        family=payload.family,
        artifact_path=payload.artifact_path,
        target=payload.target,
        metadata_json=payload.metadata,
        comparison_metrics=payload.comparison_metrics,
    )
    db.add(entry)
    add_audit_event(db, current[1], action="model_registered", resource_type="model", resource_id=payload.model_key)
    await db.commit()
    await db.refresh(entry)
    return _serialize(entry)


@router.post("/{model_key}/validate", dependencies=[Depends(require_admin)])
async def validate_model(model_key: str, db: AsyncSession = Depends(get_db), current=Depends(require_admin)):
    entry = (await db.execute(select(ModelRegistryEntry).where(ModelRegistryEntry.model_key == model_key))).scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Model is not registered")
    now = datetime.now(timezone.utc)
    try:
        loader = ArtifactLoader(_safe_artifact_path(entry.artifact_path))
        runtime = loader.load()
        if runtime.target != entry.target:
            raise ArtifactValidationError("Artifact target does not match registry target")
        entry.validation_status = "passed"
        entry.lifecycle_status = "validated"
        entry.validation_error = None
        entry.validated_at = now
    except (ArtifactValidationError, OSError, ValueError) as exc:
        entry.validation_status = "failed"
        entry.lifecycle_status = "rejected"
        entry.validation_error = str(exc)[:2000]
        entry.validated_at = now
    add_audit_event(db, current[1], action="model_validated", resource_type="model", resource_id=model_key, details={"status": entry.validation_status})
    await db.commit()
    await db.refresh(entry)
    return _serialize(entry)


@router.post("/{model_key}/activate", dependencies=[Depends(require_admin)])
async def activate_model(model_key: str, db: AsyncSession = Depends(get_db), current=Depends(require_admin)):
    entry = (await db.execute(select(ModelRegistryEntry).where(ModelRegistryEntry.model_key == model_key))).scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Model is not registered")
    if entry.validation_status != "passed" or entry.lifecycle_status != "validated":
        raise HTTPException(status_code=409, detail="Only a successfully validated model can be activated")
    if entry.family.lower() != "lightgbm":
        raise HTTPException(status_code=409, detail="This runtime supports LightGBM activation only")
    try:
        ArtifactLoader(_safe_artifact_path(entry.artifact_path)).load()
    except Exception as exc:
        raise HTTPException(status_code=409, detail=f"Activation smoke test failed: {exc}") from exc
    now = datetime.now(timezone.utc)
    await db.execute(update(ModelRegistryEntry).values(is_active=False, lifecycle_status="validated").where(ModelRegistryEntry.is_active.is_(True)))
    entry.is_active = True
    entry.lifecycle_status = "active"
    entry.activated_at = now
    add_audit_event(db, current[1], action="model_activated", resource_type="model", resource_id=model_key, details={"requires_runtime_reload": True})
    await db.commit()
    await db.refresh(entry)
    return {**_serialize(entry), "runtime_reload_required": True}
