from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.categories.models import Category
from django.test import override_settings

from apps.listings.tests import TMP_MEDIA, png
from apps.listings.models import Listing, RentalPrice
from apps.locations.models import Location

PW = "S3cure-pass-77"


def make_user(email, phone):
    return User.objects.create_user(email, PW, name=email.split("@")[0].title(), phone_number=phone)


class AuthExpiryTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user("a@example.com", "+92 300 0000001")

    def test_expired_token_is_rejected_and_removed(self):
        token = Token.objects.create(user=self.user)
        Token.objects.filter(pk=token.pk).update(created=timezone.now() - timedelta(days=30))
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        r = self.client.get("/api/auth/profile/")
        self.assertEqual(r.status_code, 401)
        self.assertIn("expired", r.data["detail"].lower())
        self.assertFalse(Token.objects.filter(pk=token.pk).exists())

    def test_login_replaces_an_expired_token(self):
        old = Token.objects.create(user=self.user)
        Token.objects.filter(pk=old.pk).update(created=timezone.now() - timedelta(days=30))
        r = self.client.post("/api/auth/login/", {"email": "a@example.com", "password": PW}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertNotEqual(r.data["token"], old.key)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {r.data['token']}")
        self.assertEqual(self.client.get("/api/auth/profile/").status_code, 200)

    def test_garbage_token_is_401_and_logout_invalidates(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token nonsense")
        self.assertEqual(self.client.get("/api/auth/profile/").status_code, 401)
        r = self.client.post("/api/auth/login/", {"email": "a@example.com", "password": PW}, format="json")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {r.data['token']}")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/profile/").status_code, 401)

    def test_registration_validation_errors(self):
        bad = {"name": "", "email": "not-an-email", "phone_number": "abc", "password": "x"}
        r = self.client.post("/api/auth/register/", bad, format="json")
        self.assertEqual(r.status_code, 400)
        for field in ("name", "email", "phone_number", "password"):
            self.assertIn(field, r.data)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class ListingEdgeTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = make_user("owner@example.com", "+92 300 1111111")
        self.other = make_user("other@example.com", "+92 300 2222222")
        self.cat = Category.objects.create(name="Tools")
        mk = lambda u: Location.objects.create(created_by=u, country="Pakistan", city="Chakwal", latitude=32.9328,
                                               longitude=72.8553, coverage_radius_km=10)
        self.loc, self.other_loc = mk(self.owner), mk(self.other)
        self.listing = Listing.objects.create(owner=self.owner, title="Drill", description="A drill", category=self.cat,
                                              location=self.loc)
        RentalPrice.objects.create(listing=self.listing, daily_price=Decimal("800"))
        self.url = f"/api/listings/{self.listing.pk}/"

    def body(self, **over):
        data = {"title": "Tent", "description": "Dome tent", "category": self.cat.pk, "location": self.loc.pk,
                "prices": {"daily_price": "1200"}}
        data.update(over)
        return data

    def test_invalid_category_and_location_rejected(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post("/api/listings/", self.body(category=9999), format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/listings/", self.body(location=9999), format="json").status_code, 400)
        r = self.client.post("/api/listings/", self.body(location=self.other_loc.pk), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("location", r.data)

    def test_missing_required_fields(self):
        self.client.force_authenticate(self.owner)
        r = self.client.post("/api/listings/", {"prices": {"daily_price": "5"}}, format="json")
        self.assertEqual(r.status_code, 400)
        for field in ("title", "description", "category", "location"):
            self.assertIn(field, r.data)

    def test_owner_retrieve_has_exact_location_public_does_not(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.url).data["location"]["latitude"], 32.9328)
        self.client.force_authenticate(self.other)
        self.assertNotIn("latitude", self.client.get(self.url).data["location"])
        self.client.force_authenticate(None)
        self.assertNotIn("latitude", self.client.get(self.url).data["location"])

    def test_cannot_touch_another_owners_images_or_prices(self):
        self.client.force_authenticate(self.owner)
        img = self.client.post(self.url + "images/", {"image": png()}, format="multipart").data["id"]
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.delete(f"{self.url}images/{img}/").status_code, 403)
        self.assertEqual(self.client.patch(self.url + "prices/", {"daily_price": "1"}, format="json").status_code, 403)
        self.assertEqual(self.listing.images.count(), 1)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.delete(f"{self.url}images/{img}/").status_code, 401)

    def test_cannot_use_another_users_location_endpoint(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f"/api/locations/{self.loc.pk}/").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/locations/{self.loc.pk}/", {"city": "X"}, format="json").status_code, 404)

    def test_paused_listing_hidden_from_public(self):
        self.client.force_authenticate(self.owner)
        self.client.patch(self.url, {"status": "paused"}, format="json")
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/listings/").data["count"], 0)
        self.assertEqual(self.client.get(self.url).status_code, 404)


class HealthTests(APITestCase):
    def test_health_ok(self):
        r = self.client.get("/api/health/")
        self.assertEqual((r.status_code, r.json()["status"]), (200, "ok"))

    def test_health_reports_database_failure(self):
        with mock.patch("config.health.connection.cursor", side_effect=Exception("db down")):
            r = self.client.get("/api/health/")
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("db down", r.content.decode())


class ImageFileCleanupTests(APITestCase):
    def test_deleting_listing_removes_image_files(self):
        import os
        import shutil
        import tempfile
        from django.test import override_settings

        media = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=media):
                owner = make_user("o@example.com", "+92 300 3333333")
                cat = Category.objects.create(name="Tools")
                loc = Location.objects.create(created_by=owner, country="P", city="C", latitude=1, longitude=1)
                listing = Listing.objects.create(owner=owner, title="T", description="D", category=cat, location=loc)
                RentalPrice.objects.create(listing=listing, daily_price=Decimal("5"))
                self.client.force_authenticate(owner)
                r = self.client.post(f"/api/listings/{listing.pk}/images/", {"image": png()}, format="multipart")
                path = listing.images.first().image.path
                self.assertTrue(os.path.exists(path))
                self.assertEqual(self.client.delete(f"/api/listings/{listing.pk}/").status_code, 204)
                self.assertFalse(os.path.exists(path))
        finally:
            shutil.rmtree(media, ignore_errors=True)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class ServerSideImageRuleTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = make_user("img@example.com", "+92 300 4444444")
        cat = Category.objects.create(name="Tools")
        loc = Location.objects.create(created_by=self.owner, country="P", city="C", latitude=1, longitude=1)
        self.listing = Listing.objects.create(owner=self.owner, title="T", description="D", category=cat, location=loc)
        self.url = f"/api/listings/{self.listing.pk}/images/"
        self.client.force_authenticate(self.owner)

    def test_sixth_image_is_rejected_by_the_server(self):
        for _ in range(5):
            self.assertEqual(self.client.post(self.url, {"image": png()}, format="multipart").status_code, 201)
        r = self.client.post(self.url, {"image": png()}, format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.listing.images.count(), 5)

    def test_non_images_are_rejected_by_the_server(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        fake = SimpleUploadedFile("evil.png", b"<script>alert(1)</script>", content_type="image/png")
        self.assertEqual(self.client.post(self.url, {"image": fake}, format="multipart").status_code, 400)
        svg = SimpleUploadedFile("x.svg", b"<svg xmlns='http://www.w3.org/2000/svg'/>", content_type="image/svg+xml")
        self.assertEqual(self.client.post(self.url, {"image": svg}, format="multipart").status_code, 400)
        self.assertEqual(self.client.post(self.url, {}, format="multipart").status_code, 400)
        self.assertEqual(self.listing.images.count(), 0)
