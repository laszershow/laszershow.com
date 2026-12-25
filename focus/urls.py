"""URL routes for laszer//focus."""
from django.urls import path
from focus import views

urlpatterns = [
    path("", views.focus_index, name="focus"),
    path("comments/<int:comment_id>/delete/", views.delete_comment, name="focus_delete_comment"),
    path("<slug:slug>/comments/", views.create_comment, name="focus_create_comment"),
    path("<slug:slug>/", views.view_focus_entry, name="view_focus_entry"),
]
