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
pnpm docker:up       # build and start all services
pnpm docker:down     # stop services, keep database volume
pnpm docker:logs     # follow logs
docker compose up --build
```

## Local URLs

- Frontend: http://localhost:3000
- Admin dashboard: http://localhost:3000/admin
- API root: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/api/v1/health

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
