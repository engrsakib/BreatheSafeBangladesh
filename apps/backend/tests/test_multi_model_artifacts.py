from pathlib import Path

import pytest

pytest.importorskip("torch")

from app.core.feature_preprocessing import FeatureContractError, SharedFeaturePreprocessor
from app.core.multi_model_artifacts import ModelArtifactCatalog


ROOT = Path(__file__).resolve().parents[3]
PRODUCTION = ROOT / "results" / "breathesafe_outputs" / "production_model"
CATALOG = ROOT / "results" / "breathesafe_outputs" / "model_artifacts"


@pytest.mark.skipif(not PRODUCTION.is_dir() or not CATALOG.is_dir(), reason="model artifacts are deployment inputs")
def test_shared_preprocessor_has_one_feature_contract():
    preprocessor = SharedFeaturePreprocessor(PRODUCTION)
    rows = [dict.fromkeys(preprocessor.features, 0.0) for _ in range(24)]
    assert preprocessor.transform_tabular(rows[:1]).shape == (1, len(preprocessor.features))
    assert preprocessor.transform_sequence(rows).shape == (1, 24, len(preprocessor.features))


@pytest.mark.skipif(not PRODUCTION.is_dir() or not CATALOG.is_dir(), reason="model artifacts are deployment inputs")
def test_all_non_production_models_validate_and_smoke_predict():
    catalog = ModelArtifactCatalog(CATALOG, PRODUCTION)
    for name in ("random_forest", "gru", "lstm", "tcn"):
        artifact = catalog.get(name)
        rows = [dict.fromkeys(artifact.preprocessor.features, 0.0)] * (artifact.status.lookback or 1)
        assert artifact.predict(rows).shape == (1,)


def test_sequence_contract_rejects_wrong_length():
    if not PRODUCTION.is_dir():
        pytest.skip("model artifacts are deployment inputs")
    preprocessor = SharedFeaturePreprocessor(PRODUCTION)
    with pytest.raises(FeatureContractError, match="exactly 24"):
        preprocessor.transform_sequence([dict.fromkeys(preprocessor.features, 0.0)])
