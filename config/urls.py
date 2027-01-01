from django.contrib.auth import views as auth_views
from django.urls import include, path

from core.views import (
    bad_request,
    health,
    page_not_found,
    permission_denied,
    server_error,
    service_worker,
)

handler400 = "core.views.bad_request"
handler403 = "core.views.permission_denied"
handler404 = "core.views.page_not_found"
handler500 = "core.views.server_error"

urlpatterns = [
    path("service-worker.js", service_worker, name="service_worker"),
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
