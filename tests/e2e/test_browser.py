"""End-to-end browser test for RentLocal. Drives real Chromium against a running backend (8000) and frontend (5500).

Needs: pip install playwright pillow && playwright install chromium
Run:   python tests/e2e/test_browser.py
Offline-friendly: Leaflet and map tiles are served locally (set LEAFLET_DIR to a folder holding leaflet.js/leaflet.css).
Uses throwaway accounts with random emails; it deletes the listing it creates but leaves the test users.
"""
import io, json, os, random, re, string, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image

FRONT, API = "http://localhost:5500", "http://localhost:8000/api"
OUT = Path(os.getenv("E2E_OUT", "e2e-output")); OUT.mkdir(exist_ok=True)
LEAFLET_DIR = Path(os.getenv("LEAFLET_DIR", "")) if os.getenv("LEAFLET_DIR") else None
tag = "".join(random.choices(string.ascii_lowercase, k=6))
OWNER = dict(name="Olivia Owner", email=f"owner_{tag}@example.com", phone="+92 300 1234567", pw="Tr1cky-Passw0rd!")
RENTER = dict(name="Rami Renter", email=f"renter_{tag}@example.com", phone="+92 300 7654321", pw="Tr1cky-Passw0rd!")
CHAKWAL, NEAR, FAR = (32.9328, 72.8553), (32.95, 72.86), (33.57, 73.06)
results, console_problems = [], []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name + (f"   [{detail}]" if detail and not cond else ""))


def png(path, size=(300, 200), color="green", noise=False):
    img = Image.frombytes("RGB", size, os.urandom(size[0] * size[1] * 3)) if noise else Image.new("RGB", size, color)
    img.save(path, "PNG" if str(path).endswith("png") else "JPEG")
    return str(path)


def attach(page, label):
    page.on("console", lambda m: m.type == "error" and console_problems.append(f"[{label}] console: {m.text}"))
    page.on("pageerror", lambda e: console_problems.append(f"[{label}] pageerror: {e}"))
    page.on("requestfailed", lambda r: print(f"      (request failed [{label}]: {r.url[:70]} {r.failure})"))


def route_assets(ctx):
    def leaflet(route):
        url = route.request.url
        if LEAFLET_DIR and url.endswith("leaflet.js"):
            return route.fulfill(path=str(LEAFLET_DIR / "leaflet.js"), content_type="application/javascript")
        if LEAFLET_DIR and url.endswith("leaflet.css"):
            return route.fulfill(path=str(LEAFLET_DIR / "leaflet.css"), content_type="text/css")
        return route.fulfill(status=200, content_type="image/png", body=PIXEL)
    buf = io.BytesIO(); Image.new("RGBA", (1, 1)).save(buf, "PNG"); PIXEL = buf.getvalue()
    ctx.route(re.compile(r"https://(unpkg\.com|[abc]\.tile\.openstreetmap\.org)/.*"), leaflet)


def new_ctx(browser, geo=None, mobile=False):
    kw = dict(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True) if mobile else dict(viewport={"width": 1280, "height": 900})
    if geo: kw.update(geolocation={"latitude": geo[0], "longitude": geo[1]}, permissions=["geolocation"])
    ctx = browser.new_context(**kw)
    route_assets(ctx)
    return ctx


def click_map(page, dx=0, dy=0):
    box = page.locator("#leaflet-map").bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2 + dx, box["y"] + box["height"] / 2 + dy)


def main():
    img1, img2 = png(OUT / "a.png", color="seagreen"), png(OUT / "b.jpg", color="goldenrod")
    imgbig = png(OUT / "big.png", size=(1900, 1900), noise=True)   # > 5 MB
    notimg = OUT / "x.txt"; notimg.write_text("hello")
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ---------------- anonymous visitor ----------------
        ctx = new_ctx(browser); page = ctx.new_page(); attach(page, "anon")
        page.goto(f"{FRONT}/index.html"); page.wait_for_selector("#cats a")
        check("Home: categories come from the API (6 real cards)", page.locator("#cats a").count() == 6)
        check("Home: category links use numeric IDs", re.search(r"cat=\d+", page.locator("#cats a").first.get_attribute("href")) is not None)
        page.wait_for_function("!document.querySelector('#nearby').textContent.includes('Loading')")
        check("Home: real listings or an empty state is shown (never stuck loading)", page.locator("#nearby .card").count() > 0 or page.locator("#nearby .empty").count() == 1)
        check("Home: no 'sample/prototype' wording on page", not re.search(r"prototype|sample listings|demo", page.content(), re.I))
        check("Home: search dropdown filled from API", page.locator("#search-cat option").count() == 7)
        page.goto(f"{FRONT}/pages/dashboard.html"); page.wait_for_url(re.compile("login.html"))
        check("Protected page redirects anonymous user to login (with next)", "next=dashboard.html" in page.url)
        page.goto(f"{FRONT}/pages/add-listing.html"); page.wait_for_url(re.compile("login.html"))
        check("Add-listing is protected", "next=add-listing.html" in page.url)

        # ---------------- registration validation ----------------
        page.goto(f"{FRONT}/pages/register.html")
        page.fill("#name", "O"); page.fill("#email", "bad"); page.fill("#phone", "12"); page.fill("#password", "short"); page.fill("#confirm", "different")
        page.check("[name=agree]"); page.click("button[type=submit]")
        check("Register: client validation blocks bad input", page.locator(".field-error:not(:empty)").count() >= 4)
        page.fill("#name", "Olivia Owner"); page.fill("#email", OWNER["email"]); page.fill("#phone", OWNER["phone"])
        page.fill("#password", "12345678"); page.fill("#confirm", "12345678"); page.click("button[type=submit]")
        page.wait_for_selector(".field:has(#password) .field-error:not(:empty)")
        check("Register: server rejects weak password and shows it under the field", "common" in page.inner_text(".field:has(#password) .field-error").lower() or "numeric" in page.inner_text(".field:has(#password) .field-error").lower(), page.inner_text(".field:has(#password) .field-error"))
        page.fill("#password", OWNER["pw"]); page.fill("#confirm", OWNER["pw"]); page.click("button[type=submit]")
        page.wait_for_url(re.compile("dashboard.html"))
        check("Register: real account created, lands on dashboard", "dashboard.html" in page.url)
        check("Nav shows the real user name and Log out", page.locator("#logout").count() == 1 and OWNER["name"] in page.inner_text("#nav"))
        token = page.evaluate("localStorage.getItem('rl.token')")
        check("Token stored from the API response (40 hex chars)", token and re.fullmatch(r"[0-9a-f]{40}", token))
        page.wait_for_selector("#stats .stat")
        check("Dashboard: real stats (0 listings) and empty state", "0" in page.inner_text("#stats") and page.locator("#mine .empty").count() == 1)
        check("Dashboard: no fake 'Calls this month' stats", "Calls this month" not in page.content())

        # ---------------- profile ----------------
        page.goto(f"{FRONT}/pages/profile.html"); page.wait_for_function("document.getElementById('email').value !== ''")
        check("Profile: shows the real account", page.input_value("#email") == OWNER["email"] and page.input_value("#phone") == OWNER["phone"])
        check("Profile: email is read-only", page.get_attribute("#email", "readonly") is not None)
        page.fill("#phone", "+92 300 1234567"); page.fill("#name", "Olivia O. Owner"); page.click("#profile-form button[type=submit]")
        page.wait_for_selector("#form-status:not([hidden])")
        check("Profile: update saved through the API", "saved" in page.inner_text("#form-status").lower())
        OWNER["name"] = "Olivia O. Owner"

        # ---------------- add listing: validation ----------------
        page.goto(f"{FRONT}/pages/add-listing.html"); page.wait_for_selector("#cat option:nth-child(2)", state="attached")
        check("Add: category select holds real API categories with numeric values", page.locator("#cat option").count() == 7 and page.locator("#cat option").nth(1).get_attribute("value").isdigit())
        check("Add: owner phone comes from the profile, no phone input", page.locator("#owner-phone").inner_text() == OWNER["phone"] and page.locator("input[name=phone]").count() == 0)
        check("Add: country/province/district/city are free-text inputs", all(page.locator(f"#{k}").evaluate("e=>e.tagName") == "INPUT" for k in ("country", "province", "district", "city")))
        page.click("button[type=submit]")
        check("Add: empty form is blocked by validation", page.locator(".field-error:not(:empty)").count() >= 5)
        page.fill("#title", f"Canon EOS 90D {tag}"); page.select_option("#cat", index=2); page.fill("#desc", "Body, 18-135mm lens, two batteries and a card.")
        page.fill("#country", "Pakistan"); page.fill("#province", "Punjab"); page.fill("#district", "Chakwal"); page.fill("#city", "Chakwal")
        page.set_input_files("#images", img1); page.click("button[type=submit]")
        check("Add: missing rental price is blocked", "at least one rental price" in page.inner_text("[data-price-group]").lower())
        page.fill("#p-day", "2000.50"); page.fill("#p-hour", "75")
        check("Add: odd prices like 75 and 2000.50 are accepted by the form (no step trap)", page.eval_on_selector("#p-hour", "e=>e.checkValidity()") and page.eval_on_selector("#p-day", "e=>e.checkValidity()"))
        page.click("button[type=submit]")
        check("Add: cannot publish without choosing a map location", "map" in page.inner_text("#map-error").lower())
        check("Map: Leaflet map rendered", page.locator("#leaflet-map.leaflet-container").count() == 1)
        check("Map: no marker is pre-placed at a hidden default", page.locator(".leaflet-marker-icon").count() == 0 and page.input_value("[name=lat]") == "")

        # ---------------- map interaction ----------------
        click_map(page, 40, 20)
        lat1, lng1 = page.input_value("[name=lat]"), page.input_value("[name=lng]")
        check("Map: click selects coordinates and shows marker + circle", lat1 != "" and page.locator(".leaflet-marker-icon").count() == 1 and page.locator("path.leaflet-interactive").count() == 1)
        m = page.locator(".leaflet-marker-icon").bounding_box()
        page.mouse.move(m["x"] + m["width"] / 2, m["y"] + m["height"] / 2); page.mouse.down(); page.mouse.move(m["x"] + 90, m["y"] + 60, steps=8); page.mouse.up()
        check("Map: dragging the marker updates the coordinates", page.input_value("[name=lat]") != lat1 and page.input_value("[name=lng]") != lng1)
        r0 = page.locator("path.leaflet-interactive").bounding_box()["width"]
        page.fill("#radius", "30") if False else page.evaluate("(()=>{const r=document.getElementById('radius');r.value=30;r.dispatchEvent(new Event('input',{bubbles:true}))})()")
        r1 = page.locator("path.leaflet-interactive").bounding_box()["width"]
        check("Map: radius slider resizes the coverage circle immediately", r1 > r0 * 2 and page.inner_text("#radius-out") == "30 km", f"{r0}->{r1}")
        # The real test coordinates: set the pin precisely via the page's map API, as a user zooming in would
        page.evaluate(f"RL.map.set({CHAKWAL[0]}, {CHAKWAL[1]}, 10)")
        check("Map: coordinates text updated", f"{CHAKWAL[0]:.6f}" in page.inner_text("#coords-out"))

        # ---------------- images: client-side rules ----------------
        page.set_input_files("#images", [notimg]); check("Images: non-image rejected client-side", "Only JPG" in page.inner_text("#images-error"))
        page.set_input_files("#images", [imgbig]); check("Images: >5 MB rejected client-side", "over 5 MB" in page.inner_text("#images-error"))
        page.set_input_files("#images", [png(OUT / f"m{i}.png", color=("red", "blue", "orange", "purple", "pink")[i]) for i in range(5)])
        check("Images: previews shown and capped at 5 total (1 earlier + 4)", page.locator("#previews figure").count() == 5 and page.is_disabled("#images"))
        page.locator("#previews figure button").nth(4).click(); page.locator("#previews figure button").nth(3).click(); page.locator("#previews figure button").nth(2).click()
        check("Images: remove buttons work", page.locator("#previews figure").count() == 2)
        page.set_input_files("#images", [img2])
        check("Images: re-enabled after removal; 3 previews", page.locator("#previews figure").count() == 3)

        # ---------------- publish ----------------
        with page.expect_response(lambda r: r.url.endswith("/api/listings/") and r.request.method == "POST") as lr:
            page.click("button[type=submit]")
        create = lr.value
        check("Publish: POST /api/listings/ -> 201", create.status == 201, str(create.status))
        page.wait_for_url(re.compile(r"listing-details.html\?id=\d+"))
        lid = int(re.search(r"id=(\d+)", page.url).group(1))
        mine = page.evaluate(f"fetch('{API}/listings/{lid}/', {{headers:{{Authorization:'Token '+localStorage.getItem('rl.token')}}}}).then(r=>r.json())")
        check("Publish: location saved first, listing uses numeric location + category IDs", isinstance(mine["location"]["id"], int) and isinstance(mine["category"], int))
        check("Publish: exactly the 3 chosen photos were uploaded", len(mine["images"]) == 3, str(len(mine["images"])))
        page.wait_for_selector("h1")
        check("Details: title, description and prices from the API", f"Canon EOS 90D {tag}" in page.inner_text("h1") and "2,000.5" in page.inner_text(".rates") and "Per week" in page.inner_text(".rates") and "Not offered" in page.inner_text(".rates"))
        check("Details: real photos shown with gallery thumbnails", page.locator("#gmain img").count() == 1 and page.locator(".thumbs button").count() == 3)
        page.locator(".thumbs button").nth(1).click(); check("Details: thumbnail switches the photo", page.locator(".thumbs button").nth(1).get_attribute("aria-pressed") == "true")
        page.wait_for_function("document.querySelector('#gmain img').naturalWidth>0")
        check("Details: owner sees 'Edit your listing' instead of Call", page.locator("text=Edit your listing").count() == 1 and page.locator("#call-btn").count() == 0)
        page.screenshot(path=str(OUT / "owner-details.png"), full_page=True)

        # ---------------- edit ----------------
        page.goto(f"{FRONT}/pages/edit-listing.html?id={lid}"); page.wait_for_function("document.getElementById('title').value!==''")
        check("Edit: form prefilled from the API", page.input_value("#title") == f"Canon EOS 90D {tag}" and page.input_value("#city") == "Chakwal" and page.input_value("#p-day") == "2000.50")
        check("Edit: real Leaflet map restored with exact saved pin and radius", page.locator(".leaflet-marker-icon").count() == 1 and abs(float(page.input_value("[name=lat]")) - CHAKWAL[0]) < 1e-5 and page.inner_text("#radius-out") == "10 km")
        check("Edit: existing 3 photos listed with delete buttons", page.locator("#previews figure").count() == 3)
        page.once("dialog", lambda d: d.accept()); 
        with page.expect_response(lambda r: "/images/" in r.url and r.request.method == "DELETE") as dr:
            page.locator("#previews figure button").first.click()
        check("Edit: delete photo -> DELETE .../images/<id>/ 204", dr.value.status == 204, str(dr.value.status))
        check("Edit: photo removed from UI", page.locator("#previews figure").count() == 2)
        page.fill("#title", f"Canon EOS 90D {tag} updated"); page.fill("#p-week", "11000"); page.fill("#p-hour", ""); page.select_option("#status", "paused")
        with page.expect_response(lambda r: re.search(r"/listings/\d+/$", r.url) and r.request.method == "PATCH") as pr:
            page.click("button[type=submit]")
        check("Edit: PATCH listing -> 200", pr.value.status == 200, str(pr.value.status))
        page.wait_for_url(re.compile("listing-details"))
        pub = page.evaluate(f"fetch('{API}/listings/{lid}/').then(r=>r.status)")
        check("Paused listing is hidden from the public (404)", pub == 404)
        # remove all prices -> server rule shown
        page.goto(f"{FRONT}/pages/edit-listing.html?id={lid}"); page.wait_for_function("document.getElementById('title').value!==''")
        page.fill("#p-day", ""); page.fill("#p-week", ""); page.click("button[type=submit]")
        check("Edit: removing every price is refused", "at least one rental price" in page.inner_text("[data-price-group]").lower())
        page.fill("#p-day", "2000"); page.select_option("#status", "active"); page.click("button[type=submit]"); page.wait_for_url(re.compile("listing-details"))
        owner_state = ctx.storage_state()

        # ---------------- renter in a separate browser context ----------------
        rctx = new_ctx(browser, geo=NEAR); rp = rctx.new_page(); attach(rp, "renter")
        rp.goto(f"{FRONT}/pages/browse.html?q={tag}"); rp.wait_for_selector("#results .card")
        check("Browse: listing from the real backend shown", rp.locator("#results .card").count() == 1 and tag in rp.inner_text("#results"))
        check("Browse: card shows real photo, price, approx place", rp.locator("#results .card-media img").count() == 1 and "Rs 2,000" in rp.inner_text("#results") and "Chakwal" in rp.inner_text("#results"))
        check("Browse: distance slider disabled until a location is set", rp.is_disabled("#distance"))
        html = rp.content() + rp.inner_text("body")
        check("Privacy: no phone number anywhere on the public browse page", "1234567" not in html and OWNER["phone"] not in html)
        listing_json = rp.evaluate(f"fetch('{API}/listings/').then(r=>r.text())")
        check("Privacy: public API response has no phone/email/exact coords", not any(s in listing_json for s in ("1234567", OWNER["email"], f"{CHAKWAL[0]}", f"{CHAKWAL[1]}")))
        rp.fill("#q", "zzzz-nothing"); rp.wait_for_selector("#results .empty")
        check("Browse: empty search result state", "No listings match" in rp.inner_text("#results") and "0 listings" in rp.inner_text("#count"))
        rp.fill("#q", tag); rp.wait_for_selector("#results .card"); check("Browse: title search", rp.locator("#results .card").count() == 1)
        rp.select_option("#category", index=2); rp.wait_for_function("document.querySelectorAll('#results .card').length>0")
        check("Browse: category filter matches", rp.locator("#results .card").count() == 1)
        rp.select_option("#category", index=1); rp.wait_for_selector("#results .empty"); check("Browse: other category -> empty", True)
        rp.select_option("#category", ""); rp.fill("#city", "chakwal"); rp.wait_for_selector("#results .card")
        check("Browse: city filter (case-insensitive, free text)", rp.locator("#results .card").count() == 1)
        rp.fill("#city", "Nowhereville"); rp.wait_for_selector("#results .empty"); rp.fill("#city", ""); rp.wait_for_selector("#results .card")
        check("Browse: location text boxes get suggestions from results", rp.locator("#dl-city option").count() >= 1)
        rp.click("#use-loc"); rp.wait_for_function("document.querySelector('#results .badge')")
        check("Browse: geolocation sets position; server returns rounded distance badge", re.search(r"Within [\d.]+ km", rp.inner_text("#results .badge")) is not None, rp.inner_text("#results"))
        check("Browse: distance slider enabled", rp.is_enabled("#distance"))
        rp.evaluate("(()=>{const d=document.getElementById('distance');d.value=5;d.dispatchEvent(new Event('input',{bubbles:true}));d.dispatchEvent(new Event('change',{bubbles:true}))})()")
        rp.wait_for_function("document.querySelectorAll('#results .card').length>0")
        check("Browse: radius 5 km still finds the listing (~2 km away)", rp.locator("#results .card").count() == 1)
        rctx.set_geolocation({"latitude": FAR[0], "longitude": FAR[1]})
        rp.evaluate("RL.pos.clear()"); rp.reload(); rp.wait_for_selector("#results .card"); rp.click("#use-loc"); rp.wait_for_selector("#results .empty")
        check("Browse: searcher outside owner's coverage sees nothing (server-enforced)", rp.locator("#results .card").count() == 0)
        rp.click("#clear-loc"); rp.wait_for_selector("#results .card")
        check("Browse: clearing location returns all listings", rp.locator("#results .card").count() == 1)

        # contact flow: anonymous -> login redirect
        rp.goto(f"{FRONT}/pages/listing-details.html?id={lid}"); rp.wait_for_selector("#call-btn")
        check("Details (renter): approx location, owner name, no phone", "Chakwal" in rp.inner_text("#detail") and "1234567" not in rp.inner_text("#detail") and OWNER["name"] in rp.inner_text("#detail"))
        rp.click("#call-btn"); rp.wait_for_url(re.compile("login.html"))
        check("Contact: anonymous user is sent to login, then back", f"next=listing-details.html" in rp.url)
        rp.goto(f"{FRONT}/pages/register.html"); rp.fill("#name", RENTER["name"]); rp.fill("#email", RENTER["email"]); rp.fill("#phone", RENTER["phone"])
        rp.fill("#password", RENTER["pw"]); rp.fill("#confirm", RENTER["pw"]); rp.check("[name=agree]"); rp.click("button[type=submit]"); rp.wait_for_url(re.compile("dashboard"))
        rp.goto(f"{FRONT}/pages/listing-details.html?id={lid}"); rp.wait_for_selector("#call-btn")
        # ineligible position first (FAR)
        rp.evaluate("RL.pos.clear()")
        rp.click("#call-btn"); rp.wait_for_selector("#contact-msg:not([hidden])")
        msg = rp.inner_text("#contact-msg")
        check("Contact: renter OUTSIDE coverage is refused by the backend (403 message)", "outside" in msg.lower(), msg)
        check("Contact: no phone leaked on refusal", "1234567" not in rp.content())
        # eligible position
        rctx.set_geolocation({"latitude": NEAR[0], "longitude": NEAR[1]}); rp.evaluate("RL.pos.clear()")
        calls = []
        rp.on("framenavigated", lambda f: calls.append(f.url))
        rp.click("#call-btn"); rp.wait_for_selector("#contact-area a")
        link = rp.locator("#contact-area a")
        check("Contact: renter INSIDE coverage gets the number after authorisation", OWNER["phone"] in link.inner_text(), link.inner_text())
        check("Contact: tel: link is built for the dialer", link.get_attribute("href") == "tel:+923001234567", link.get_attribute("href"))
        # owner can't edit through renter
        rp.goto(f"{FRONT}/pages/edit-listing.html?id={lid}"); rp.wait_for_selector("text=only edit your own")
        check("Edit: another user cannot edit someone's listing", rp.locator("#listing-form button[type=submit]").is_disabled())
        status403 = rp.evaluate(f"fetch('{API}/listings/{lid}/', {{method:'DELETE', headers:{{Authorization:'Token '+localStorage.getItem('rl.token')}}}}).then(r=>r.status)")
        check("Security: renter DELETE on owner's listing -> 403", status403 == 403, str(status403))

        # ---------------- expired / invalid auth ----------------
        rp.evaluate("localStorage.setItem('rl.token','0'.repeat(40))")
        rp.goto(f"{FRONT}/pages/browse.html?q={tag}"); rp.wait_for_selector("#results .card")
        check("Expired token: PUBLIC browsing still works (stale token ignored)", rp.locator("#results .card").count() == 1)
        rp.evaluate("localStorage.setItem('rl.token','0'.repeat(40)); localStorage.setItem('rl.user', JSON.stringify({name:'x'}))")
        rp.goto(f"{FRONT}/pages/my-listings.html"); rp.wait_for_url(re.compile("login.html"))
        check("Expired token: private page sends the user to login with a clear message", "expired=1" in rp.url and "expired" in rp.inner_text("#form-status").lower(), rp.url)
        check("Expired token: session cleared from storage", rp.evaluate("localStorage.getItem('rl.token')") is None)
        rp.fill("#email", RENTER["email"]); rp.fill("#password", "wrong-password-1"); rp.click("button[type=submit]"); rp.wait_for_selector("#form-status:not([hidden])")
        check("Invalid login shows the server's error", "incorrect" in rp.inner_text("#form-status").lower())
        rp.evaluate("localStorage.setItem('rl.token','0'.repeat(40))")
        rp.fill("#password", RENTER["pw"]); rp.click("button[type=submit]"); rp.wait_for_url(re.compile(r"/pages/my-listings\.html"))
        check("Login works even with a stale token, and returns to the page the user wanted (?next)", "/pages/my-listings.html" in rp.url and "login" not in rp.url, rp.url)
        rp.wait_for_function("localStorage.getItem('rl.token') && localStorage.getItem('rl.token') !== '0'.repeat(40)")
        live_token = rp.evaluate("localStorage.getItem('rl.token')")
        before = rp.request.get(f"{API}/auth/profile/", headers={"Authorization": f"Token {live_token}"}).status
        rp.click("#logout"); rp.wait_for_url(re.compile("index.html"))
        check("Logout clears the session in the browser", rp.evaluate("localStorage.getItem('rl.token')") is None and rp.locator("#logout").count() == 0)
        after = rp.request.get(f"{API}/auth/profile/", headers={"Authorization": f"Token {live_token}"}).status
        check("Logout invalidated the real token server-side (200 before, 401 after)", (before, after) == (200, 401), f"{before}->{after}")

        # ---------------- mobile layout ----------------
        mctx = browser.new_context(storage_state=owner_state, viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True); route_assets(mctx)
        mp = mctx.new_page(); attach(mp, "mobile")
        for name in ("index.html", "pages/browse.html", "pages/dashboard.html", "pages/my-listings.html", f"pages/listing-details.html?id={lid}", "pages/add-listing.html", f"pages/edit-listing.html?id={lid}", "pages/profile.html", "pages/login.html"):
            mp.goto(f"{FRONT}/{name}"); mp.wait_for_load_state("networkidle")
            over = mp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"Mobile 390px: no horizontal overflow on {name.split('?')[0]}", over <= 1, f"overflow {over}px")
            mp.screenshot(path=str(OUT / ("mobile-" + name.split('?')[0].replace('/', '_') + ".png")), full_page=True)
        mp.goto(f"{FRONT}/index.html"); mp.click(".nav-toggle")
        check("Mobile: menu opens", mp.locator("#nav.open").count() == 1)
        mp.goto(f"{FRONT}/pages/my-listings.html"); mp.wait_for_selector("[data-del]")
        mp.once("dialog", lambda d: d.accept())
        with mp.expect_response(lambda r: re.search(r"/listings/\d+/$", r.url) and r.request.method == "DELETE") as dd:
            mp.click("[data-del]")
        check("Owner: delete listing -> 204", dd.value.status == 204, str(dd.value.status))
        mp.wait_for_selector("#mine-grid .empty")
        check("Owner: empty state after deleting the last listing", True)
        check("Deleted listing is gone from the API", mp.evaluate(f"fetch('{API}/listings/{lid}/').then(r=>r.status)") == 404)

        # desktop screenshots of key pages
        page.goto(f"{FRONT}/index.html"); page.wait_for_selector("#cats a"); page.screenshot(path=str(OUT / "desktop-home.png"), full_page=True)
        browser.close()

    print("\n=== Console / page errors captured in the browser ===")
    ignorable = [c for c in console_problems if "Failed to load resource" in c and ("401" in c or "403" in c or "404" in c or "400" in c)]
    real = [c for c in console_problems if c not in ignorable]
    for c in real: print("  ", c)
    print(f"   {len(real)} unexpected, {len(ignorable)} expected HTTP-error log lines (deliberate 400/401/403/404 tests)")
    check("No unexpected JavaScript/console errors", not real, "; ".join(real)[:300])
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    (OUT / "results.json").write_text(json.dumps(results, indent=1))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
