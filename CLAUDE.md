# CLAUDE.md

## Project

**Crumbs** is a fun, friendly cooking app: little recipes, big flavour. The UI is airy and hand-drawn, with lots of empty space, soft rounded shapes and single-colour food doodles.

Crumbs is a **mobile app for iOS and Android** only. There is no web app or dashboard: don't add web-only code, browser APIs, or `react-native-web`.

Screen artboards live in the "Crumbs — Cooking App" design (https://claude.ai/artifact/HvAMyP3FM3h6w1GzEWytNf). Mobile-only guidance (design system, UI rules, Expo gotchas) is in `mobile/CLAUDE.md`; backend-only gotchas are in `backend/CLAUDE.md`.

## Stack

- **Database**: PostgreSQL, configured by a single `DATABASE_URL` (parsed with `dj-database-url`). Local development uses Postgres 16 from `docker-compose.yml` (db, user and password are all `meal_prep`; this is also the default URL). Hosted environments use **Supabase**, but only as a Postgres host: Django owns the schema, migrations and API. Supabase Storage and the Data API are not used.
- **Auth**: Supabase Auth (see Architecture).

## Commands

Backend commands run from `backend/` with the venv active (`source .venv/bin/activate`):

```sh
docker compose up -d db              # from repo root: start Postgres
python manage.py runserver 0.0.0.0:8000   # reachable from a phone on the same Wi-Fi
python manage.py makemigrations api  # after changing models
pip install pip-tools && pip-compile --strip-extras requirements.in   # after editing requirements.in
```

Mobile commands run from `mobile/`:

```sh
npx expo start        # then scan the QR code with Expo Go (Android) or the Camera app (iOS)
npx expo install <package>      # add a library at the version this Expo SDK supports
npx expo install --check        # confirm all libraries match the Expo SDK
npx expo export --platform ios  # bundle without a device, to catch build errors
```

There is no simulator or emulator set up on the dev machine: run the app on a phone with Expo Go. There is no mobile test runner yet.

## Architecture

- `backend/tasks/` and `backend/ai_providers/` are plain packages, not Django apps. Add an AI provider by subclassing `AIProvider` in its own module and listing it in `PROVIDERS` in `ai_providers/__init__.py`.
- **Reading a recipe from a link** (`tasks/save_caption.py`): `fetch_post.py` looks up the post once with yt-dlp, for its caption and a temporary copy of its video. `recipe_parser.py` sends both to the `VIDEO_AI_PROVIDER` (Gemini), which merges the caption, the on-screen text and the voice; when they disagree, the caption wins, then on-screen text, then voice. If the video can't be used, for any reason, the caption alone goes to the `AI_PROVIDER` (Groq). Never overwrite what the cook typed.
- That task runs on a daemon thread in the server process, so a restart (including `runserver` reloading after a code edit) loses work in progress (caption can stay "", ingredients and steps stay []). With a video it can take minutes.
- **API types**: the shapes of Django responses live in `mobile/src/lib/types.ts` and are written by hand. When you change what a Django view returns, update the matching type in the same change.
- **Auth flow**: the app signs in with Supabase Auth (`mobile/src/lib/supabase.ts`, `useSession.ts`). Call Django with `apiFetch('/api/...')` from `mobile/src/lib/api.ts`, which prefixes `EXPO_PUBLIC_API_URL` and adds `Authorization: Bearer <access token>`. On the backend, `api/authentication.py` (`SupabaseJWTAuthentication`) verifies the token against the project's JWKS (`SUPABASE_URL/auth/v1/.well-known/jwks.json`, ES256/RS256, audience `authenticated`). It maps the user to a Django `User` whose `username` is the Supabase user id (`sub`) and syncs `email`. To get the current user's Supabase id, use `request.user.username`.
- **Permissions**: DRF defaults to `IsAuthenticated`. Public endpoints must opt out with `@permission_classes([AllowAny])`, like `health`.

## Gotchas

- **The phone can't reach `localhost`.** For a physical phone, run Django with `runserver 0.0.0.0:8000`, set `EXPO_PUBLIC_API_URL=http://<your computer's LAN IP>:8000` in `mobile/.env.local`, and add that IP to `DJANGO_ALLOWED_HOSTS` in `backend/.env`. (An Android emulator would use `http://10.0.2.2:8000`.) There is no CORS setup because native apps don't need it.
- Auth needs `SUPABASE_URL` in `backend/.env` and `EXPO_PUBLIC_SUPABASE_URL` plus `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY` in `mobile/.env.local`. Without them the app still runs, `supabase` is `null`, and Django answers bearer tokens with 401 "Supabase Auth is not configured."
- **Supabase schema changes**: make every table change with Django migrations, never in the Supabase dashboard or with Supabase SQL migrations, or Django's migration state will drift.
- **Never run `manage.py test` or `flush` against Supabase.** Tests create and drop a database, so run them against local Postgres.
- `.env`, `.env*.local`, `.venv/`, `node_modules/` and `.expo/` are gitignored. Never commit `backend/.env` or `mobile/.env.local`.
- Every Django route currently ends with a trailing slash (`/api/health/`). Keep it in `apiFetch` paths, because Django's `APPEND_SLASH` cannot redirect a POST.
