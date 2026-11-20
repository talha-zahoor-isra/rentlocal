from django.core.cache import cache
from rest_framework.test import APITestCase

from .models import User

REGISTER = {"name": "Ayesha", "email": "Ayesha@Example.com", "phone_number": "+92 300 0000001", "password": "S3cure-pass-77"}


class AccountTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_register_hashes_password_and_hides_it(self):
        r = self.client.post("/api/auth/register/", REGISTER, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertIn("token", r.data)
        self.assertNotIn("password", r.data["user"])
        user = User.objects.get(email="ayesha@example.com")
        self.assertNotEqual(user.password, REGISTER["password"])
        self.assertTrue(user.check_password(REGISTER["password"]))

    def test_register_rejects_weak_password_and_duplicates(self):
        self.assertEqual(self.client.post("/api/auth/register/", {**REGISTER, "password": "123"}, format="json").status_code, 400)
        self.client.post("/api/auth/register/", REGISTER, format="json")
        self.assertEqual(self.client.post("/api/auth/register/", REGISTER, format="json").status_code, 400)

    def test_login(self):
        self.client.post("/api/auth/register/", REGISTER, format="json")
        ok = self.client.post("/api/auth/login/", {"email": "ayesha@example.com", "password": REGISTER["password"]}, format="json")
        self.assertEqual(ok.status_code, 200)
        bad = self.client.post("/api/auth/login/", {"email": "ayesha@example.com", "password": "wrong"}, format="json")
        self.assertEqual(bad.status_code, 400)

    def test_profile_needs_login_and_email_is_read_only(self):
        self.assertEqual(self.client.get("/api/auth/profile/").status_code, 401)
        user = User.objects.create_user("a@example.com", "S3cure-pass-77", name="A", phone_number="+92 300 0000002")
        self.client.force_authenticate(user)
        r = self.client.patch("/api/auth/profile/", {"name": "New", "email": "hack@example.com"}, format="json")
        self.assertEqual(r.status_code, 200)
        user.refresh_from_db()
        self.assertEqual((user.name, user.email), ("New", "a@example.com"))
