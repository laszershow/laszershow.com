"""Django admin configuration for laszer//focus."""
from django.conf import settings
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from focus.models import (
    BlogComment,
    FocusAsset,
    FocusCategory,
    FocusEntry,
    next_open_wednesday_release,
)
from home.feed_admin import FeedAnnouncementAdminMixin, FeedAnnouncementFormMixin
from home.models import SiteUpdate


class FocusStatusFilter(admin.SimpleListFilter):
    title = "release status"
    parameter_name = "release_status"

    def lookups(self, request, model_admin):
        return (
            ("live", "Live"),
            ("scheduled", "Scheduled"),
            ("draft", "Draft"),
        )

    def queryset(self, request, queryset):
        now = timezone.now()
        if self.value() == "live":
            return queryset.filter(is_published=True, published_at__lte=now)
        if self.value() == "scheduled":
            return queryset.filter(is_published=True, published_at__gt=now)
        if self.value() == "draft":
            return queryset.filter(is_published=False)
        return queryset


class FocusEntryAdminForm(FeedAnnouncementFormMixin):
    class Meta:
        model = FocusEntry
        exclude = ("posted",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "body" in self.fields:
            self.fields["body"].widget.attrs.update(
                {
                    "class": "vLargeTextField focus-md-textarea",
                    "rows": 20,
                    "data-md-preview-url": reverse("focus_markdown_preview"),
                }
            )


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
    list_filter = (FocusStatusFilter, "is_published", "category", "published_at")
    search_fields = ("title", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("hero_preview", "preview_link")
    actions = ("publish_selected", "schedule_next_wednesday", "unpublish_selected")

    class Media:
        css = {"all": ("laszershow/focus_admin_md.css",)}
        js = ("laszershow/focus_admin_md.js",)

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
        if not obj or not obj.hero_src:
            return "No hero image set."
        return format_html(
            '<img src="{}" alt="{}" class="admin-thumb-preview">',
            obj.hero_src,
            obj.hero_alt or obj.title,
        )

    @admin.display(description="Live / draft preview")
    def preview_link(self, obj):
        if not obj or not obj.pk or not obj.slug:
            return "Save once to enable staff preview link."
        path = obj.get_absolute_url()
        if getattr(settings, "ADMIN_SUBDOMAIN_HOST", "").strip():
            href = f"https://laszershow.com{path}"
        else:
            href = path
        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">Open {} preview on site &rarr;</a>',
            href,
            obj.status_label.lower(),
        )

    @admin.action(description="Publish selected posts")
    def publish_selected(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f"Published {updated} post(s).")

    @admin.action(description="Schedule for next open Wednesday(s) (9:00 AM PT)")
    def schedule_next_wednesday(self, request, queryset):
        entries = list(queryset.order_by("pk"))
        scheduled_dates = []
        for entry in entries:
            target = next_open_wednesday_release(exclude_pk=entry.pk)
            FocusEntry.objects.filter(pk=entry.pk).update(is_published=True, published_at=target)
            linked = SiteUpdate.for_source(entry)
            if linked:
                linked.is_published = True
                linked.published_at = target
                linked.save(update_fields=["is_published", "published_at", "updated_at"])
            scheduled_dates.append(target.strftime("%Y-%m-%d"))
        dates_str = ", ".join(scheduled_dates) if scheduled_dates else "none"
        self.message_user(
            request,
            f"Scheduled {len(entries)} post(s) for open Wednesday slot(s) at 9:00 AM PT: {dates_str}.",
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


@admin.register(FocusAsset)
class FocusAssetAdmin(admin.ModelAdmin):
    list_display = ("title", "asset_preview", "markdown_code", "uploaded_at")
    search_fields = ("title", "alt_text")
    readonly_fields = ("asset_preview", "markdown_code")

    @admin.display(description="Preview")
    def asset_preview(self, obj):
        if not obj or not obj.image_file:
            return "—"
        return format_html(
            '<img src="{}" alt="{}" class="admin-thumb-preview">',
            obj.image_file.url,
            obj.alt_text or obj.title,
        )

    @admin.display(description="Markdown snippet")
    def markdown_code(self, obj):
        if not obj or not obj.markdown_snippet:
            return "Save to generate Markdown snippet."
        return format_html("<code>{}</code>", obj.markdown_snippet)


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
