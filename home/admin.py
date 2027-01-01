"""Django admin configuration for the home app's updates feed."""
from django.contrib import admin
from home.models import ContactSubmission, SiteUpdate


@admin.register(SiteUpdate)
class SiteUpdateAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "significance",
        "is_pinned",
        "is_published",
        "published_at",
        "source_label",
    )
    list_editable = ("significance", "is_pinned", "is_published")
    list_filter = ("significance", "category", "is_pinned", "is_published", "published_at")
    search_fields = ("title", "summary", "url")
    date_hierarchy = "published_at"
    readonly_fields = ("content_type", "object_id", "created_at", "updated_at")
    actions = (
        "mark_as_major",
        "mark_as_minor",
        "publish_selected",
        "unpublish_selected",
    )
    fieldsets = (
        (None, {"fields": ("title", "category", "significance", "summary")}),
        ("Link & Preview", {"fields": ("url", "link_label", "image_file", "image_url")}),
        ("Publishing", {"fields": ("is_published", "is_pinned", "published_at")}),
        (
            "Linked Source",
            {
                "classes": ("collapse",),
                "fields": ("content_type", "object_id", "created_at", "updated_at"),
            },
        ),
    )

    @admin.display(description="Source")
    def source_label(self, obj):
        if obj.content_type:
            return f"{obj.content_type.model} #{obj.object_id}"
        return "standalone"

    @admin.action(description="Mark selected updates as Major")
    def mark_as_major(self, request, queryset):
        queryset.update(significance=SiteUpdate.Significance.MAJOR)

    @admin.action(description="Mark selected updates as Minor")
    def mark_as_minor(self, request, queryset):
        queryset.update(significance=SiteUpdate.Significance.MINOR)

    @admin.action(description="Publish selected updates")
    def publish_selected(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description="Unpublish selected updates")
    def unpublish_selected(self, request, queryset):
        queryset.update(is_published=False)


@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    list_display = ("name", "topic", "email", "short_message", "is_resolved", "created_at")
    list_editable = ("is_resolved",)
    list_filter = ("is_resolved", "topic", "created_at")
    search_fields = ("name", "email", "message")
    readonly_fields = ("name", "email", "topic", "message", "created_at")

    @admin.display(description="Message")
    def short_message(self, obj):
        text = obj.message.strip()
        return text if len(text) <= 80 else text[:77] + "..."
