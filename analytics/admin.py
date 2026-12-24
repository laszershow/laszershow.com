"""Django admin configuration for zero-PII daily metrics and active visitor buckets."""
from django.contrib import admin
from analytics.models import ActiveVisitorBucket, DailyMetric


@admin.register(DailyMetric)
class DailyMetricAdmin(admin.ModelAdmin):
    list_display = ("date", "event_type", "target", "count")
    list_filter = ("event_type", "date")
    search_fields = ("target",)
    date_hierarchy = "date"
    readonly_fields = ("date", "event_type", "target", "count")

    def has_add_permission(self, request):
        return False


@admin.register(ActiveVisitorBucket)
class ActiveVisitorBucketAdmin(admin.ModelAdmin):
    list_display = ("period_type", "period_key", "visitor_hash", "created_at")
    list_filter = ("period_type", "period_key")
    readonly_fields = ("period_type", "period_key", "visitor_hash", "created_at")

    def has_add_permission(self, request):
        return False
