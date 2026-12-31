from django.urls import path
from . import views

urlpatterns = [
    path("accountability/", views.accountability_list, name="accountability_list"),
    path("accountability/<int:pk>/respond/", views.accountability_respond, name="accountability_respond"),
    path("goals/<int:pk>/progress/", views.progress_add, name="progress_add"),
    path("journal/", views.journal_list, name="journal_list"),
    path("journal/new/", views.journal_create, name="journal_create"),
    path("journal/<int:pk>/", views.journal_detail, name="journal_detail"),
    path("journal/<int:pk>/edit/", views.journal_edit, name="journal_edit"),
    path("journal/<int:pk>/revisions/<int:revision_pk>/", views.journal_revision, name="journal_revision"),
]
