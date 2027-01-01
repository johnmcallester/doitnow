from django.urls import path
from . import views

urlpatterns = [
    path("ai/", views.conversation_list, name="ai_conversations"),
    path("ai/new/", views.conversation_create, name="ai_conversation_create"),
    path("ai/<int:pk>/", views.conversation_detail, name="ai_conversation"),
    path("ai/<int:pk>/rename/", views.conversation_rename, name="ai_conversation_rename"),
    path("ai/<int:pk>/delete/", views.conversation_delete, name="ai_conversation_delete"),
    path("ai/<int:pk>/pin/", views.conversation_toggle_pin, name="ai_conversation_pin"),
    path("ai/<int:pk>/stream/", views.conversation_stream, name="ai_conversation_stream"),
    path("analyst/", views.analyst, name="ai_analyst"),
    path("analyst/stream/", views.analyst_stream, name="ai_analyst_stream"),
]
