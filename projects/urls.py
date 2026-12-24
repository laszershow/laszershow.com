"""URL routes for the laszer//lab app."""
from django.urls import path
from projects import views

urlpatterns = [
    path("", views.projects, name="lab"),
    path("<slug:slug>/", views.project_detail, name="lab_detail"),
]
