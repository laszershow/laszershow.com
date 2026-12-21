"""URL routes for laszer//cade."""
from django.urls import path
from arcade import views

urlpatterns = [
    path("", views.arcade_home, name="arcade"),
    path("<slug:slug>/", views.play_game, name="arcade_game"),
]
