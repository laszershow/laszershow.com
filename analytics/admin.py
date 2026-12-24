"""Django admin configuration for zero-PII daily metrics, active visitors, and QA test runs."""
from django.contrib import admin
from analytics.models import ActiveVisitorBucket, DailyMetric, TestCaseFailure, TestRun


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


class TestCaseFailureInline(admin.TabularInline):
    model = TestCaseFailure
    extra = 0
    readonly_fields = ("test_name", "category", "duration_seconds")
    can_delete = False


@admin.register(TestRun)
class TestRunAdmin(admin.ModelAdmin):
    list_display = ("ran_at", "suite", "status", "short_sha", "passed", "failed", "total", "coverage_pct", "duration_seconds")
    list_filter = ("suite", "status")
    search_fields = ("commit_sha", "branch")
    date_hierarchy = "ran_at"
    inlines = [TestCaseFailureInline]
