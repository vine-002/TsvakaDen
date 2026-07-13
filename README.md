TsvakaDen v7.2 - Full Django project with dedicated Add Property page (price, pictures, rules).

## iOS / Android app

See [`mobile/README-MOBILE.md`](mobile/README-MOBILE.md) — wraps this site
in a native app shell (Capacitor) for the App Store and Play Store.

## Deploying to Render

This project is already set up for Render: `build.sh` (build steps), `render.yaml`
(one-click Blueprint), `whitenoise` for static files, and Postgres support via
`dj-database-url`.

### Option A — Blueprint (recommended, fewest steps)

1. Push this project to a GitHub repo.
2. In Render: **New +** → **Blueprint** → connect the repo. Render reads
   `render.yaml` and creates both the web service and a free Postgres database
   automatically, and generates `DJANGO_SECRET_KEY` for you.
3. Once it's deployed, open the **Shell** tab on the web service and run:
   ```
   python manage.py createsuperuser
   ```
4. Done — your app is live at `https://<your-service-name>.onrender.com`.

### Option B — Manual web service

1. **New +** → **Web Service** → connect your repo.
2. Build command: `./build.sh`
3. Start command: `gunicorn tsvakaden.wsgi:application`
4. Add a Postgres database (**New +** → **PostgreSQL**, free tier is fine), then
   copy its **Internal Database URL** into the web service's `DATABASE_URL`
   environment variable.
5. Set these environment variables on the web service:
   - `DJANGO_SECRET_KEY` — generate one, e.g.
     `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
   - `DJANGO_DEBUG` = `False`
   - (leave `DJANGO_ALLOWED_HOSTS` unset — Render's own hostname is picked up
     automatically; only set this if you're adding a custom domain)
6. Deploy, then use the **Shell** tab to run `python manage.py createsuperuser`.

### ⚠️ Media uploads on Render's free tier

Render's free/starter web services use an **ephemeral filesystem** — anything
written to disk after the build step (including property photos and landlord
verification documents saved to `/media`) is **deleted on every redeploy or
restart**. This project doesn't include cloud storage out of the box.

- Fine for a demo/testing deploy.
- For real users, either add a
  [Render Persistent Disk](https://render.com/docs/disks) (paid, keeps `/media`
  across deploys) or switch `DEFAULT_FILE_STORAGE` to something like
  `django-storages` with S3/Cloudinary so uploads survive redeploys and scale
  across multiple instances.

## Before deploying (general)

1. Copy `.env.example` to `.env` and fill in real values (secret key, allowed hosts, etc.),
   or set the same variables in your hosting platform's environment settings.
2. Install dependencies: `pip install -r requirements.txt`
3. Run migrations: `python manage.py migrate`
4. Create an admin account: `python manage.py createsuperuser`
5. Collect static files: `python manage.py collectstatic`
6. Make sure your web server / hosting platform does **not** serve
   `/media/verification/` directly to the public — landlord verification
   documents (national ID, water bill) are only meant to be reachable
   through the app's own access-controlled view
   (`accounts:view_verification_document`), not as static files. When
   `DEBUG=False`, Django itself stops serving `/media/` automatically —
   just don't add a separate static rule for that path in nginx/S3/etc.

## Fixes applied in this pass

- **Fixed a fatal startup bug**: `manage.py`/`wsgi.py` referenced a
  `tsvakaden_v72` settings module that didn't exist; the actual package
  was `unihaven_v72`. The app could not start before this fix. The
  project package has since been renamed to `tsvakaden` to match the
  product name throughout.
- `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` now come from environment
  variables instead of being hardcoded, and production-only hardening
  (HSTS, secure cookies, SSL redirect) is enabled automatically when
  `DEBUG=False`.
- Added real password validators (minimum length, common-password check,
  etc.) — previously any password, including a single character, was
  accepted.
- Removed the `debug_notifications` view's public exposure: it now
  requires staff access instead of just being logged in. Previously any
  student or landlord could see every other user's notifications and
  watchlist.
- Removed ~65 leftover debug `print()` statements that logged user data
  (including raw signup form data) to the server console.
- Signup views now use validated Django forms instead of hand-rolled
  `request.POST` parsing, and no longer leak raw exception text back to
  the user.
- Verification documents (national ID, water bill):
  - Switched from `ImageField` to `FileField` — PDFs were silently
    rejected before despite being an advertised, allowed type.
  - Uploads are now validated by sniffing the actual file bytes, not just
    the browser-supplied (spoofable) `content_type` header.
  - Files are stored under randomized, per-user paths instead of their
    original filenames, and are served through a new access-controlled
    view rather than a public, guessable media URL. Only the owning
    landlord or staff can view them.
- Removed a bundled Windows virtualenv (`activate/`, ~14MB) that had been
  zipped into the project by mistake, and added a `.gitignore` /
  `.env.example` so this doesn't happen again.

## Run locally

```
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
