from __future__ import annotations

import json
from pathlib import Path

import joblib


def save_production_artifacts(model, preprocessor, output_dir: Path, target: str, seed: int, training_rows: int) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    model.booster_.save_model(str(output_dir / 'lightgbm_model.txt'))
    joblib.dump(preprocessor.imputer, output_dir / 'imputer.pkl')
    joblib.dump(preprocessor.scaler, output_dir / 'scaler.pkl')
    (output_dir / 'feature_schema.json').write_text(json.dumps(preprocessor.feature_names, indent=2), encoding='utf-8')
    metadata = {'model': 'lightgbm', 'seed': seed, 'target': target, 'lookback': 1, 'training_rows': training_rows, 'features': preprocessor.feature_names}
    (output_dir / 'model_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')


def load_feature_schema(artifact_dir: Path) -> list[str]:
    return json.loads((artifact_dir / 'feature_schema.json').read_text(encoding='utf-8'))


__all__ = ['load_feature_schema', 'save_production_artifacts']
