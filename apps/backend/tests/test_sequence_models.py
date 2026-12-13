from pathlib import Path

import numpy as np
import pytest

from app.core.sequence_models import load_sequence_models


ROOT = Path(__file__).resolve().parents[3]
CHECKPOINTS = ROOT / "results" / "breathesafe_outputs" / "model_artifacts"
PREPROCESSOR = ROOT / "results" / "breathesafe_outputs" / "production_model"


@pytest.mark.skipif(not CHECKPOINTS.is_dir(), reason="neural checkpoints are deployment inputs")
def test_sequence_checkpoints_load_and_predict():
    loaders = load_sequence_models(CHECKPOINTS, PREPROCESSOR)
    assert set(loaders) == {"gru", "lstm", "tcn"}
    for loader in loaders.values():
        result = loader.predict(np.zeros((2, 24, 23), dtype=np.float32))
        assert result.shape == (2,)
        assert np.isfinite(result).all()
