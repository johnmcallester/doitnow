from django.db import connection
from django.test import TestCase
from django.urls import reverse


class FoundationSmokeTests(TestCase):
    def test_dashboard_renders(self):
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "DO IT NOW")
        self.assertContains(response, "Foundation sprint")

    def test_health_endpoint_checks_database(self):
        response = self.client.get(reverse("health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_database_backend_is_postgresql(self):
        self.assertEqual(connection.vendor, "postgresql")
