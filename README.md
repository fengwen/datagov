# datagov

A runnable skeleton for an **AI + data governance** platform that keeps traditional
data-governance capabilities (metadata catalog, data quality, lineage, classification,
glossary) as first-class domain modules. This repository is intentionally a shell:
modules expose interfaces, routers and TODOs so features can land in the right place.

## Stack decisions

| Layer | Choice | Why |
| --- | --- | --- |
| Frontend | React + Vite + TypeScript (`frontend/`) | Fast local dev with HMR; TypeScript keeps the API client honest. |
| Backend | Python + FastAPI (`backend/`) | Async-capable, typed, auto-generated OpenAPI docs; natural fit for AI libraries. |
| Database | MySQL 8 (`docker-compose.yml`) | Owner's choice; relational tables suit governance metadata and audit records. |
| ORM / migrations | SQLAlchemy 2.0 + Alembic | Stable SQL generation and versioned schema changes. |
| MySQL driver | PyMySQL + cryptography | Pure-Python driver; supports MySQL 8's default `caching_sha2_password`. |

## Layout

```
.
├── docker-compose.yml          # local MySQL 8
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI app, CORS, router wiring
│   │   ├── config.py           # env-driven settings
│   │   ├── api/routes/health.py
│   │   ├── db/                 # Base, engine, session dependency
│   │   ├── governance/         # catalog, quality, lineage, classification, glossary
│   │   │   └── <module>/{router.py,service.py,models.py,schemas.py}
│   │   └── ai/                 # AIProvider interface + provider factory (extension point)
│   ├── migrations/             # Alembic env.py, template, versions/
│   ├── scripts/seed_demo.py    # idempotent demo data loader
│   ├── tests/                  # pytest smoke tests
│   ├── alembic.ini
│   ├── .env.example
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.tsx             # app shell + module switch (lands on Asset Overview)
    │   ├── api/client.ts       # typed fetch wrapper
    │   ├── pages/AssetOverview.tsx  # asset overview module (stats, table, detail panel)
    │   └── main.tsx
    ├── vite.config.ts          # dev proxy for /api and /health
    ├── .env.example
    └── package.json
```

## Features

**Asset overview** (first business module) — the frontend lands on a read-only
asset overview: a stats bar (total assets, per-type counts, average quality
score), client-side search/filters, an asset table with color-coded latest
quality scores, and a detail panel showing asset metadata plus its quality-check
results. Backed by three endpoints (see `/docs`):

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/catalog/assets?limit&offset` | Asset list with each asset's latest score |
| GET | `/api/v1/catalog/assets/{asset_id}` | One asset's full detail (404 when absent) |
| GET | `/api/v1/quality/assets/{asset_id}/results` | An asset's quality results, newest first |

**Data security overview** (data classification + grading) — a dashboard page
showing three views of the asset base, all computed server-side by one endpoint:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/catalog/assets/security-overview` | Assets by business ``data_category``, by ``classification``, and their matrix |

``assets.data_category`` is the data-security business category (``customer`` /
``transaction`` / ``finance`` / ``marketing`` / ``log``), separate from
``classification`` (sensitivity level). It is nullable (added in migration 0003)
so rows created before it existed stay valid. The response reports, for each
view, a bucket per known value **plus** an ``unknown`` bucket; rows whose
category or classification is NULL / empty / off-enum count under ``unknown``.
Every view's bucket counts sum to the response's ``total`` (the common
denominator); ``pct`` is ``count / total``. The route is registered before
``/assets/{asset_id}`` so the literal path is not captured by the id parameter.

The other governance modules remain read-only placeholders.

## Local setup

Prerequisites: Docker, Python 3.10+, Node 20.19+.

1. Start MySQL:

   ```sh
   docker compose up -d
   ```

   Default local credentials are `datagov` / `datagov` on database `datagov`
   (overridable with `MYSQL_PASSWORD` in your shell environment).

2. Backend:

   ```sh
   cd backend
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env            # optional: edit DATABASE_URL / CORS_ORIGINS
   uvicorn app.main:app --reload --port 8000
   ```

   Open http://localhost:8000/docs for the generated API docs.
   `GET /health` is a liveness probe that deliberately does not touch MySQL.

3. Frontend (in a second terminal):

   ```sh
   cd frontend
   npm install
   cp .env.example .env            # optional: change VITE_BACKEND_URL
   npm run dev
   ```

   Open http://localhost:5173. Vite proxies `/api` and `/health` to
   `http://localhost:8000`, so no browser CORS setup is needed in dev.

## Migrations and tests

Run from `backend/` with the virtualenv active:

```sh
alembic upgrade head                              # apply migrations to MySQL
alembic revision --autogenerate -m "add tables"   # after adding models to app/db/base.py metadata
python -m scripts.seed_demo                        # load demo assets + quality results (idempotent)
pytest -q                                         # backend smoke tests
```

Autogeneration only sees models imported in `migrations/env.py`; add new model
modules to the import block there.

`scripts/seed_demo.py` wipes and re-inserts eight example assets plus their
quality results, so it is safe to re-run. It uses `DATABASE_URL`, so run
`alembic upgrade head` first.

Frontend checks:

```sh
cd frontend
npm run build     # TypeScript check + production bundle in dist/
```

## Configuration

Backend settings in `backend/.env` (all optional, defaults shown in `.env.example`):

| Variable | Default | Purpose |
| --- | --- | --- |
| `APP_NAME` | `datagov` | Service name in API responses |
| `ENVIRONMENT` | `local` | Deployment label |
| `API_PREFIX` | `/api/v1` | Prefix for domain routers |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Allowed browser origins (JSON list) |
| `DATABASE_URL` | `mysql+pymysql://datagov:datagov@localhost:3306/datagov?charset=utf8mb4` | SQLAlchemy connection URL |

Frontend: `VITE_BACKEND_URL` sets the dev proxy target; `VITE_API_BASE_URL` can
point the built app at an absolute API URL. Never commit real secrets — `.env` is
gitignored.

## Extending the skeleton

- **Governance feature**: implement the `Protocol` in `<module>/service.py`, add
  SQLAlchemy models, then add routes to `<module>/router.py` (already mounted under
  `API_PREFIX`). Register new model modules in `migrations/env.py` and generate a
  migration.
- **AI capability**: implement `app.ai.base.AIProvider` in a new module under
  `app/ai/` and return it from `app.ai.service.get_ai_provider()`. No provider is
  configured by default, so the factory currently raises `NotImplementedError`.
