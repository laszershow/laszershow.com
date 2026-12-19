"""URL routes for the home app."""
from django.urls import path
from home import views

urlpatterns = [
    path("", views.home, name="home"),
]
