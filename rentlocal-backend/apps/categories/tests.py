from rest_framework.test import APITestCase

from .models import Category


class CategoryTests(APITestCase):
    def test_public_list(self):
        Category.objects.create(name="Tools", description="Power and hand tools")
        r = self.client.get("/api/categories/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data[0]["name"], "Tools")

    def test_cannot_create_through_api(self):
        r = self.client.post("/api/categories/", {"name": "X"}, format="json")
        self.assertIn(r.status_code, (401, 403, 405))
        self.assertEqual(Category.objects.count(), 0)
