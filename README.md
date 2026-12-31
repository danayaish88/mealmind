# Crumbs

A fun little cooking app for iOS and Android.

- **Mobile app:** Expo (React Native) + TypeScript (`mobile/`)
- **Backend:** Django 5.2 LTS + Django REST Framework (`backend/`)
- **Database:** PostgreSQL: local Docker for development, [Supabase](https://supabase.com/) for hosted environments
- **Auth:** Supabase Auth
- **AI:** Gemini reads recipes from videos; Groq reads them from captions when the video can't be used

## Prerequisites

- Python 3.13 (3.10+ required)
- Node 20+
- PostgreSQL 14+ — either via Docker (`docker compose up -d db`) or a local install
  (e.g. [Postgres.app](https://postgresapp.com/) or `brew install postgresql@16`)
- [ffmpeg](https://ffmpeg.org/) (`brew install ffmpeg`), to read recipes from videos
- A phone with **Expo Go** installed (App Store / Google Play), on the same Wi-Fi as your computer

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
cp .env.example .env           # then set DJANGO_SECRET_KEY, SUPABASE_URL and DJANGO_ALLOWED_HOSTS
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin
python manage.py runserver 0.0.0.0:8000
```

`0.0.0.0` makes Django reachable from your phone. Add your computer's LAN IP
(System Settings → Wi-Fi → Details on a Mac, e.g. `192.168.1.20`) to
`DJANGO_ALLOWED_HOSTS` in `backend/.env`.

Health check: http://localhost:8000/api/health/

### Reading recipes from links

Set these in `backend/.env` so that recipes saved from a TikTok or Instagram link are filled in:

- `GEMINI_API_KEY` ([get one](https://aistudio.google.com/apikey)): reads the video, the voice and the
  caption together.
- `GROQ_API_KEY` ([get one](https://console.groq.com/keys)): reads the caption alone, when there's no
  Gemini key or the video can't be used.

A recipe can take a few minutes to appear. Restarting Django before then loses it.

## 3. Mobile app

```sh
cd mobile
npm install
cp .env.example .env.local     # then set the Supabase values and EXPO_PUBLIC_API_URL
npx expo start
```

Scan the QR code with the Camera app (iOS) or Expo Go (Android). The app reloads as you edit.

Set `EXPO_PUBLIC_API_URL` to `http://<your LAN IP>:8000` so the phone can reach Django.
`localhost` on a phone means the phone itself.

## Auth

Users sign in with **Supabase Auth** in the app (`@supabase/supabase-js`; the session is
kept on the phone). Django verifies the access token on each request against the project's
public signing keys. Use `apiFetch()` from `mobile/src/lib/api.ts` to call endpoints that
need a signed-in user. Check with http://localhost:8000/api/me/ (returns 401 without a token).

## Project layout

```
backend/
  config/      Django project settings and root URLs
  api/         API app (views, urls, auth)
  tasks/       Background work: fetching posts and turning them into recipes
  ai_providers/  Gemini and Groq
mobile/
  app/         Screens, routed by file name (Expo Router)
  src/         Design tokens (theme.ts), components, Supabase and API helpers
docker-compose.yml   Postgres for local development (Supabase is used when hosted)
```
