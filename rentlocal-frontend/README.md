# RentLocal frontend

HTML, CSS and vanilla JavaScript, connected to the Django API. No build step.

## Run
```powershell
cd rentlocal-frontend
python -m http.server 5500
```
Open http://localhost:5500 (the backend must be running on http://localhost:8000).

## Pointing at a different API
Edit only `assets/js/config.js`. On localhost it uses `http://localhost:8000/api`; on any other host it uses same-origin `/api` (the nginx setup in `../deploy`). Currency label, support email, image limits and the default map view are in the same file.

## JavaScript files (load order matters)
| File | Purpose |
|---|---|
| `config.js` | Settings; the only file to change per environment |
| `api.js` | API helper: auth header, JSON/multipart, error handling, session storage |
| `main.js` | Shared helpers, listing card, auth-aware header/footer, page dispatch |
| `auth.js` | Login and registration forms |
| `location.js` | Visitor position, map picker dialog, Leaflet loader |
| `pricing.js` | Price formatting |
| `search.js`, `filters.js` | Home search box; browse page filtering (done by the API) |
| `map.js`, `image-upload.js`, `listing-form.js` | Add/edit listing |
| `pages.js` | Home, details, dashboard, my listings, profile |
| `validation.js`, `navigation.js` | Form validation; mobile menu |

The login token is kept in the browser's localStorage and sent as `Authorization: Token <key>`. All text from the API is escaped before it is shown.
