# Backend

## Gotchas

- `DJANGO_SECRET_KEY` is read with `os.environ[...]`, so Django will not start (`KeyError`) unless `backend/.env` exists or the variable is set.
- Token verification only works with Supabase's asymmetric signing keys. There is no legacy shared-secret (HS256) support.
- Auth tests (`api/tests.py`) sign tokens with a locally generated EC key and mock `get_jwks_client`, so they don't need network access or a Supabase project. Recipe parser tests mock the `Groq` client (`ai_providers.groq_provider.Groq`), so they need no key.
- `DEBUG` defaults to `False`. Set `DJANGO_DEBUG=True` in `.env` for local work. The DRF browsable API is only turned on when `DEBUG` is true; otherwise responses are JSON only.
- **Supabase connection**: use the session pooler string (port 5432) with `?sslmode=require`. The direct `db.<ref>.supabase.co` host is IPv6-only and fails on many networks. Only if the transaction pooler (port 6543) is used, set `DATABASE_TRANSACTION_POOLER=True` and `DATABASE_CONN_MAX_AGE=0`.
- The backend has no SQLite fallback, so Postgres must be running even for `manage.py test`. The test runner creates a `test_meal_prep` database, so the DB user needs the `CREATEDB` privilege. The Docker user has it. A user made with plain `createuser -P` does not; grant it with `ALTER USER meal_prep CREATEDB;`.
- **Dependencies:** list direct dependencies in `requirements.in`, then run `pip-compile --strip-extras requirements.in` (with `pip-tools` installed in the venv) to regenerate the fully pinned `requirements.txt`. Never edit `requirements.txt` by hand; commit both files. `pip-compile --upgrade-package <name> --strip-extras requirements.in` bumps one package.
