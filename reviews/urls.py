from django.urls import path
from . import views
urlpatterns = [
    path("reviews/", views.review_list, name="review_list"),
    path("reviews/create/", views.review_create, name="review_create"),
    path("reviews/<int:pk>/", views.review_detail, name="review_detail"),
    path("reviews/<int:pk>/refresh/", views.review_refresh, name="review_refresh"),
]
