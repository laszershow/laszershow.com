"""Django admin configuration for laszer//focus."""
from django.contrib import admin
from django.templatetags.static import static
from django.utils.html import format_html
from focus.models import BlogComment, FocusCategory, FocusEntry, next_wednesday_release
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
    list_display = (
        "title",
        "category",
        "status_badge",
        "published_at",
        "tag_list",
        "comment_count",
        "is_published",
        "updated_at",
    )
    list_editable = ("is_published",)
    list_filter = ("is_published", "category", "published_at")
    search_fields = ("title", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("hero_preview",)
    actions = ("publish_selected", "schedule_next_wednesday", "unpublish_selected")

    @admin.display(description="Status")
    def status_badge(self, obj):
        return obj.status_label

    @admin.display(description="Tags")
    def tag_list(self, obj):
        return ", ".join(tag.name for tag in obj.tags.all()) or "—"

    @admin.display(description="Comments")
    def comment_count(self, obj):
        return obj.comments.filter(is_approved=True, is_deleted=False).count()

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

    @admin.action(description="Schedule for next Wednesday (9:00 AM PT)")
    def schedule_next_wednesday(self, request, queryset):
        target = next_wednesday_release()
        entries = list(queryset)
        updated = queryset.update(is_published=True, published_at=target)
        for entry in entries:
            linked = SiteUpdate.for_source(entry)
            if linked:
                linked.is_published = True
                linked.published_at = target
                linked.save(update_fields=["is_published", "published_at", "updated_at"])
        self.message_user(
            request,
            f"Scheduled {updated} post(s) for {target.strftime('%Y-%m-%d %H:%M UTC')} (Wednesday 9:00 AM PT).",
        )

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
            "published_at": obj.published_at,
        }


@admin.register(BlogComment)
class BlogCommentAdmin(admin.ModelAdmin):
    list_display = ("author", "entry", "short_body", "is_approved", "is_deleted", "created_at")
    list_filter = ("is_approved", "is_deleted", "created_at")
    search_fields = ("author__username", "body", "entry__title")
    raw_id_fields = ("entry", "author", "parent")
    actions = ("approve_selected", "hide_selected", "soft_delete_selected")

    @admin.display(description="Comment")
    def short_body(self, obj):
        text = obj.body.strip()
        return text if len(text) <= 80 else text[:77] + "..."

    @admin.action(description="Approve selected comments")
    def approve_selected(self, request, queryset):
        updated = queryset.update(is_approved=True, is_deleted=False)
        self.message_user(request, f"Approved {updated} comment(s).")

    @admin.action(description="Hide selected comments (unapprove)")
    def hide_selected(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f"Hidden {updated} comment(s).")

    @admin.action(description="Soft-delete selected comments")
    def soft_delete_selected(self, request, queryset):
        updated = queryset.update(is_deleted=True)
        self.message_user(request, f"Deleted {updated} comment(s).")
