"""Django admin configuration for laszer//focus."""
from django.contrib import admin
from focus.models import FocusCategory, FocusEntry
from home.feed_admin import FeedAnnouncementAdminMixin, FeedAnnouncementFormMixin
from home.models import SiteUpdate


class FocusEntryAdminForm(FeedAnnouncementFormMixin):
    class Meta:
        model = FocusEntry
        exclude = ("posted",)


@admin.register(FocusCategory)
class FocusCategoryAdmin(admin.ModelAdmin):
    list_display = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title",)


@admin.register(FocusEntry)
class FocusEntryAdmin(FeedAnnouncementAdminMixin, admin.ModelAdmin):
    form = FocusEntryAdminForm
    list_display = ("title", "category", "is_published", "posted", "updated_at")
    list_editable = ("is_published",)
    list_filter = ("is_published", "category", "posted")
    search_fields = ("title", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}

    def get_feed_payload(self, obj) -> dict:
        return {
            "category": SiteUpdate.Category.BLOG,
            "title": obj.title,
            "summary": obj.excerpt,
            "url": obj.get_absolute_url(),
            "is_published": obj.is_published,
        }
