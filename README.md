# BreatheSafe Bangladesh

Air-quality intelligence for schools and clinics in Bangladesh. This Docker-first monorepo starts from the project root.

## Technology stack

| Layer | Technology |
|---|---|
| Web and admin UI | Next.js 15, React 19, TypeScript |
| API | FastAPI, Uvicorn, Python 3.12 |
| Data access | SQLAlchemy 2 async ORM, asyncpg |
| Database | PostgreSQL 16 with pgvector image |
| Migrations | Alembic |
| Configuration | Pydantic settings and `.env` |
| Infrastructure | Docker Compose |
| ML workspace | Jupyter Notebook scaffold |

## Repository structure

```text
apps/frontend/         Next.js user UI and /admin dashboard
apps/backend/          FastAPI, models, migrations and seed
model/                 AQI modelling notebook
docker-compose.yml     Root-level complete local stack
package.json           Root commands
```

## Requirements

- Docker Desktop with Compose
- Node.js 22+ and pnpm 10+

## Run

```powershell
cd "E:\@AIML\project\BreatheSafeBangladesh"
copy .env.example .env
pnpm install
pnpm docker:up
```

The root `.env` is local-only and ignored by Git. Change `POSTGRES_PASSWORD` and `JWT_SECRET` outside local development.

## Commands

```powershell
pnpm dev            # run user web on 3005 and admin on 3006
pnpm build          # production build for the frontend
pnpm infra:up       # start only Postgres/pgvector, Redis and Ollama
pnpm ollama:pull    # download the free llama3.2:3b local model
pnpm docker:up       # build and start all services
pnpm docker:down     # stop services, keep database volume
pnpm docker:logs     # follow logs
docker compose up --build
```

For the local-development architecture, keep web/admin running with `pnpm dev` and start only infrastructure with `pnpm infra:up`. Ollama is available at `http://localhost:11434`; the default free local model is `llama3.2:3b`. PostgreSQL uses pgvector for the RAG retrieval store.

## Local URLs

- User web: http://localhost:3005
- Admin dashboard: http://localhost:3006/admin
- API root: http://localhost:4000
- Swagger UI: http://localhost:4000/docs
- ReDoc: http://localhost:4000/redoc
- Health: http://localhost:4000/api/v1/health

## API

```text
GET  /api/v1/health
GET  /api/v1/locations
GET  /api/v1/locations?city=Dhaka
POST /api/v1/locations
```

```powershell
curl.exe -X POST http://localhost:8000/api/v1/locations `
  -H "Content-Type: application/json" `
  -d '{"name":"Gulshan Clinic","city":"Dhaka","latitude":23.79,"longitude":90.41}'
```

## Database and migrations

The backend runs `alembic upgrade head`, then seeds `users`, `locations` and `air_quality_readings` on startup. Schema changes go through Alembic; `create_all()` is not used.

```powershell
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
```

## ML notebook

`model/breathe_safe_model.ipynb` contains the dataset contract and planned workflow for harmonisation, leakage-safe splitting, AQI forecasting and external evaluation.

## Troubleshooting

If ports `3000`, `8000` or `5432` are busy, stop the conflicting process or change host ports in the root `docker-compose.yml`. To recreate the local database (deletes its data):

```powershell
docker compose down -v
pnpm docker:up
```

The backend startup logs print the frontend, admin and Swagger URLs.

## ML model portfolio — Version 2

The product will train and compare nine models using the same leakage-safe feature pipeline:

1. Persistence baseline
2. LightGBM regression
3. LightGBM AQI classifier
4. Random Forest
5. GRU
6. LSTM
7. TCN
8. Temporal Fusion Transformer
9. STGCN/DCRNN for multi-city forecasting

The dashboard will let a user choose a model and compare multiple predictions, risk categories, confidence spread and ensemble output. Model artifacts are stored outside Git under `model/artifacts/<model_name>/`.

## Kaggle GPU training

Use Kaggle for GPU-heavy training while keeping the canonical code in this repository.

1. Open a Kaggle Notebook and enable `GPU T4` or `P100`.
2. Upload the harmonized training Parquet files and the project training code.
3. Run the common training entry point for all nine model configurations.
4. Save one artifact folder per model with the model file, scaler, feature schema, label encoder and `metrics.json`.
5. Download the Kaggle Notebook Output into `model/artifacts/`.
6. Run the unseen CAMS-BD test separately; do not use it for feature selection or tuning.

Expected artifact layout:

```text
model/artifacts/
├── lightgbm_regressor/
├── lightgbm_classifier/
├── random_forest/
├── gru/
├── lstm/
├── tcn/
├── temporal_fusion_transformer/
└── stgcn/
```

The notebook is for experiments and reporting. Cleaning, harmonization and feature engineering remain reusable project code so local Docker inference and Kaggle training use the same transformations.

The implementation will use clear project-specific code and documentation that the project owner can review and explain. It will not make misleading authorship or concealment claims.
