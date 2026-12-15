# BreatheSafe Bangladesh

<p align="center">
  <strong>বাংলাদেশের জন্য বুদ্ধিমান Air Quality Intelligence Platform</strong><br />
  Current AQI · Historical Context · Explainable Forecasts · Safer Decisions
</p>

<p align="center">
  <a href="https://github.com/engrsakib/BreatheSafeBangladesh"><img src="https://img.shields.io/badge/status-active-success?style=flat-square" alt="Project status" /></a>
  <a href="https://github.com/engrsakib/BreatheSafeBangladesh/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="MIT License" /></a>
  <a href="https://nextjs.org/"><img src="https://img.shields.io/badge/Next.js-15-black?style=flat-square&logo=next.js" alt="Next.js" /></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-API-009688?style=flat-square&logo=fastapi" alt="FastAPI" /></a>
  <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker" /></a>
</p>

> BreatheSafe Bangladesh helps families, schools, clinics and workplaces understand air quality and make safer daily decisions.

Bangladesh-focused air-quality intelligence for families, schools, clinics and workplaces. BreatheSafe combines current observations, historical context and explainable short-horizon forecasts for safer daily decisions.

Repository: [github.com/engrsakib/BreatheSafeBangladesh](https://github.com/engrsakib/BreatheSafeBangladesh)

## Developer

**Md. Nazmus Sakib**
Founder and Lead Developer
[engrsakib.com](https://engrsakib.com)

## Product promise

```text
Choose a location → Current AQI → Next-hour forecast
→ Risk explanation → Action recommendation → Alerts
```

Measured values, provider data, ML predictions and historical context are kept separate. BreatheSafe is not a government warning replacement and does not provide medical diagnosis.

## Technology

<p align="center"><a href="https://skillicons.dev"><img src="https://skillicons.dev/icons?i=nextjs,react,ts,python,fastapi,postgres,redis,docker,git,github&perline=10" alt="Technology icons" /></a></p>

| Layer | Technology |
|---|---|
| User/Admin web | Next.js 15, React 19, TypeScript |
| API | FastAPI, Uvicorn, Pydantic |
| Database | PostgreSQL 16, pgvector, async SQLAlchemy |
| Migrations | Alembic |
| Cache | Redis |
| ML | LightGBM production; RF/GRU/LSTM/TCN research models |
| Knowledge assistant | Ollama + pgvector |
| Infrastructure | Docker Compose |

## Open-source contribution

Issues, documentation improvements, tests and feature proposals are welcome. Please keep pull requests focused, add tests where practical, and never commit secrets or private datasets.

## Repository

```text
apps/frontend/       Next.js user web and admin dashboard
apps/backend/        FastAPI, models, routes and migrations
model/               Training, preprocessing and inference modules
results/             Local datasets and model artifacts; not committed
plan/BUSINESS_PLAN.md Customer, revenue, pilot and safety plan
docker-compose.yml   Production-like local stack
```

## File map

### Frontend

| Responsibility | File |
|---|---|
| User dashboard orchestration | [`apps/frontend/components/dashboard-client.tsx`](apps/frontend/components/dashboard-client.tsx) |
| Location search, district/upazila picker and map | [`apps/frontend/components/location-picker.tsx`](apps/frontend/components/location-picker.tsx) |
| Historical AQI chart | [`apps/frontend/components/historical-air-chart.tsx`](apps/frontend/components/historical-air-chart.tsx) |
| RAG knowledge assistant | [`apps/frontend/components/rag-assistant.tsx`](apps/frontend/components/rag-assistant.tsx) |
| Guest login panel | [`apps/frontend/components/auth-panel.tsx`](apps/frontend/components/auth-panel.tsx) |
| Admin operations and model comparison UI | [`apps/frontend/components/admin/admin-control-panel.tsx`](apps/frontend/components/admin/admin-control-panel.tsx) |
| Dashboard layout styles | [`apps/frontend/app/dashboard/dashboard.css`](apps/frontend/app/dashboard/dashboard.css) |
| Dashboard overrides and assistant styles | [`apps/frontend/app/dashboard/dashboard-overrides.css`](apps/frontend/app/dashboard/dashboard-overrides.css) |
| Bangladesh curated places | [`apps/frontend/data/bangladesh-places.ts`](apps/frontend/data/bangladesh-places.ts) |

### Backend

| Responsibility | File |
|---|---|
| FastAPI application, CORS, routers and Swagger metadata | [`apps/backend/app/main.py`](apps/backend/app/main.py) |
| SQLAlchemy models | [`apps/backend/app/models.py`](apps/backend/app/models.py) |
| Async database engine | [`apps/backend/app/db.py`](apps/backend/app/db.py) |
| Artifact loading and production LightGBM contract | [`apps/backend/app/core/model_artifacts.py`](apps/backend/app/core/model_artifacts.py) |
| Model selection and inference registry | [`apps/backend/app/core/model_registry.py`](apps/backend/app/core/model_registry.py) |
| RF/GRU/LSTM/TCN validation registry | [`apps/backend/app/core/research_model_registry.py`](apps/backend/app/core/research_model_registry.py) |
| Shared feature schema and sequence loaders | [`apps/backend/app/core/sequence_models.py`](apps/backend/app/core/sequence_models.py) |
| Guest-code auth and session cookies | [`apps/backend/app/modules/auth/controllers.py`](apps/backend/app/modules/auth/controllers.py) |
| Auth dependencies and admin protection | [`apps/backend/app/modules/auth/dependencies.py`](apps/backend/app/modules/auth/dependencies.py) |
| Current AQI, forecast and saved locations | [`apps/backend/app/modules/locations/controllers.py`](apps/backend/app/modules/locations/controllers.py) |
| Historical API and current-vs-history comparison | [`apps/backend/app/modules/locations/history.py`](apps/backend/app/modules/locations/history.py) |
| Prediction endpoints and logging | [`apps/backend/app/modules/predictions/controllers.py`](apps/backend/app/modules/predictions/controllers.py) |
| Feature row builder and recommendation score | [`apps/backend/app/modules/predictions/feature_builder.py`](apps/backend/app/modules/predictions/feature_builder.py) |
| Alert subscriptions | [`apps/backend/app/modules/alerts/routes.py`](apps/backend/app/modules/alerts/routes.py) |
| Admin analytics | [`apps/backend/app/modules/analytics/routes.py`](apps/backend/app/modules/analytics/routes.py) |
| Admin data health | [`apps/backend/app/modules/admin_ops/routes.py`](apps/backend/app/modules/admin_ops/routes.py) |
| Ollama RAG service and citations | [`apps/backend/app/modules/rag/service.py`](apps/backend/app/modules/rag/service.py) |
| RAG query and admin re-index API | [`apps/backend/app/modules/rag/routes.py`](apps/backend/app/modules/rag/routes.py) |
| Initial location/admin seed | [`apps/backend/app/seed.py`](apps/backend/app/seed.py) |
| Default RAG document seed | [`apps/backend/app/seed_rag_documents.py`](apps/backend/app/seed_rag_documents.py) |

### Model package

| Responsibility | File |
|---|---|
| Training orchestration | [`model/pipeline.py`](model/pipeline.py) |
| Dataset loading and harmonisation | [`model/data_loader.py`](model/data_loader.py) |
| Hourly/daily features and chronological split | [`model/features.py`](model/features.py) |
| Leakage-safe tabular preprocessing | [`model/preprocessing.py`](model/preprocessing.py) |
| LightGBM, Random Forest and PyTorch training | [`model/training.py`](model/training.py) |
| GRU, LSTM and TCN definitions | [`model/torch_models.py`](model/torch_models.py) |
| Artifact persistence | [`model/artifacts.py`](model/artifacts.py) |
| CAMS unseen inference | [`model/inference.py`](model/inference.py) |
| Typed pipeline settings | [`model/config.py`](model/config.py) |
| Reproducibility and seeding | [`model/reproducibility.py`](model/reproducibility.py) |
| Modular architecture rules | [`model/ARCHITECTURE.md`](model/ARCHITECTURE.md) |

### Database and tests

| Responsibility | Location |
|---|---|
| Alembic migrations | [`apps/backend/migrations/versions`](apps/backend/migrations/versions) |
| Backend tests | [`apps/backend/tests`](apps/backend/tests) |
| Frontend API contract tests | [`apps/frontend/tests/api-contract.test.mjs`](apps/frontend/tests/api-contract.test.mjs) |
| Business and rollout plan | [`plan/BUSINESS_PLAN.md`](plan/BUSINESS_PLAN.md) |

The file map describes ownership, not a claim that every listed workstream is production-complete. External station onboarding, payment processing, customer validation and legal approval remain separate release gates.

## Docker runbook

```powershell
cd "E:\@AIML\project\BreatheSafeBangladesh"
copy .env.example .env
pnpm.cmd docker:up
```

The command builds the stack, starts services, applies migrations and prints status.

- User web: http://localhost:3005
- Admin dashboard: http://localhost:3006/admin
- API docs: http://localhost:4010/docs
- ReDoc: http://localhost:4010/redoc
- OpenAPI schema: http://localhost:4010/openapi.json
- Readiness: http://localhost:4010/api/v1/health/ready

Open `/docs` to test every API interactively. For protected endpoints, first call
`POST /api/v1/auth/guest` or `POST /api/v1/auth/guest/login`; Swagger keeps the
HTTP-only session cookie for subsequent requests in the same browser.

```powershell
pnpm.cmd docker:logs
pnpm.cmd docker:down
docker compose ps
docker compose run --rm backend alembic upgrade head
```

Do not run local `pnpm dev` while Docker owns ports 3005 and 3006.

## Environment

```env
API_PORT=4010
WEB_PORT=3005
ADMIN_PORT=3006
NEXT_PUBLIC_API_URL=http://localhost:4010
MODEL_ARTIFACT_DIR=/app/model-artifacts/production_model
```

Keep `.env`, API keys, session secrets and model artifacts out of Git.

## Model policy

LightGBM is the default production model. Random Forest, GRU, LSTM and TCN are research models exposed only after artifact, feature-order, preprocessing and smoke validation. Persistence is a baseline. An unavailable selected model must return an explicit error; it must never silently fall back to another model.

## Core API

```text
GET  /api/v1/health/ready
POST /api/v1/auth/guest
POST /api/v1/auth/guest/login
GET  /api/v1/auth/me
POST /api/v1/auth/logout
GET  /api/v1/locations
GET  /api/v1/locations/{id}/air-quality/current
GET  /api/v1/locations/{id}/forecast?model=lightgbm&hours=6
GET  /api/v1/locations/{id}/forecast-comparison
GET  /api/v1/locations/{id}/air-quality/history
GET  /api/v1/models/registry
GET  /api/v1/rag/health
POST /api/v1/rag/query
```

## Trust and safety

Every observation or prediction should expose source, location/station, timestamp, timezone, unit, freshness, model version, horizon, confidence and measured/predicted status. RAG answers require citations and must not invent live measurements, predictions or medical diagnoses.

## Readiness workstreams

Feature construction, confidence/recommendations, authentication hardening, RAG UI, alerts, analytics, admin data-health and QA/Docker release are tracked in [plan/BUSINESS_PLAN.md](plan/BUSINESS_PLAN.md). Payment, real station onboarding, customer interviews and legal approval require external inputs and are not falsely marked complete here.

## Verification

```powershell
pnpm.cmd --dir apps/frontend exec tsc --noEmit
pnpm.cmd build
docker compose config
docker compose ps
```

The release gate requires migrations, model artifacts, authentication, authorization, API/browser smoke tests and Docker startup to pass together.

See [plan/BUSINESS_PLAN.md](plan/BUSINESS_PLAN.md) for customer validation, Dhaka pilot design, pricing, alerts, analytics, safety/legal requirements and rollout.

## License

Released under the [MIT License](LICENSE). A copy is also kept in [`lichance/LICENSE`](lichance/LICENSE).
