"""Django app configuration for zero-PII site analytics."""
from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "analytics"
    verbose_name = "Site Analytics (Zero-PII)"
