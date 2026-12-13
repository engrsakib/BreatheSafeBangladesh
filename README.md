# BreatheSafe Bangladesh

Bangladesh-focused air-quality intelligence for families, schools, clinics and workplaces. BreatheSafe combines current observations, historical context and explainable short-horizon forecasts for safer daily decisions.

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

## Repository

```text
apps/frontend/       Next.js user web and admin dashboard
apps/backend/        FastAPI, models, routes and migrations
model/               Training, preprocessing and inference modules
results/             Local datasets and model artifacts; not committed
BUSINESS_PLAN.md     Customer, revenue, pilot and safety plan
docker-compose.yml   Production-like local stack
```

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

Feature construction, confidence/recommendations, authentication hardening, RAG UI, alerts, analytics, admin data-health and QA/Docker release are tracked in [BUSINESS_PLAN.md](BUSINESS_PLAN.md). Payment, real station onboarding, customer interviews and legal approval require external inputs and are not falsely marked complete here.

## Verification

```powershell
pnpm.cmd --dir apps/frontend exec tsc --noEmit
pnpm.cmd build
docker compose config
docker compose ps
```

The release gate requires migrations, model artifacts, authentication, authorization, API/browser smoke tests and Docker startup to pass together.

See [BUSINESS_PLAN.md](BUSINESS_PLAN.md) for customer validation, Dhaka pilot design, pricing, alerts, analytics, safety/legal requirements and rollout.
