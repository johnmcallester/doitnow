from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import connection
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse

from core import views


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


class CustomErrorPageTests(TestCase):
    @override_settings(DEBUG=False)
    def test_error_handlers_render_design_system_pages_without_debug_details(self):
        cases = [
            (views.bad_request, 400, "errors/400.html"),
            (views.permission_denied, 403, "errors/403.html"),
            (views.page_not_found, 404, "errors/404.html"),
            (views.server_error, 500, "errors/500.html"),
        ]
        for view, status, template in cases:
            with self.subTest(status=status):
                request = RequestFactory().get("/")
                request.user = AnonymousUser()
                response = view(request)
                self.assertEqual(response.status_code, status)
                self.assertTemplateUsed(response, template)
                self.assertNotContains(response, "Traceback", status_code=status)
                self.assertNotContains(response, "SECRET_KEY", status_code=status)

    @override_settings(DEBUG=False)
    def test_unknown_path_uses_custom_404_handler(self):
        response = self.client.get("/this-route-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "errors/404.html")


class AdminInterfaceDisabledTests(TestCase):
    @override_settings(DEBUG=False)
    def test_admin_path_is_not_exposed(self):
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "errors/404.html")

    @override_settings(DEBUG=False)
    def test_admin_subpaths_are_not_exposed(self):
        response = self.client.get("/admin/auth/user/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "errors/404.html")


class StaticFilesConfigurationTests(TestCase):
    def test_static_url_uses_root_relative_path(self):
        from django.conf import settings
        self.assertEqual(settings.STATIC_URL, "/static/")

    def test_whitenoise_middleware_is_configured(self):
        from django.conf import settings
        self.assertIn("whitenoise.middleware.WhiteNoiseMiddleware", settings.MIDDLEWARE)

    def test_compressed_static_storage_is_configured(self):
        from django.conf import settings
        self.assertEqual(
            settings.STORAGES["staticfiles"]["BACKEND"],
            "whitenoise.storage.CompressedStaticFilesStorage",
        )
