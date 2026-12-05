# CLAUDE.md

## Project

**Crumbs** is a fun, friendly cooking app: little recipes, big flavour. The UI is airy and hand-drawn, with lots of empty space, soft rounded shapes and single-colour food doodles.

The repository (`AI-meal-prep`) is still an early-stage scaffold. The only working feature is a health check: Django serves `GET /api/health/`, and the React app calls it and shows the result. There are no models, migrations, tests or AI integration yet. `backend/api/models.py`, `admin.py` and `tests.py` are still the empty Django stubs.

## Stack

- **Backend** (`backend/`): Django 5.2 LTS, Django REST Framework, PostgreSQL through psycopg 3, `django-cors-headers`, and `python-dotenv`. Python 3.13 (3.10+ works).
- **Frontend** (`frontend/`): React 19, Vite 8 and `@supabase/supabase-js`, TypeScript 7 in strict mode (`.ts`/`.tsx`; write no new `.js`/`.jsx` files), linted with oxlint.
- **Database**: PostgreSQL, configured by a single `DATABASE_URL` (parsed with `dj-database-url`). Local development uses Postgres 16 from `docker-compose.yml` (db, user and password are all `meal_prep`; this is also the default URL). Hosted environments use **Supabase**, but only as a Postgres host: Django owns the schema, migrations and API. Supabase Storage and the Data API are not used.
- **Auth**: Supabase Auth (see Architecture).

## Commands

Backend commands run from `backend/` with the venv active (`source .venv/bin/activate`):

```sh
docker compose up -d db              # from repo root: start Postgres
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver           # http://localhost:8000
python manage.py makemigrations api  # after changing models
python manage.py test                # all tests
python manage.py test api.tests.SomeTestCase.test_method   # a single test
```

Frontend commands run from `frontend/`:

```sh
npm install
npm run dev       # http://localhost:5173
npm run build     # type-checks with tsc, then builds to dist/
npm run typecheck # tsc only (Vite itself does not check types)
npm run lint      # oxlint
```

There is no frontend test runner yet.

## Architecture

- `backend/config/` holds the Django project. `settings.py` reads all configuration from `backend/.env` (see `.env.example`). `urls.py` mounts `admin/` and sends `api/` to the `api` app.
- `backend/api/` is the single Django app. Its endpoints live in `views.py` (DRF function views using `@api_view`) and are routed in `api/urls.py`, so every URL there is served under `/api/`.
- `frontend/src/` holds the React app. `main.tsx` mounts `App.tsx`. The app calls the backend with relative paths such as `fetch('/api/...')`.
- **API types**: the shapes of Django responses live in `frontend/src/lib/types.ts` and are written by hand. When you change what a Django view returns, update the matching type in the same change.
- **Auth flow**: the browser signs in with Supabase Auth (`frontend/src/lib/supabase.ts`, `useSession.ts`). Call Django with `apiFetch()` from `frontend/src/lib/api.ts`, which adds `Authorization: Bearer <access token>`. On the backend, `api/authentication.py` (`SupabaseJWTAuthentication`) verifies the token against the project's JWKS (`SUPABASE_URL/auth/v1/.well-known/jwks.json`, ES256/RS256, audience `authenticated`). It maps the user to a Django `User` whose `username` is the Supabase user id (`sub`) and syncs `email`. To get the current user's Supabase id, use `request.user.username`.
- **Permissions**: DRF defaults to `IsAuthenticated`. Public endpoints must opt out with `@permission_classes([AllowAny])`, like `health`. `GET /api/me/` returns the signed-in user.
- **Dev wiring**: Vite proxies `/api` to `http://localhost:8000` (`vite.config.js`), so in development the browser sees one origin. CORS is also configured for `localhost:5173` through `CORS_ALLOWED_ORIGINS` if you need to call Django directly.

## Gotchas

- `DJANGO_SECRET_KEY` is read with `os.environ[...]`, so Django will not start (`KeyError`) unless `backend/.env` exists or the variable is set.
- Auth needs `SUPABASE_URL` in `backend/.env` and `VITE_SUPABASE_URL` plus `VITE_SUPABASE_PUBLISHABLE_KEY` in `frontend/.env.local`. Without them the app still runs, `supabase` is `null` on the frontend, and Django answers bearer tokens with 401 "Supabase Auth is not configured."
- Token verification only works with Supabase's asymmetric signing keys. There is no legacy shared-secret (HS256) support, and the secret or service-role key must never appear in the frontend.
- Auth tests (`api/tests.py`) sign tokens with a locally generated EC key and mock `get_jwks_client`, so they don't need network access or a Supabase project.
- Frontend env variables must be declared in `frontend/src/vite-env.d.ts` to be typed on `import.meta.env`.
- Imports between frontend source files include the extension (`./lib/api.ts`), because `tsconfig.json` uses `verbatimModuleSyntax` and `allowImportingTsExtensions`. Import types with `import type`.
- `DEBUG` defaults to `False`. Set `DJANGO_DEBUG=True` in `.env` for local work. The DRF browsable API is only turned on when `DEBUG` is true; otherwise responses are JSON only.
- **Supabase connection**: use the session pooler string (port 5432) with `?sslmode=require`. The direct `db.<ref>.supabase.co` host is IPv6-only and fails on many networks. Only if the transaction pooler (port 6543) is used, set `DATABASE_TRANSACTION_POOLER=True` and `DATABASE_CONN_MAX_AGE=0`.
- **Supabase schema changes**: make every table change with Django migrations, never in the Supabase dashboard or with Supabase SQL migrations, or Django's migration state will drift.
- **Never run `manage.py test` or `flush` against Supabase.** Tests create and drop a database, so run them against local Postgres.
- The backend has no SQLite fallback, so Postgres must be running even for `manage.py test`. The test runner creates a `test_meal_prep` database, so the DB user needs the `CREATEDB` privilege. The Docker user has it. A user made with plain `createuser -P` does not; grant it with `ALTER USER meal_prep CREATEDB;`.
- `.env`, `.venv/`, `node_modules/` and `dist/` are gitignored. Never commit `backend/.env`.
- When you add a backend dependency, pin it with `==` in `requirements.txt`, matching the existing style.
- Every Django route currently ends with a trailing slash (`/api/health/`). Keep it in frontend fetch URLs, because Django's `APPEND_SLASH` cannot redirect a POST.

## Design system: always use it for UI

The single source of truth for every screen, component and style is the **Crumbs design system**:
https://claude.ai/artifact/1XadrZM3iDBuJvWy3zkzF6

Before building or changing any UI:
1. Read the design system's `README.md` (the brand guide), then `tokens.json`, then the guidelines for any component you use (`components/<Name>/README.md`).
2. If you can't reach the link, use the rules below. Don't guess other values.
3. If something you need isn't covered, follow the closest existing pattern and say so in your summary. Don't invent new colours, fonts or styles.

## Colours

Use these tokens only. Never hard-code another colour. In particular, **use no blue other than `navy`**.

| Token | Hex | Use |
| --- | --- | --- |
| `--navy` | #124E78 | All text, doodles and outlines. Cooking-mode background. |
| `--navy-muted` | #4C6F8C | Secondary text only (meta lines, quantities, counts). |
| `--red` | #9E1522 | The one action colour: primary buttons, bottom bar, checked boxes, wordmark. |
| `--butter` | #FFF3B0 | Text, icons and doodles on navy or red. Small highlights only. Never a large background. |
| `--cream` | #FFFBE8 | Soft surfaces: Welcome screen, cards, category circles, recipe panel, active tab. |
| `--white` | #FFFFFF | Default page background, input fields. |

Rules:
- On light grounds, text is always `--navy`. On `--red` or `--navy`, it's `--butter` or `--cream`.
- A `--cream` shape on a white page gets a 1.5px `--navy` outline. Without it, cream disappears.
- Use at most one or two colours per screen besides navy and the background. Spend red on the single main action and the bottom bar.
- Navy screens (cooking mode) flip the scheme: navy background, butter text and doodles, butter buttons with navy text.

## Type

Load the fonts from Google Fonts:
`https://fonts.googleapis.com/css2?family=Fredoka:wght@400..700&family=DM+Sans:opsz,wght@9..40,400..700&display=swap`

- **Fredoka** (display) for the wordmark, headlines, titles, section heads and button labels.
- **DM Sans** (body) for everything else.

| Style | Font | Size / line height | Weight |
| --- | --- | --- | --- |
| wordmark | Fredoka | 72px / 1 | 700, letter-spacing -0.02em |
| headline | Fredoka | 34px / 1.08 | 600 |
| title | Fredoka | 30px / 1.1 | 600 |
| step | Fredoka | 30px / 1.2 | 500 |
| card-title | Fredoka | 26px / 1.1 | 600 |
| section (also buttons) | Fredoka | 20px / 1.2 | 600 |
| lead | DM Sans | 18px / 1.45 | 400 |
| body | DM Sans | 16px / 1.5 | 400 |
| body-strong | DM Sans | 15px / 1.4 | 600 |
| meta | DM Sans | 14px / 1.4 | 400 (`--navy-muted`) |
| caption | DM Sans | 13px / 1.3 | 600 |
| eyebrow | DM Sans | 12px / 1.3 | 700, uppercase, letter-spacing 0.12em |

## Spacing, shape, lines

- Spacing: 8, 12, 16, 24 (card padding), **28 (screen side margin)**, 32 (between sections).
- Corners: 32px on cards, 40px on the top of panels and sheets, fully round (999px) on buttons, inputs, bars and circles.
- One line weight: a **1.5px `--navy`** outline.
- **No shadows and no gradients.** Separate things with an outline or a change of background.
- Touch targets are at least 44px.
- Layout is airy: one hero idea per screen, generous space, nothing crammed.

## Doodles (illustration)

The app's illustrations are hand-drawn, single-colour food doodles. They're the owner's own art, traced to SVG, and live in the design system's **Doodles** asset group: pizza, tomato, lemon, lemon slice, olive bowl, olive skewer, fish, shrimp, basil, herbs, chili, salt shaker, baguette and pizza cutter.

- Always one colour: `--navy` on light backgrounds, `--butter` on navy. The SVGs ship in navy. To recolour one, inline it and change the path `fill`.
- Use one doodle per card, category or cooking step. Around a hero, scatter a few, rotated by -20° to 20°.
- Never put a doodle over text. Never add shadows, gradients or extra colours.
- **Don't draw new doodles or use other illustrations.** If a screen needs one that doesn't exist, use the closest existing doodle and flag it.
- UI icons (home, heart, bag, user, arrows, check) are simple line icons: 24px grid, 2px stroke, round caps, in the same colour as the text.

## Components

Reuse these patterns. Follow each one's guidelines in the design system.

- **Button:** full-width red pill, 62px tall, Fredoka 20px label in cream, optional trailing arrow. One per screen. The secondary action is a navy text link below it. On navy screens, use a butter button with a navy label.
- **Icon button:** 48px navy circle with a butter icon (back, save). In cards, a 50px red circle with a cream arrow. Always set `aria-label`.
- **Search field:** white pill, 54px tall, 1.5px navy outline, search icon, real (visually hidden) label.
- **Recipe card:** cream, 32px corners, navy outline on white pages. Contains an eyebrow, a card title, a meta line and a red arrow button, with a big doodle bleeding off the bottom-right corner. The whole card is one link.
- **Category circle:** 68px cream circle with a navy outline and one doodle, with a caption label under it. Shown four in a row.
- **Bottom bar:** floating red pill, 66px tall, 28px from the sides and 26px from the bottom. Four tabs: Home, Saved, Shopping list, Profile. Icons are cream. The active tab is a 50px cream circle with a navy icon and `aria-current="page"`.
- **Ingredient row:** at least 54px tall. A 26px round checkbox (navy outline on white) that fills red with a butter tick when checked, the name (struck through in navy-muted when checked) and the quantity in navy-muted.
- **Servings stepper:** a 44px outlined white minus button and a 44px solid navy plus button with a butter icon, around a Fredoka 22px number. Changing it rescales ingredient quantities.

## Voice and copy

Warm, short and a little playful, like a friend in the kitchen. Use sentence case. Speak to the cook ("What are we cooking today?", "Peek after six minutes.", "Done, enjoy!"). Tips are one short sentence. No jargon, no emoji, and no piles of exclamation marks.

## Accessibility

- Text contrast is at least 4.5:1. The token pairings above already pass, so don't pair `--navy-muted` with anything but white or cream.
- Use real `<button>`, `<a href>`, `<input>` and `<label>` elements. Icon-only controls need `aria-label`. Decorative doodles get `alt=""` or `aria-hidden="true"`.
- Respect `prefers-reduced-motion`. The only motion in Crumbs is a gentle bob on hero doodles.