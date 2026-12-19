"""URL routes for the QA blog app."""
from django.urls import path
from qa_blog import views

urlpatterns = [
    path("", views.qa_blog, name="qa_blog"),
    path("<slug:slug>/", views.view_blog_entry, name="view_blog_entry"),
]
