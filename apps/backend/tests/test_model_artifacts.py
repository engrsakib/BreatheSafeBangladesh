import json
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("lightgbm")

from app.core.model_artifacts import ArtifactLoader, ArtifactValidationError, configured_artifact_dir


REPO_ROOT = Path(__file__).resolve().parents[3]
ARTIFACT_DIR = REPO_ROOT / "results" / "breathesafe_outputs" / "production_model"

pytestmark = pytest.mark.skipif(
    not ARTIFACT_DIR.is_dir(),
    reason="production artifacts are deployment inputs and are not checked into source control",
)


def test_configured_artifact_dir_discovers_repository_artifacts(monkeypatch):
    monkeypatch.delenv("MODEL_ARTIFACT_DIR", raising=False)
    assert configured_artifact_dir() == ARTIFACT_DIR


def test_production_artifacts_load_and_predict():
    artifact = ArtifactLoader(ARTIFACT_DIR)
    status = artifact.load()

    assert status.model.lower() == "lightgbm"
    assert status.feature_count == 23
    frame = pd.DataFrame([{name: 0.0 for name in artifact.features}])
    assert len(artifact.predict(frame)) == 1


def test_metadata_feature_order_mismatch_fails(tmp_path):
    for source in ARTIFACT_DIR.iterdir():
        (tmp_path / source.name).write_bytes(source.read_bytes())

    metadata_path = tmp_path / "model_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["features"] = list(reversed(metadata["features"]))
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")

    with pytest.raises(ArtifactValidationError, match="Feature order mismatch"):
        ArtifactLoader(tmp_path).load()
