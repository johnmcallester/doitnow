from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase
from django.urls import reverse


class FoundationAndIdentityTests(TestCase):
    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('dashboard')}")

    def test_health_endpoint_checks_database_without_login(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_database_backend_is_postgresql(self):
        self.assertEqual(connection.vendor, "postgresql")

    def test_login_and_logout(self):
        user = get_user_model().objects.create_user(username="owner", password="A-long-unique-password-2027")
        response = self.client.post(reverse("login"), {
            "username": "owner", "password": "A-long-unique-password-2027",
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_post_requires_csrf_token(self):
        user = get_user_model().objects.create_user(username="csrfowner", password="A-long-unique-password-2027")
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        response = client.post(reverse("logout"))
        self.assertEqual(response.status_code, 403)

    def test_password_is_hashed_with_argon2(self):
        user = get_user_model().objects.create_user(username="hashcheck", password="A-long-unique-password-2027")
        self.assertTrue(user.password.startswith("argon2$"))
