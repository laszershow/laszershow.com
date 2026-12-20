"""Django admin configuration for the projects showcase app."""
from django.contrib import admin
from projects.models import (
    Project,
    ProjectLink,
    ProjectScreenshot,
    ProjectUpdate,
    Technology,
)


@admin.register(Technology)
class TechnologyAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


class ProjectScreenshotInline(admin.TabularInline):
    model = ProjectScreenshot
    extra = 1
    fields = ("title", "image_file", "image_url", "caption", "display_order")


class ProjectLinkInline(admin.TabularInline):
    model = ProjectLink
    extra = 1
    fields = ("label", "url", "display_order")


class ProjectUpdateInline(admin.StackedInline):
    model = ProjectUpdate
    extra = 0
    fields = ("date", "version", "title", "notes")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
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
    )
