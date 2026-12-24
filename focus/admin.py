"""Django admin configuration for laszer//focus."""
from django.contrib import admin
from django.templatetags.static import static
from django.utils.html import format_html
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
    list_display = ("title", "category", "tag_list", "is_published", "posted", "updated_at")
    list_editable = ("is_published",)
    list_filter = ("is_published", "category", "posted")
    search_fields = ("title", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("hero_preview",)
    actions = ("publish_selected", "unpublish_selected")

    @admin.display(description="Tags")
    def tag_list(self, obj):
        return ", ".join(tag.name for tag in obj.tags.all()) or "—"

    @admin.display(description="Hero preview")
    def hero_preview(self, obj):
        if not obj or not obj.hero_image:
            return "No hero image set."
        return format_html(
            '<img src="{}" alt="{}" class="admin-thumb-preview">',
            static(obj.hero_image),
            obj.hero_alt or obj.title,
        )

    @admin.action(description="Publish selected posts")
    def publish_selected(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f"Published {updated} post(s).")

    @admin.action(description="Unpublish selected posts")
    def unpublish_selected(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f"Unpublished {updated} post(s).")

    def get_feed_payload(self, obj) -> dict:
        return {
            "category": SiteUpdate.Category.BLOG,
            "title": obj.title,
            "summary": obj.excerpt,
            "url": obj.get_absolute_url(),
            "is_published": obj.is_published,
        }
