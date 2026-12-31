from django.contrib import admin
from django.urls import include, path
from django.contrib.auth import views as auth_views

from core.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz/", health, name="health"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("goals.urls")),
    path("", include("execution.urls")),
    path("", include("reviews.urls")),
    path("", include("ai.urls")),
    path("", include("ai.provider_urls")),
    path("", include("core.urls")),
]
