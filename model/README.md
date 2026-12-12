# BreatheSafe Bangladesh model package

This package is the modular rewrite of `breathesafebangladesh-project.ipynb`. It keeps the notebook's core behavior:

- merges the Bangladesh AQI, Dhaka daily weather, Dhaka hourly air-quality and Bangladesh hourly AQI training sources;
- keeps `CAMS-BD-test` completely unseen during training;
- creates hourly lag/rolling/time features and a next-step PM2.5 target;
- uses chronological train/validation/test splits;
- exports the LightGBM production contract required by the API;
- predicts unseen CAMS rows to `cams_unseen_predictions.csv` without creating Parquet files.

## Run

From the repository root, with the model dependencies installed:

```powershell
python -m model.cli train
python -m model.cli predict-cams
```

Optional paths:

```powershell
$env:BREATHESAFE_DATA_ROOT = "dataset"
$env:BREATHESAFE_MODEL_OUTPUT = "results/model"
```

The production artifact directory contains:

```text
lightgbm_model.txt
imputer.pkl
scaler.pkl
feature_schema.json
model_metadata.json
```

The unseen evaluation directory contains only CSV and metadata:

```text
cams_unseen_predictions.csv
prediction_metadata.json
```

`CAMS-BD-test` has no confirmed `target_pm25_next` label in the notebook, so its output is inference only. It must not be reported with MAE/RMSE/R².
