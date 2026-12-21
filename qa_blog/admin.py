"""Django admin configuration for the QA blog app."""
from django.contrib import admin
from home.feed_admin import FeedAnnouncementAdminMixin, FeedAnnouncementFormMixin
from home.models import SiteUpdate
from qa_blog.models import BlogCategory, BlogEntry


class BlogEntryAdminForm(FeedAnnouncementFormMixin):
    class Meta:
        model = BlogEntry
        exclude = ("posted",)


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    list_display = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title",)


@admin.register(BlogEntry)
class BlogEntryAdmin(FeedAnnouncementAdminMixin, admin.ModelAdmin):
    form = BlogEntryAdminForm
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
