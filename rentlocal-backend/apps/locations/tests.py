from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Location

PAYLOAD = {"country": "Pakistan", "province": "Punjab", "district": "Chakwal", "city": "Chakwal",
           "latitude": 32.9328, "longitude": 72.8553, "coverage_radius_km": 10}


class LocationTests(APITestCase):
    def setUp(self):
        self.a = User.objects.create_user("a@example.com", "S3cure-pass-77", name="A", phone_number="+92 300 0000001")
        self.b = User.objects.create_user("b@example.com", "S3cure-pass-77", name="B", phone_number="+92 300 0000002")

    def test_create_sets_postgis_point(self):
        self.client.force_authenticate(self.a)
        r = self.client.post("/api/locations/", PAYLOAD, format="json")
        self.assertEqual(r.status_code, 201)
        loc = Location.objects.get(pk=r.data["id"])
        self.assertEqual((round(loc.point.x, 4), round(loc.point.y, 4)), (72.8553, 32.9328))
        self.assertEqual(loc.created_by, self.a)

    def test_accepts_any_city_not_a_fixed_list(self):
        self.client.force_authenticate(self.a)
        r = self.client.post("/api/locations/", {**PAYLOAD, "country": "Kenya", "city": "Nakuru", "province": "", "district": ""}, format="json")
        self.assertEqual(r.status_code, 201)

    def test_rejects_bad_coordinates_and_radius(self):
        self.client.force_authenticate(self.a)
        self.assertEqual(self.client.post("/api/locations/", {**PAYLOAD, "latitude": 123}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/locations/", {**PAYLOAD, "coverage_radius_km": 5000}, format="json").status_code, 400)

    def test_users_only_see_their_own_locations(self):
        self.client.force_authenticate(self.a)
        self.client.post("/api/locations/", PAYLOAD, format="json")
        self.client.force_authenticate(self.b)
        self.assertEqual(len(self.client.get("/api/locations/").data), 0)

    def test_requires_login(self):
        self.assertEqual(self.client.get("/api/locations/").status_code, 401)
