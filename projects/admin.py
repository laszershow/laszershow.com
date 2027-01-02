"""Django admin configuration for laszer//lab (Django app: projects)."""
from datetime import datetime, time
from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from home.feed_admin import FeedAnnouncementAdminMixin, FeedAnnouncementFormMixin
from home.models import SiteUpdate
from projects.models import (
    Project,
    ProjectLink,
    ProjectScreenshot,
    ProjectUpdate,
    Technology,
)


class ProjectAdminForm(FeedAnnouncementFormMixin):
    class Meta:
        model = Project
        fields = "__all__"


class ProjectUpdateInlineForm(FeedAnnouncementFormMixin):
    class Meta:
        model = ProjectUpdate
        fields = ("date", "version", "title", "notes", "feed_announcement")


def _project_update_feed_payload(update: ProjectUpdate) -> dict:
    prefix = f"{update.project.title} ({update.version}): " if update.version else f"{update.project.title}: "
    published_at = timezone.make_aware(
        datetime.combine(update.date, time(12, 0)),
        timezone.get_current_timezone(),
    )
    return {
        "category": SiteUpdate.Category.PROJECT,
        "title": f"{prefix}{update.title}",
        "summary": update.notes,
        "url": update.project.get_absolute_url(),
        "is_published": update.project.is_published,
        "published_at": published_at,
    }


@admin.register(Technology)
class TechnologyAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


class ProjectScreenshotInline(admin.TabularInline):
    model = ProjectScreenshot
    extra = 1
    readonly_fields = ("thumb_preview",)
    fields = ("title", "thumb_preview", "image_file", "image_url", "caption", "display_order")

    @admin.display(description="Preview")
    def thumb_preview(self, obj):
        if not obj or not obj.src:
            return "—"
        return format_html(
            '<img src="{}" alt="{}" class="admin-thumb-preview">',
            obj.src,
            obj.title,
        )


class ProjectLinkInline(admin.TabularInline):
    model = ProjectLink
    extra = 1
    fields = ("label", "url", "display_order")


class ProjectUpdateInline(admin.StackedInline):
    model = ProjectUpdate
    form = ProjectUpdateInlineForm
    extra = 0
    fields = ("date", "version", "title", "notes", "feed_announcement")


@admin.register(Project)
class ProjectAdmin(FeedAnnouncementAdminMixin, admin.ModelAdmin):
    form = ProjectAdminForm
    list_display = ("title", "status", "is_featured", "is_published", "display_order", "updated_at")
    list_filter = ("status", "is_featured", "is_published", "technologies")
    list_editable = ("is_featured", "is_published", "display_order")
    search_fields = ("title", "tagline", "goals", "learnings")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("technologies",)
    inlines = [ProjectScreenshotInline, ProjectLinkInline, ProjectUpdateInline]
    fieldsets = (
        (None, {"fields": ("title", "slug", "tagline", "status")}),
        ("Details", {"fields": ("goals", "architecture_notes", "learnings", "technologies")}),
        ("Links", {"fields": ("live_url", "repo_url")}),
        ("Display", {"fields": ("is_featured", "is_published", "display_order")}),
        ("Home Feed", {"fields": ("feed_announcement",)}),
    )

    def get_feed_payload(self, obj) -> dict:
        first_shot = obj.screenshots.first()
        return {
            "category": SiteUpdate.Category.PROJECT,
            "title": obj.title,
            "summary": obj.tagline,
            "url": obj.get_absolute_url(),
            "image_url": first_shot.image_url if (first_shot and first_shot.image_url) else "",
            "is_published": obj.is_published,
        }

    def save_formset(self, request, form, formset, change):
        if formset.model is not ProjectUpdate:
            super().save_formset(request, form, formset, change)
            return

        from django.contrib.contenttypes.models import ContentType

        deleted_pks = [
            inline_form.instance.pk
            for inline_form in formset.forms
            if getattr(inline_form, "cleaned_data", None)
            and inline_form.cleaned_data.get("DELETE")
            and inline_form.instance.pk
        ]

        super().save_formset(request, form, formset, change)

        if deleted_pks:
            ct = ContentType.objects.get_for_model(ProjectUpdate, for_concrete_model=False)
            SiteUpdate.objects.filter(
                content_type=ct,
                object_id__in=deleted_pks,
                is_published=True,
            ).update(is_published=False)

        for inline_form in formset.forms:
            cleaned = getattr(inline_form, "cleaned_data", None)
            if not cleaned or cleaned.get("DELETE"):
                continue
            instance = inline_form.instance
            if not instance.pk:
                continue
            significance = cleaned.get("feed_announcement", "")
            SiteUpdate.sync_from_source(
                instance,
                significance,
                **_project_update_feed_payload(instance),
            )
