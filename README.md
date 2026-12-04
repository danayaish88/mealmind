# AI Meal Prep

- **Backend:** Django 5.2 LTS + Django REST Framework, PostgreSQL (`backend/`)
- **Frontend:** React + Vite (`frontend/`)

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
createuser -P meal_prep        # password: meal_prep (or whatever you set in backend/.env)
createdb -O meal_prep meal_prep
```

## 2. Backend

```sh
cd backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # then set DJANGO_SECRET_KEY and the DB credentials
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin
python manage.py runserver     # http://localhost:8000
```

Health check: http://localhost:8000/api/health/

## 3. Frontend

```sh
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

The Vite dev server proxies `/api/*` to Django on port 8000, so the frontend
calls `fetch('/api/...')` with no CORS setup needed in development.

## Project layout

```
backend/
  config/      Django project settings and root URLs
  api/         API app (views, urls, models)
frontend/
  src/         React app
docker-compose.yml   Postgres for local development
```
