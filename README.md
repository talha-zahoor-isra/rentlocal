# RentLocal: Find. Rent. Call.

- `rentlocal-backend/` Django + DRF + PostGIS API (see its README)
- `rentlocal-frontend/` static HTML/CSS/JS (see its README)
- `deploy/`, `docker-compose.prod.yml` production-style stack (nginx + gunicorn); not used for local development
- `tests/e2e/` real-browser test

## Run locally (Windows PowerShell)
```powershell
cd RentLocal\rentlocal-backend
docker compose up -d
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_categories   # optional, only adds missing starter categories
docker compose exec backend python manage.py createsuperuser   # optional, for /admin/
```
In a second window:
```powershell
cd RentLocal\rentlocal-frontend
python -m http.server 5500
```
Open http://localhost:5500. Stop with `docker compose stop`. Never use `docker compose down -v`; it deletes the database.

## Tests
```powershell
docker compose exec backend python manage.py test
```
Browser test (needs both servers running): `pip install playwright pillow` then `playwright install chromium` then `python tests/e2e/test_browser.py`.
