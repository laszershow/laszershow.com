"""URL routes for laszer//focus."""
from django.urls import path
from focus import views

urlpatterns = [
    path("", views.focus_index, name="focus"),
    path("<slug:slug>/", views.view_focus_entry, name="view_focus_entry"),
]
