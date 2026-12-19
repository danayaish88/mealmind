# CLAUDE.md

## Project

**Crumbs** is a fun, friendly cooking app: little recipes, big flavour. The UI is airy and hand-drawn, with lots of empty space, soft rounded shapes and single-colour food doodles.

Crumbs is a **mobile app for iOS and Android** only. There is no web app or dashboard: don't add web-only code, browser APIs, or `react-native-web`.

The repository (`AI-meal-prep`) is still early. The app has four screens: Welcome, Sign in, Sign up and Home ("Let's cook" opens Sign up, "I already have an account" opens Sign in, and each auth screen links to the other). Signing in or up opens Home, and a saved session skips Welcome. Home lists the cook's saved recipes from the backend, with a filter chip per tag; its search, categories, recipe rows and Saved/Shopping list/Profile tabs aren't wired up yet. Screen artboards live in the "Crumbs — Cooking App" design (https://claude.ai/artifact/HvAMyP3FM3h6w1GzEWytNf). The backend has a health check, Supabase Auth, `GET /api/me/`, and `Recipe` and `SavedRecipe` models with `/api/me/recipes/` (GET lists the cook's recipes, POST creates one, saves it for them, and in the background reads its post's caption and parses it into ingredients and steps with Groq) and `GET /api/me/recipes/<id>/`. There is no endpoint to save an existing recipe or unsave one yet.

## Stack

- **Mobile app** (`mobile/`): Expo SDK 58 (React Native 0.88, React 19) with Expo Router for navigation. TypeScript in strict mode (`.ts`/`.tsx` only), linted with oxlint. Uses `react-native-svg` for doodles and icons, `@expo-google-fonts` for Fredoka and DM Sans, and `@supabase/supabase-js` with AsyncStorage for sign-in.
- **Backend** (`backend/`): Django 5.2 LTS, Django REST Framework, PostgreSQL through psycopg 3, PyJWT, `python-dotenv`, yt-dlp and the `groq` SDK. Python 3.13 (3.10+ works).
- **Database**: PostgreSQL, configured by a single `DATABASE_URL` (parsed with `dj-database-url`). Local development uses Postgres 16 from `docker-compose.yml` (db, user and password are all `meal_prep`; this is also the default URL). Hosted environments use **Supabase**, but only as a Postgres host: Django owns the schema, migrations and API. Supabase Storage and the Data API are not used.
- **Auth**: Supabase Auth (see Architecture).

## Commands

Backend commands run from `backend/` with the venv active (`source .venv/bin/activate`):

```sh
docker compose up -d db              # from repo root: start Postgres
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver           # http://localhost:8000 (this computer only)
python manage.py runserver 0.0.0.0:8000   # reachable from a phone on the same Wi-Fi
python manage.py makemigrations api  # after changing models
pip install pip-tools && pip-compile --strip-extras requirements.in   # after editing requirements.in
python manage.py test                # all tests
python manage.py test api.tests.SomeTestCase.test_method   # a single test
```

Mobile commands run from `mobile/`:

```sh
npm install
npx expo start        # then scan the QR code with Expo Go (Android) or the Camera app (iOS)
npm run typecheck     # tsc
npm run lint          # oxlint
npx expo install <package>      # add a library at the version this Expo SDK supports
npx expo install --check        # confirm all libraries match the Expo SDK
npx expo export --platform ios  # bundle without a device, to catch build errors
```

There is no simulator or emulator set up on the dev machine: run the app on a phone with Expo Go. There is no mobile test runner yet.

## Architecture

- `backend/config/` holds the Django project. `settings.py` reads all configuration from `backend/.env` (see `.env.example`). `urls.py` mounts `admin/` and sends `api/` to the `api` app.
- `backend/api/` is the single Django app. Its endpoints live in `views.py`: simple ones are DRF function views (`@api_view`), and resources are viewsets (`RecipeViewSet`) registered on a `SimpleRouter` with serializers in `serializers.py`. All are routed in `api/urls.py`, so every URL there is served under `/api/`.
- `backend/tasks/` holds the caption reader, the recipe parser and the background task that uses them (a plain package, not a Django app; the views import `from tasks import save_caption_in_background`).
  - `tasks/fetch_caption.py`: `async fetch_caption(url)` reads an Instagram reel's or TikTok's caption with yt-dlp (metadata only, nothing downloaded, so no ffmpeg), running the blocking call in `asyncio.to_thread`. `fetch_captions(urls)` reads several at once. A caption that can't be read is logged as a warning and comes back as `''`.
  - `tasks/recipe_parser.py`: `parse_caption(caption)` (blocking) owns the prompt and a strict JSON schema, sends the caption to the AI provider from `get_provider()` and returns a `ParsedRecipe`: `ingredients` (`{name, amount, unit}`, `amount` null when not given), `steps` and `servings`. It returns `None` when the provider isn't configured (`is_configured()` is false), and when the provider fails or replies with bad JSON, which it logs as a warning. Tests mock the `Groq` client (`ai_providers.groq_provider.Groq`), so they need no key.
- `backend/ai_providers/` holds the AI providers (a plain package, not a Django app). `base.py` defines the abstract `AIProvider` (`name`, `is_configured()`, `complete_json(system_prompt, user_message, schema, schema_name)`, which returns the parsed JSON reply or raises `ProviderError`). `groq_provider.py` has `GroqProvider` (`GROQ_API_KEY`, `GROQ_MODEL`, default `openai/gpt-oss-120b`, Structured Outputs). `get_provider()` returns the one named by the `AI_PROVIDER` setting (default `groq`); add a provider by subclassing `AIProvider` in its own module and listing it in `PROVIDERS` in `__init__.py`.
  - `tasks/save_caption.py`: `save_caption_in_background(recipe_id, url)` runs `fetch_caption` on a daemon thread with its own event loop and stores a non-empty result in `Recipe.caption`, then parses it with `recipe_parser.parse_caption()` into `ingredients`, `steps` and `servings`; the recipe POST starts it with `transaction.on_commit` when the recipe has a `url`. It lives in the server process, so a restart loses work in progress (caption stays "", ingredients and steps stay []).
- `mobile/app/` holds the screens, routed by file name (Expo Router). `_layout.tsx` loads the fonts (keeping the splash screen up until they're ready), sets a dark status bar and hides the navigation header. `index.tsx` is the Welcome screen (it redirects to Home when signed in); `sign-in.tsx` and `sign-up.tsx` use Supabase email and password (sign-up saves the name as `user_metadata.name`) and then call `goHome()`; `home.tsx` is Home (it redirects to Welcome when signed out).
- `mobile/src/theme.ts` holds the design tokens: `colors`, `fonts`, `space`, `radius`, `lineWidth`, `minTouchTarget` and the `type` styles (`type.wordmark`, `type.section`, `type.lead`…). Use them; never hard-code a colour, font or size that has a token. Each font weight is its own family (`fonts.display600`), so use the family for the weight instead of setting `fontWeight`.
- `mobile/src/components/`: shared pieces built from the design system's components. `Button` (primary pill, optional arrow, `onNavy` variant, `disabled`), `TextLink` (secondary action), `IconButton` (48pt navy circle), `TextField` (labelled pill input; `password` adds a show/hide toggle, `hint` a note below), `AuthScreen` (the shared Sign in/Sign up layout, plus `FormMessage`), `SearchField`, `CategoryCircle`, `FilterChip`, `RecipeRow` (a saved recipe in a list), `BottomBar` (plus `useBottomBarSpace()` for the content's bottom padding), `Doodle` (plus `doodleAspect()` to size one by width), `ArrowIcon`, and line icons in `icons.tsx`. `<Doodle name="pizza" width={…} height={…} />` draws a doodle from `doodles.ts`, navy by default; pass `color={colors.butter}` on navy screens. `doodles.ts` holds the path data the screens use so far, copied from the design files. Add another doodle by copying its path from the design system's Doodles group; never draw one.
- `mobile/src/lib/`: `supabase.ts` (client, session saved with AsyncStorage, token refresh only while the app is in the foreground), `useSession.ts`, `api.ts` (`apiFetch()`), `types.ts`, `useReducedMotion.ts`, `useBob.ts` (the hero doodle's bob, off with Reduce motion), `useSavedRecipes.ts` (loads saved recipes each time a screen comes into view, plus `recipeMeta()` for "40 min · Easy"), `navigation.ts` (`goHome()`, which clears the auth screens off the stack).
- Screen layouts follow the design artboards, which are 390 x 844 phone screens. Positions are in points; scale them down on narrower phones (see `app/index.tsx`) and respect the safe-area insets from `react-native-safe-area-context`. If a screen can be taller than a small phone, wrap it in a `ScrollView` so nothing overlaps.
- **API types**: the shapes of Django responses live in `mobile/src/lib/types.ts` and are written by hand. When you change what a Django view returns, update the matching type in the same change.
- **Auth flow**: the app signs in with Supabase Auth (`mobile/src/lib/supabase.ts`, `useSession.ts`). Call Django with `apiFetch('/api/...')` from `mobile/src/lib/api.ts`, which prefixes `EXPO_PUBLIC_API_URL` and adds `Authorization: Bearer <access token>`. On the backend, `api/authentication.py` (`SupabaseJWTAuthentication`) verifies the token against the project's JWKS (`SUPABASE_URL/auth/v1/.well-known/jwks.json`, ES256/RS256, audience `authenticated`). It maps the user to a Django `User` whose `username` is the Supabase user id (`sub`) and syncs `email`. To get the current user's Supabase id, use `request.user.username`.
- **Permissions**: DRF defaults to `IsAuthenticated`. Public endpoints must opt out with `@permission_classes([AllowAny])`, like `health`. `GET /api/me/` returns the signed-in user and `/api/me/recipes/` their saved recipes, newest first (POST creates a recipe and saves it for them); `GET /api/me/recipes/<id>/` returns one of them, or 404 if they haven't saved it.

## Gotchas

- **The phone can't reach `localhost`.** For a physical phone, run Django with `runserver 0.0.0.0:8000`, set `EXPO_PUBLIC_API_URL=http://<your computer's LAN IP>:8000` in `mobile/.env.local`, and add that IP to `DJANGO_ALLOWED_HOSTS` in `backend/.env`. (An Android emulator would use `http://10.0.2.2:8000`.) There is no CORS setup because native apps don't need it.
- **Env files:** mobile settings live in `mobile/.env.local` (see `.env.example`). Only `EXPO_PUBLIC_` variables reach the app, and they're built into it, so only public values go there: never the Supabase secret or service-role key. Declare new ones in `mobile/src/env.d.ts`. Restart `npx expo start` after changing them.
- **Adding libraries:** use `npx expo install <package>`, not `npm install`, so the version matches Expo SDK 58. Libraries with native code need a development build to run outside Expo Go; prefer ones Expo Go already includes. Pin `react`, `react-dom` and `react-native` to the exact versions Expo lists (`react-dom` is only there because Expo Router needs it).
- **TypeScript 6**, the version Expo SDK 58 expects (`npx expo install --check` flags anything else). Import from `@/…` for files in `mobile/src/` (configured in `tsconfig.json`).
- `DJANGO_SECRET_KEY` is read with `os.environ[...]`, so Django will not start (`KeyError`) unless `backend/.env` exists or the variable is set.
- Auth needs `SUPABASE_URL` in `backend/.env` and `EXPO_PUBLIC_SUPABASE_URL` plus `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY` in `mobile/.env.local`. Without them the app still runs, `supabase` is `null`, and Django answers bearer tokens with 401 "Supabase Auth is not configured."
- Token verification only works with Supabase's asymmetric signing keys. There is no legacy shared-secret (HS256) support.
- Auth tests (`api/tests.py`) sign tokens with a locally generated EC key and mock `get_jwks_client`, so they don't need network access or a Supabase project.
- `DEBUG` defaults to `False`. Set `DJANGO_DEBUG=True` in `.env` for local work. The DRF browsable API is only turned on when `DEBUG` is true; otherwise responses are JSON only.
- **Supabase connection**: use the session pooler string (port 5432) with `?sslmode=require`. The direct `db.<ref>.supabase.co` host is IPv6-only and fails on many networks. Only if the transaction pooler (port 6543) is used, set `DATABASE_TRANSACTION_POOLER=True` and `DATABASE_CONN_MAX_AGE=0`.
- **Supabase schema changes**: make every table change with Django migrations, never in the Supabase dashboard or with Supabase SQL migrations, or Django's migration state will drift.
- **Never run `manage.py test` or `flush` against Supabase.** Tests create and drop a database, so run them against local Postgres.
- The backend has no SQLite fallback, so Postgres must be running even for `manage.py test`. The test runner creates a `test_meal_prep` database, so the DB user needs the `CREATEDB` privilege. The Docker user has it. A user made with plain `createuser -P` does not; grant it with `ALTER USER meal_prep CREATEDB;`.
- `.env`, `.env*.local`, `.venv/`, `node_modules/` and `.expo/` are gitignored. Never commit `backend/.env` or `mobile/.env.local`.
- **Backend dependencies:** list direct dependencies in `backend/requirements.in`, then run `pip-compile --strip-extras requirements.in` (from `backend/`, with `pip-tools` installed in the venv) to regenerate the fully pinned `requirements.txt`. Never edit `requirements.txt` by hand; commit both files. `pip-compile --upgrade-package <name> --strip-extras requirements.in` bumps one package.
- Every Django route currently ends with a trailing slash (`/api/health/`). Keep it in `apiFetch` paths, because Django's `APPEND_SLASH` cannot redirect a POST.

## Design system: always use it for UI

The single source of truth for every screen, component and style is the **Crumbs design system**:
https://claude.ai/artifact/1XadrZM3iDBuJvWy3zkzF6

Before building or changing any UI:
1. Read the design system's `README.md` (the brand guide), then `tokens.json`, then the guidelines for any component you use (`components/<Name>/README.md`).
2. If you can't reach the link, use the rules below. Don't guess other values.
3. If something you need isn't covered, follow the closest existing pattern and say so in your summary. Don't invent new colours, fonts or styles.

## Colours

Use these tokens only (from `mobile/src/theme.ts`). Never hard-code another colour. In particular, **use no blue other than `navy`**.

| Token | Hex | Use |
| --- | --- | --- |
| `colors.navy` | #124E78 | All text, doodles and outlines. Cooking-mode background. |
| `colors.navyMuted` | #4C6F8C | Secondary text only (meta lines, quantities, counts). |
| `colors.red` | #9E1522 | The one action colour: primary buttons, bottom bar, checked boxes, wordmark. |
| `colors.butter` | #FFF3B0 | Text, icons and doodles on navy or red. Small highlights only. Never a large background. |
| `colors.cream` | #FFFBE8 | Soft surfaces: Welcome screen, cards, category circles, recipe panel, active tab. |
| `colors.white` | #FFFFFF | Default page background, input fields. |

Rules:
- On light grounds, text is always navy. On red or navy, it's butter or cream.
- A cream shape on a white screen gets a 1.5pt navy border (`lineWidth`). Without it, cream disappears.
- Use at most one or two colours per screen besides navy and the background. Spend red on the single main action and the bottom bar.
- Navy screens (cooking mode) flip the scheme: navy background, butter text and doodles, butter buttons with navy text.

## Type

The fonts are bundled with the app from `@expo-google-fonts/fredoka` and `@expo-google-fonts/dm-sans` and loaded in `mobile/app/_layout.tsx`. Each style below is ready-made in `type` in `mobile/src/theme.ts`. Sizes are in points (pt), which React Native uses in place of px; the values are the same.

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
| meta | DM Sans | 14px / 1.4 | 400 (navy-muted) |
| caption | DM Sans | 13px / 1.3 | 600 |
| eyebrow | DM Sans | 12px / 1.3 | 700, uppercase, letter-spacing 0.12em |

## Spacing, shape, lines

- Spacing: 8, 12, 16, 24 (card padding), **28 (screen side margin)**, 32 (between sections).
- Corners: 32px on cards, 40px on the top of panels and sheets, fully round (999px) on buttons, inputs, bars and circles.
- One line weight: a **1.5pt navy** border.
- **No shadows and no gradients.** Separate things with an outline or a change of background.
- Touch targets are at least 44pt (`minTouchTarget`).
- Layout is airy: one hero idea per screen, generous space, nothing crammed.

## Doodles (illustration)

The app's illustrations are hand-drawn, single-colour food doodles. They're the owner's own art, traced to SVG, and live in the design system's **Doodles** asset group (the app's copies are in `mobile/src/components/doodles.ts`).

- Always one colour: navy on light backgrounds, butter on navy. Draw them with `<Doodle>`, which is navy by default; pass `color={colors.butter}` on navy screens.
- Use one doodle per card, category or cooking step. Around a hero, scatter a few, rotated by -20° to 20°.
- Never put a doodle over text. Never add shadows, gradients or extra colours.
- **Don't draw new doodles or use other illustrations.** If a screen needs one that doesn't exist, use the closest existing doodle and flag it.
- UI icons (home, heart, bag, user, arrows, check) are simple line icons: 24px grid, 2px stroke, round caps, in the same colour as the text.

## Components

Reuse these patterns. Follow each one's guidelines in the design system.

- **Button:** full-width red pill, 62px tall, Fredoka 20px label in cream, optional trailing arrow. One per screen. The secondary action is a navy text link below it. On navy screens, use a butter button with a navy label.
- **Icon button:** 48px navy circle with a butter icon (back, save). In cards, a 50px red circle with a cream arrow. Always set `accessibilityLabel`.
- **Search field:** white pill, 54px tall, 1.5px navy outline, search icon, and an `accessibilityLabel` on the input in place of a visible label.
- **Recipe card:** cream, 32px corners, navy outline on white pages. Contains an eyebrow, a card title, a meta line and a red arrow button, with a big doodle bleeding off the bottom-right corner. The whole card is one `Pressable`.
- **Category circle:** 68px cream circle with a navy outline and one doodle, with a caption label under it. Shown four in a row.
- **Bottom bar:** floating red pill, 66px tall, 28px from the sides and 26px from the bottom. Four tabs: Home, Saved, Shopping list, Profile. Icons are cream. The active tab is a 50px cream circle with a navy icon, and `accessibilityState={{ selected: true }}`.
- **Ingredient row:** at least 54px tall. A 26px round checkbox (navy outline on white) that fills red with a butter tick when checked, the name (struck through in navy-muted when checked) and the quantity in navy-muted.
- **Servings stepper:** a 44px outlined white minus button and a 44px solid navy plus button with a butter icon, around a Fredoka 22px number. Changing it rescales ingredient quantities.

## Voice and copy

Warm, short and a little playful, like a friend in the kitchen. Use sentence case. Speak to the cook ("What are we cooking today?", "Peek after six minutes.", "Done, enjoy!"). Tips are one short sentence. No jargon, no emoji, and no piles of exclamation marks.

## Accessibility

- Text contrast is at least 4.5:1. The token pairings above already pass, so don't pair navy-muted with anything but white or cream.
- Every control is a `Pressable` with an `accessibilityRole` (`button`, `link`, `checkbox`…). Icon-only controls need an `accessibilityLabel`; checkboxes and tabs set `accessibilityState`. Screen titles get `accessibilityRole="header"`. `<Doodle>` is already hidden from screen readers.
- Respect the phone's Reduce Motion setting with `useReducedMotion()`. The only motion in Crumbs is a gentle bob on hero doodles.
- Let text scale with the phone's text-size setting (don't set `allowFontScaling={false}`), and check that screens still fit, scrolling if needed.