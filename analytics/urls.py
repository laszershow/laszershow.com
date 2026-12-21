"""URL routes for the zero-PII analytics app."""
from django.urls import path
from analytics import views

urlpatterns = [
    path("event/", views.record_event, name="analytics_record_event"),
    path("summary/", views.summary, name="analytics_summary"),
]
