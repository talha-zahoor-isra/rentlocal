import io
import os
import shutil
import tempfile
from decimal import Decimal

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.categories.models import Category
from apps.locations.models import Location

from .models import Listing, RentalPrice

TMP_MEDIA = tempfile.mkdtemp()
NEAR = {"latitude": 32.95, "longitude": 72.86}    # about 1.96 km from the listing
FAR = {"latitude": 33.57, "longitude": 73.06}     # Rawalpindi, far outside 10 km


def png(name="photo.png", noise=False):
    buf = io.BytesIO()
    img = Image.frombytes("RGB", (60, 60), os.urandom(60 * 60 * 3)) if noise else Image.new("RGB", (20, 20), "green")
    img.save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class ListingTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        cache.clear()
        mk = lambda e, p: User.objects.create_user(e, "S3cure-pass-77", name=e.split("@")[0].title(), phone_number=p)
        self.owner, self.renter = mk("owner@example.com", "+92 300 1111111"), mk("renter@example.com", "+92 300 2222222")
        self.cat = Category.objects.create(name="Tools")
        self.loc = Location.objects.create(created_by=self.owner, country="Pakistan", province="Punjab", district="Chakwal",
                                           city="Chakwal", latitude=32.9328, longitude=72.8553, coverage_radius_km=10)
        self.listing = Listing.objects.create(owner=self.owner, title="Hammer drill", description="Bosch hammer drill set",
                                              category=self.cat, location=self.loc)
        RentalPrice.objects.create(listing=self.listing, daily_price=Decimal("800"))
        self.url = f"/api/listings/{self.listing.pk}/"

    def payload(self, **over):
        data = {"title": "Tent", "description": "Four person dome tent", "category": self.cat.pk,
                "location": self.loc.pk, "prices": {"daily_price": "1200"}}
        data.update(over)
        return data

    # --- privacy ---
    def test_public_responses_hide_phone_email_and_exact_coordinates(self):
        for url in ("/api/listings/", self.url):
            body = self.client.get(url).content.decode()
            for secret in ("+92 300 1111111", "owner@example.com", "32.9328", "72.8553"):
                self.assertNotIn(secret, body)
        self.assertIn("32.93", self.client.get(self.url).content.decode())

    # --- create / validate ---
    def test_create_requires_login_and_one_price(self):
        self.assertEqual(self.client.post("/api/listings/", self.payload(), format="json").status_code, 401)
        self.client.force_authenticate(self.renter)
        self.assertEqual(self.client.post("/api/listings/", self.payload(location=self.loc.pk), format="json").status_code, 400)  # not their location
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post("/api/listings/", self.payload(prices={}), format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/listings/", self.payload(prices={"daily_price": "-5"}), format="json").status_code, 400)
        r = self.client.post("/api/listings/", self.payload(), format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Listing.objects.get(pk=r.data["id"]).owner, self.owner)

    def test_update_prices_cannot_remove_the_last_price(self):
        self.client.force_authenticate(self.owner)
        r = self.client.patch(self.url, {"prices": {"daily_price": None}}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.patch(self.url, {"prices": {"weekly_price": "4000"}}, format="json")
        self.assertEqual(r.status_code, 200)

    # --- ownership ---
    def test_only_owner_can_edit_or_delete(self):
        self.client.force_authenticate(self.renter)
        self.assertEqual(self.client.patch(self.url, {"title": "Hacked"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(self.url).status_code, 403)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.patch(self.url, {"title": "Renamed drill"}, format="json").status_code, 200)
        self.assertEqual(self.client.delete(self.url).status_code, 204)

    def test_my_listings(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get("/api/listings/mine/").data["count"], 1)
        self.client.force_authenticate(self.renter)
        self.assertEqual(self.client.get("/api/listings/mine/").data["count"], 0)

    # --- contact owner / radius enforcement ---
    def test_contact_rules(self):
        contact = self.url + "contact/"
        self.assertEqual(self.client.post(contact, NEAR, format="json").status_code, 401)
        self.client.force_authenticate(self.renter)
        ok = self.client.post(contact, NEAR, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data["tel_link"], "tel:+923001111111")
        far = self.client.post(contact, FAR, format="json")
        self.assertEqual(far.status_code, 403)
        self.assertNotIn("1111111", far.content.decode())
        self.assertEqual(self.client.post(contact, {"latitude": 999, "longitude": 1}, format="json").status_code, 400)

    def test_search_enforces_search_and_coverage_radius(self):
        q = lambda **kw: self.client.get("/api/listings/", kw).data
        self.assertEqual(q(lat=32.95, lng=72.86, radius_km=5)["count"], 1)
        self.assertEqual(q(lat=32.95, lng=72.86, radius_km=5)["results"][0]["distance_km"], 2.0)
        self.assertEqual(q(lat=32.95, lng=72.86, radius_km=1)["count"], 0)       # outside renter's search radius
        self.assertEqual(q(lat=33.57, lng=73.06, radius_km=200)["count"], 0)     # inside search radius, outside owner coverage
        self.assertEqual(self.client.get("/api/listings/", {"lat": 32.9}).status_code, 400)

    def test_filters(self):
        q = lambda **kw: self.client.get("/api/listings/", kw).data["count"]
        self.assertEqual(q(category=self.cat.pk), 1)
        self.assertEqual(q(category=self.cat.pk + 99), 0)
        self.assertEqual(q(city="chakwal"), 1)
        self.assertEqual(q(search="bosch"), 1)
        self.assertEqual(q(country="Kenya"), 0)

    # --- images ---
    def test_image_limit_type_and_size(self):
        images = self.url + "images/"
        self.client.force_authenticate(self.renter)
        self.assertEqual(self.client.post(images, {"image": png()}, format="multipart").status_code, 403)
        self.client.force_authenticate(self.owner)
        for i in range(5):
            self.assertEqual(self.client.post(images, {"image": png(f"p{i}.png")}, format="multipart").status_code, 201)
        self.assertEqual(self.client.post(images, {"image": png("six.png")}, format="multipart").status_code, 400)
        first = self.listing.images.first()
        self.assertEqual(self.client.delete(f"{images}{first.pk}/").status_code, 204)

    def test_rejects_non_images_and_large_files(self):
        images = self.url + "images/"
        self.client.force_authenticate(self.owner)
        fake = SimpleUploadedFile("evil.png", b"not really an image", content_type="image/png")
        self.assertEqual(self.client.post(images, {"image": fake}, format="multipart").status_code, 400)
        script = SimpleUploadedFile("run.exe", b"MZ", content_type="application/octet-stream")
        self.assertEqual(self.client.post(images, {"image": script}, format="multipart").status_code, 400)
        with self.settings(RENTLOCAL_MAX_IMAGE_MB=0.001):
            self.assertEqual(self.client.post(images, {"image": png("big.png", noise=True)}, format="multipart").status_code, 400)
