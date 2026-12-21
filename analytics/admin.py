"""Django admin configuration for zero-PII daily metrics."""
from django.contrib import admin
from analytics.models import DailyMetric


@admin.register(DailyMetric)
class DailyMetricAdmin(admin.ModelAdmin):
    list_display = ("date", "event_type", "target", "count")
    list_filter = ("event_type", "date")
    search_fields = ("target",)
    date_hierarchy = "date"
    readonly_fields = ("date", "event_type", "target", "count")

    def has_add_permission(self, request):
        return False
