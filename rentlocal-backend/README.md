# RentLocal backend (Django + DRF + PostGIS)

REST API for the RentLocal frontend. Version 1: no payments, no in-app messaging, one account type (every user can be both renter and owner).

## Project layout
```
config/            settings, urls, wsgi/asgi
apps/accounts/     custom User (email login), register/login/logout/profile
apps/categories/   Category (admin-managed, public read-only API)
apps/locations/    Location (users enter their own, PostGIS point)
apps/listings/     Listing, RentalPrice, ProductImage, search, contact owner
media/listings/    uploaded photos (development)
```

## Run locally on Windows (step by step)
1. **Python 3.12**: install from python.org and tick "Add Python to PATH".
2. **PostgreSQL 16**: install with the EDB installer. Remember the `postgres` password. At the end open **Stack Builder**, choose your server, then *Spatial Extensions > PostGIS* and install it.
3. **OSGeo4W (GDAL/GEOS libraries for GeoDjango)**: download `osgeo4w-setup.exe` from osgeo.org, choose *Express Install*, select **GDAL**, and install to `C:\OSGeo4W`.
4. **Create the database** (open *SQL Shell (psql)* and log in as `postgres`):
   ```sql
   CREATE DATABASE rentlocal;
   \c rentlocal
   CREATE EXTENSION postgis;
   ```
5. **Install packages** (PowerShell, inside `rentlocal-backend`):
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
6. **Edit `.env`**: set `DB_PASSWORD` (your postgres password) and replace `DJANGO_SECRET_KEY` with your own long random text. If Django says it cannot find GDAL, run `dir C:\OSGeo4W\bin\gdal*.dll` and add that file to `.env`, e.g. `GDAL_LIBRARY_PATH=C:\OSGeo4W\bin\gdal309.dll` (same idea for `GEOS_LIBRARY_PATH`).
7. **Create tables and an admin user**:
   ```
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```
8. Open http://127.0.0.1:8000/admin/ and add a few **Categories** (the API is read-only for categories).
9. **Run the tests** (the test database also needs the postgis extension, so use a superuser such as `postgres` in `.env`):
   ```
   python manage.py test
   ```
10. **Frontend**: in another window run `python -m http.server 5500` inside `rentlocal-frontend`, then open http://localhost:5500.

## API
Send the token from login on protected calls: `Authorization: Token <key>`.

| Method and path | Who | What |
|---|---|---|
| POST `/api/auth/register/` | anyone | `name, email, phone_number, password` -> token + user |
| POST `/api/auth/login/` | anyone | `email, password` -> token + user |
| POST `/api/auth/logout/` | logged in | deletes the token |
| GET/PATCH `/api/auth/profile/` | logged in | own profile (`name`, `phone_number`; email is read-only) |
| GET `/api/categories/` | anyone | category list |
| GET/POST `/api/locations/`, GET/PUT/PATCH/DELETE `/api/locations/<id>/` | logged in | your own locations only |
| GET `/api/listings/` | anyone | browse and search (see filters below) |
| GET `/api/listings/<id>/` | anyone | detail with approximate location |
| POST `/api/listings/` | logged in | create |
| PUT/PATCH/DELETE `/api/listings/<id>/` | owner | edit / delete |
| GET `/api/listings/mine/` | logged in | my listings dashboard (exact location included) |
| POST `/api/listings/<id>/images/` | owner | multipart field `image`, max 5, JPG/PNG/WebP, 5 MB |
| DELETE `/api/listings/<id>/images/<image_id>/` | owner | remove an image |
| GET/PUT/PATCH `/api/listings/<id>/prices/` | owner | rental prices |
| POST `/api/listings/<id>/contact/` | logged in | body `{"latitude":..,"longitude":..}` -> phone number if you are inside the coverage radius |

**Create listing body**
```json
{"title":"Canon camera","description":"Body and lens","category":1,"location":3,
 "status":"active","prices":{"hourly_price":"300","daily_price":"2000","weekly_price":null,"monthly_price":null}}
```
Create a location first (`POST /api/locations/`), then use its id. At least one price is required and each must be above 0.

**Search filters** (all optional): `search`, `category` (id), `country`, `province`, `district`, `city`, `lat` + `lng` + `radius_km`, `page`.

## Privacy and radius rules
- Public list/detail responses never include the phone number, email or exact coordinates. They show area names, coordinates rounded to 2 decimals (about 1 km) and a distance rounded up to 0.5 km.
- With `lat`/`lng`, a listing only appears if the searcher is within `radius_km` **and** inside the owner's coverage radius. This is checked in the database.
- Without `lat`/`lng` you can still browse, but the phone number is only released by the `contact` endpoint, to a logged-in user inside the coverage radius (or the owner). The frontend then uses `tel:` with the returned `tel_link`.
- Passwords are hashed by Django. Auth and contact endpoints are rate limited. Secrets live in `.env`, which is git-ignored.

## Status of this build
Tested against a real PostgreSQL 16 + PostGIS database: `manage.py check`, `check --database default`, migrations from a blank database, and the full test suite (34 tests) all pass. The frontend is connected to this API and covered by a real-browser test (`tests/e2e/test_browser.py`).

Added during integration: logins expire after `RENTLOCAL_TOKEN_TTL_HOURS` (default 168 = 7 days); login and register ignore any stale token; an owner fetching their own listing sees the exact location (everyone else sees the approximate one); deleting a listing or photo also deletes the files; `GET /api/health/`; `python manage.py seed_categories` (idempotent starter categories); production settings in `config/settings_production.py`.

Known limitation: the contact check trusts the coordinates the renter's browser reports, so a determined user can spoof them. There is no way to verify a location without extra infrastructure (for example a mobile app with device attestation).
