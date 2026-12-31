from django.urls import path
from . import views

urlpatterns = [
    path("plans/", views.plan_list, name="plan_list"),
    path("plans/create/", views.plan_create, name="plan_create"),
    path("plans/<int:pk>/archive/", views.plan_archive, name="plan_archive"),
    path("goals/", views.goal_list, name="goal_list"),
    path("goals/create/", views.goal_create, name="goal_create"),
    path("goals/<int:pk>/", views.goal_detail, name="goal_detail"),
    path("goals/<int:pk>/edit/", views.goal_edit, name="goal_edit"),
    path("goals/<int:pk>/archive/", views.goal_archive, name="goal_archive"),
    path("goals/<int:pk>/key-results/add/", views.key_result_add, name="key_result_add"),
    path("goals/<int:pk>/milestones/add/", views.milestone_add, name="milestone_add"),
    path("milestones/<int:pk>/toggle/", views.milestone_toggle, name="milestone_toggle"),
]
