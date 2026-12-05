# AI Meal Prep

- **Backend:** Django 5.2 LTS + Django REST Framework (`backend/`)
- **Database:** PostgreSQL: local Docker for development, [Supabase](https://supabase.com/) for hosted environments
- **Frontend:** React + Vite + TypeScript (`frontend/`)

## Prerequisites

- Python 3.13 (3.10+ required)
- Node 20+
- PostgreSQL 14+ — either via Docker (`docker compose up -d db`) or a local install
  (e.g. [Postgres.app](https://postgresapp.com/) or `brew install postgresql@16`)

## 1. Database

With Docker:

```sh
docker compose up -d db
```

Or with a local Postgres:

```sh
createuser -d -P meal_prep     # -d lets the test runner create its test database
createdb -O meal_prep meal_prep
```

Then set `DATABASE_URL` in `backend/.env` if your credentials differ from the default.

### Using Supabase

In `backend/.env`, set `DATABASE_URL` to the **session pooler** connection string from
the Supabase dashboard (**Connect** button), with `?sslmode=require` on the end:

```
DATABASE_URL=postgresql://postgres.<project-ref>:<password>@<pooler-host>:5432/postgres?sslmode=require
```

Then run `python manage.py migrate`. Keep running tests against local Postgres, not Supabase.

## 2. Backend

```sh
cd backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # then set DJANGO_SECRET_KEY (and DATABASE_URL if needed)
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin
python manage.py runserver     # http://localhost:8000
```

Health check: http://localhost:8000/api/health/

## 3. Frontend

```sh
cd frontend
npm install
cp .env.example .env.local     # then set the Supabase URL and publishable key
npm run dev                    # http://localhost:5173
```

## Auth

Users sign in with **Supabase Auth** in the browser (`@supabase/supabase-js`).
Django verifies the access token on each request against the project's public
signing keys, so set `SUPABASE_URL` in `backend/.env` and the `VITE_SUPABASE_*`
values in `frontend/.env.local`. Use `apiFetch()` from `src/lib/api.ts` to call
endpoints that need a signed-in user. Check with http://localhost:8000/api/me/
(returns 401 without a token).

The Vite dev server proxies `/api/*` to Django on port 8000, so the frontend
calls `fetch('/api/...')` with no CORS setup needed in development.

## Project layout

```
backend/
  config/      Django project settings and root URLs
  api/         API app (views, urls, models)
frontend/
  src/         React app
docker-compose.yml   Postgres for local development (Supabase is used when hosted)
```
