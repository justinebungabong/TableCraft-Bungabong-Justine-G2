# TableCraft

TableCraft is a Django restaurant operations app that connects staff onboarding,
table QR codes, the customer menu, and the station dashboard. This repository
contains the Project Development 2 (PD2) vertical slice and the Project
Development 3 (PD3) hardening pass. PD3 adds no new customer-facing feature; it
makes the delivered features safe, validated, and testable. PD4 deploys the app
to Render + hosted Supabase PostgreSQL and ships the Final SDD; no customer
ordering feature is added.

## Production deployment

- **Deployment Link:** https://tablecraft-bungabong-justine-g2.onrender.com
- **GitHub Repository Link:** https://github.com/justinebungabong/TableCraft-Bungabong-Justine-G2
- **Deployed Branch:** `main` (following `work-branch` → `develop` → `main` via merge commits)
- **Hosting Stack:** Render Web Service (Python 3.13 + Gunicorn + WhiteNoise) + hosted Supabase PostgreSQL
- **Production Ordering Gate:** `ORDERING_ENABLED=false` (`POST /pos/api/table/<qr_token>/submit/` safely returns HTTP `503` without writing orders)
- **Final SDD:** `docs/TableCraft-Bungabong-Justine-G2-SDD.pdf`

### Test accounts per role (test passwords only)

| Role | Username | Test Password | Access Scope & Notes |
|------|----------|---------------|----------------------|
| **Owner** | `owner` | `datskrazy` | `role=MANAGER`, `is_superuser=True`. Full admin: staff onboarding/editing/activation, Tables & QR (`/pos/tables/`), Menu (`/pos/menu/`), profile, and password. |
| **Manager** | `Metch` | `inday123` | `role=MANAGER`, `is_superuser=False`. Menu maintenance (`/pos/menu/`), read-only staff roster on `/dashboard/`, profile, and password. No Tables & QR or staff admin. |
| **Cashier** | `cashier_test` | `datskrazy` | `role=CASHIER`. Operations station-ready view (`/dashboard/`), profile, and password. Denied (`403`) on `/pos/tables/` and `/pos/menu/`. |
| **Kitchen** | `Kent` | `gemma123` | `role=KITCHEN`. Operations station-ready view (`/dashboard/`), profile, and password. Denied (`403`) on `/pos/tables/` and `/pos/menu/`. |
| **Customer** | *(No login)* | *(None)* | Unauthenticated public access by opening an active table QR link (`/pos/table/<qr_token>/`) to browse active categories, PHP prices, and live availability. |

> **Security note:** All passwords above are dedicated test-only credentials created for evaluation. No personal passwords, `SECRET_KEY` values, Render API keys, or Supabase database credentials are stored in Git. The deactivated sample account `Clark` is intentionally inactive to demonstrate roster status and cannot sign in.

### Deployment steps followed

1. **Prepare production settings on a work branch (`deploy/production-settings`):**
   - Added `gunicorn` and `whitenoise` to `requirements.txt` and wired `WhiteNoiseMiddleware` + `CompressedManifestStaticFilesStorage` in `tablecraft/settings.py` (`STATIC_URL=/static/`, `STATIC_ROOT=staticfiles`).
   - Configured reverse-proxy HTTPS and origin security (`SECURE_PROXY_SSL_HEADER`, `USE_X_FORWARDED_HOST`, `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `X_FRAME_OPTIONS="DENY"`, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS`), including automatic support for `RENDER_EXTERNAL_HOSTNAME`.
   - Kept `DB_CONN_MAX_AGE=0` and `ssl_require=True` on `dj_database_url.config(...)` so Gunicorn workers and management commands never pin or exhaust Supabase's session pooler.
   - Kept `ORDERING_ENABLED=False` by default so unfinished customer order submission fails closed with HTTP `503`.
2. **Add the Render blueprint (`render.yaml`) and keep secrets out of Git:**
   - Defined the `tablecraft-bungabong-justine-g2` Python 3.13 web service on Render (Singapore region, `branch: main`) with non-secret runtime defaults (`DEBUG=false`, `ORDERING_ENABLED=false`, `DB_CONN_MAX_AGE=0`, `WEB_CONCURRENCY=1`, `SECURE_HSTS_SECONDS=0`, `DJANGO_SETTINGS_MODULE=tablecraft.settings`) and `sync: false` placeholders for secrets.
   - Verified `.env` is ignored by `.gitignore` and documented sanitized placeholders in `.env.example`.
3. **Run pre-release checks and isolated regression tests locally:**
   - Executed `python manage.py check`, `python manage.py makemigrations --check --dry-run`, and `python manage.py test` (239 tests passing against in-memory SQLite without touching Supabase).
4. **Follow the GitHub branching strategy to `main`:**
   - Opened a Pull Request from `deploy/<task>` (and `fix/<issue>` when applicable) into `develop` and merged using **Create a merge commit** (no squash or rebase).
   - Opened a release Pull Request from `develop` into `main` and merged using **Create a merge commit** so Render deploys exclusively from `main`.
5. **Provision the Render Web Service and configure environment secrets:**
   - Connected the public GitHub repository `TableCraft-Bungabong-Justine-G2` to Render (`main` branch).
   - Set secret environment variables in the Render dashboard only:
     - `SECRET_KEY` — long cryptographically random Django secret key.
     - `DATABASE_URL` — hosted Supabase PostgreSQL connection string (never SQLite or localhost).
     - `ALLOWED_HOSTS` — `tablecraft-bungabong-justine-g2.onrender.com`
     - `CSRF_TRUSTED_ORIGINS` — `https://tablecraft-bungabong-justine-g2.onrender.com`
6. **Execute the Render build and start pipeline:**
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput`
   - **Start Command:** `python manage.py migrate --noinput && gunicorn tablecraft.wsgi:application --bind 0.0.0.0:$PORT --workers 1` (never `python manage.py runserver` in production).
   - Verified all migrations through `pos/0002_order_constraints.py` applied cleanly against Supabase PostgreSQL.
7. **Verify production seed data and test in an incognito browser:**
   - Confirmed active dining tables (`T1`, `T2`, `T3`), active menu categories and PHP-priced items, all four role test accounts (`owner`, `Metch`, `cashier_test`, `Kent`), and zero order rows in Supabase.
   - Tested `https://tablecraft-bungabong-justine-g2.onrender.com` in a private/incognito window to confirm public HTTPS access without Render login, `DEBUG=False`, branded `404`/`403` error pages, WhiteNoise static assets and offline-vendored QR canvas rendering, role-based access per test account, public customer QR menu browsing, and HTTP `503` on order submission.

## Increment summary

### Project Development 1 — standard features

The PD1 features remain the foundation of the app:

- Staff sign-in, sign-out, and role-based access.
- Owner-only staff onboarding and staff editing through **Add staff member**.
- Profile editing, including an optional profile photo.
- Password change flow.
- Operations dashboard with an active staffing summary.

Roles are `CASHIER`, `KITCHEN`, and `MANAGER`. A Django superuser is the **Owner**
and has the full staff-management superset.

### Project Development 2 — core feature description

The PD2 core feature is **Owner Table and QR Code Management**.

The Owner can:

- Register a dining table or booth with a short, human-readable label.
- Get a unique QR code for that table.
- Open the public table menu from the table list.
- Rotate a QR token when a printed code is lost or exposed. The old link stops
  working immediately.
- Deactivate or reactivate a table. A deactivated table's QR menu returns a
  branded `404`, so removed tables cannot be used by customers.

Table labels are normalized to uppercase, limited to 10 characters, restricted
to letters, numbers, spaces, hyphens, and underscores, and checked for
case-insensitive duplicates. QR tokens are generated with Django's
`secrets.token_urlsafe`, so they are not based on the table's primary key.

### Project Development 3 — hardening

PD3 hardens the PD2 core feature and the PD1 standard features:

- Server-side validation and bounded form values.
- Database-level `CHECK` and uniqueness constraints for orders and menu data.
- Atomic order saving and fail-closed ordering while the lifecycle is incomplete.
- Branded `403`, `404`, and `500` pages.
- Confirmation prompts for deactivation, QR rotation, and archive actions.
- An automated regression suite that runs on in-memory SQLite, never on the
  live Supabase database.
- The PD3 report PDF in `docs/TableCraft-Bungabong-Justine-G2-PD3.pdf`.

Customer ordering is intentionally switched off in this build
(`ORDERING_ENABLED=false`). The menu is browsable, but submitting an order
returns `503`; payment/kitchen/status workflow is not shipped.

## Setup steps

### 1. Prerequisites

- Python 3.12+ (Python 3.13 was used during development).
- PostgreSQL/Supabase connection string.
- Git.

### 2. Clone and create a virtual environment

Windows (PowerShell):

```powershell
git clone https://github.com/justinebungabong/TableCraft-Bungabong-Justine-G2.git
cd TableCraft-Bungabong-Justine-G2
py -3 -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

macOS/Linux:

```bash
git clone https://github.com/justinebungabong/TableCraft-Bungabong-Justine-G2.git
cd TableCraft-Bungabong-Justine-G2
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure the environment

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

or:

```bash
cp .env.example .env
```

Then fill in real values. Do not commit `.env`.

```dotenv
SECRET_KEY=replace-with-a-long-random-secret
DEBUG=false
ALLOWED_HOSTS=127.0.0.1,localhost,<deployment-domain>
CSRF_TRUSTED_ORIGINS=https://<deployment-domain>
DATABASE_URL=postgres://user:password@host:5432/tablecraft
STATIC_ROOT=staticfiles
MEDIA_ROOT=media
SECURE_HSTS_SECONDS=0
DB_CONN_MAX_AGE=0
ORDERING_ENABLED=false
```

Notes:

- `DATABASE_URL` must point to the Supabase PostgreSQL connection string.
- `DB_CONN_MAX_AGE=0` avoids pinning sessions on Supabase's limited session
  pooler. Raise it only if your pooler has a higher connection cap.
- `DEBUG=false` is the production setting. Add your deployed hostname to
  `ALLOWED_HOSTS`, and `https://` + same hostname to `CSRF_TRUSTED_ORIGINS`.
- `ORDERING_ENABLED` must stay `false`; customer ordering is not shipped.
- Rotate the database password if it was ever shared outside the team.

### 4. Apply migrations

```powershell
python manage.py migrate
```

This also applies `pos/0002_order_constraints.py`, which adds the PD3 database
constraints.

### 5. Create the Owner account

```powershell
python manage.py createsuperuser
```

A superuser is displayed as **Owner** and can manage staff, tables/QR codes, and
the menu. Additional staff can be created from **Add staff member** after
signing in.

### 6. Prepare static files

For local development, run Django with `DEBUG=True` and `runserver`. Static
collection is production behavior:

```powershell
python manage.py collectstatic
python manage.py runserver 127.0.0.1:8000
```

In deployment, `DEBUG=false`, `STATIC_ROOT=staticfiles`, `collectstatic` runs
during build, and WhiteNoise serves `/static/`. No `--insecure` in production.

Open <http://127.0.0.1:8000/accounts/login/> and sign in. The main pages after
login are:

- `/dashboard/` — operations and staff summary.
- `/pos/tables/` — Owner table registry and QR codes.
- `/pos/menu/` — Owner/Manager category and item maintenance.
- `/accounts/profile/` — staff profile and photo.
- `/accounts/password-change/` — password change.

Uploaded profile photos are served from `MEDIA_ROOT` at `/media/` when files
exist. Durable production persistence needs object storage or a persistent
volume; Render free disk is not a guarantee across redeploys/restarts.

## Running the tests

Run the full suite from the project root with the virtual environment active:

```powershell
python manage.py test
```

If the virtual environment is not activated:

```powershell
.\venv\Scripts\python.exe manage.py test
```

macOS/Linux:

```bash
python3 manage.py test
```

The tests are safe to run against a development machine because
`tablecraft/settings.py` replaces `DATABASES["default"]` with in-memory SQLite
when the `test` command is used. The suite does **not** read or write the live
Supabase database.

Useful variants:

```powershell
python manage.py test pos
python manage.py test accounts
python manage.py test tablecraft
python manage.py test pos.tests.TablesTests
python manage.py test --verbosity 2
```

A healthy run ends with `OK`, for example:

```text
Ran 239 tests in 99s

OK
```

Before merging or deploying, also run:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
```

Both should report no issues and no missing migrations.

## Reports

- `docs/TableCraft-Bungabong-Justine-G2-PD2.pdf` — PD2 core feature report.
- `docs/TableCraft-Bungabong-Justine-G2-PD3.pdf` — PD3 hardening report.
- `docs/TableCraft-Bungabong-Justine-G2-SDD.pdf` — PD4 Final SDD (Version 2.0, as-built).
