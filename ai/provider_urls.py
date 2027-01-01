from django.urls import path
from . import provider_views

urlpatterns = [
    path("settings/ai/", provider_views.provider_settings, name="ai_provider_settings"),
    path("settings/ai/providers/<int:pk>/toggle/", provider_views.provider_toggle_enabled, name="ai_provider_toggle_enabled"),
    path("settings/ai/providers/<int:pk>/test/", provider_views.provider_test, name="ai_provider_test"),
    path("settings/ai/journal-privacy/", provider_views.provider_journal_privacy_toggle, name="ai_journal_privacy_toggle"),
]
