from django.urls import path
from . import provider_views
urlpatterns = [
    path("settings/ai/", provider_views.provider_settings, name="ai_provider_settings"),
    path("settings/ai/providers/<int:pk>/select/<str:role>/", provider_views.provider_select, name="ai_provider_select"),
    path("settings/ai/providers/<int:pk>/test/", provider_views.provider_test, name="ai_provider_test"),
    path("settings/ai/fallback/", provider_views.provider_cloud_toggle, name="ai_provider_cloud_toggle"),
    path("settings/ai/fallback/clear/", provider_views.provider_clear_fallback, name="ai_provider_clear_fallback"),
    path("settings/ai/journal-privacy/", provider_views.provider_journal_privacy_toggle, name="ai_journal_privacy_toggle"),
]
