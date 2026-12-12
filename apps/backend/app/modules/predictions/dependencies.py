from fastapi import HTTPException, Request
from app.core.model_artifacts import ArtifactLoader


def get_artifact(request: Request) -> ArtifactLoader:
    artifact = getattr(request.app.state, "artifact_loader", None)
    if artifact is None or artifact.status is None:
        raise HTTPException(status_code=503, detail="Prediction model is not ready")
    return artifact
