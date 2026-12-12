# Production model architecture

```text
model/
├── core/          cross-cutting concerns and reproducibility
├── config/        typed runtime configuration
├── data/          source adapters and dataset contracts
├── features/      feature engineering and sequence construction
├── preprocessing/ leakage-safe fit/transform logic
├── models/        LightGBM, Random Forest, GRU, LSTM and TCN definitions
├── training/      training loops and model fitting
├── evaluation/    metrics and comparison reports
├── artifacts/     versioned model/scaler/schema persistence
├── inference/     online artifact loading and CAMS batch inference
├── pipelines/     reproducible train and inference workflows
└── interfaces/    CLI and future service adapters
```

Dependency direction:

```text
interfaces → pipelines → {data, features, preprocessing, models, training, evaluation, artifacts}
inference  → {artifacts, preprocessing}
core/config are shared foundations only
```

Rules:

1. Data loaders never train models.
2. Feature engineering never reads environment variables.
3. Preprocessors are fitted on training data only.
4. Model modules do not write files directly.
5. Artifact persistence is centralized in `artifacts/`.
6. Inference never imports notebook state.
7. CAMS-BD-test remains outside all training paths.
8. Production outputs use CSV only for unseen predictions.

The flat modules remain as compatibility facades until all application imports migrate to the bounded packages. New code should import from the package directories, for example:

```python
from model.config.settings import PipelineConfig
from model.data.loaders import load_training_frames
from model.pipelines.training import train_production_model
from model.inference.service import LightGBMArtifact
```
