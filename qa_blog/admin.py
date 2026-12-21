"""Django admin configuration for the QA blog app."""
from django.contrib import admin
from qa_blog.models import BlogCategory, BlogEntry


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    list_display = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title",)


@admin.register(BlogEntry)
class BlogEntryAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_published", "posted", "updated_at")
    list_editable = ("is_published",)
    list_filter = ("is_published", "category", "posted")
    search_fields = ("title", "summary", "body")
    exclude = ("posted",)
    prepopulated_fields = {"slug": ("title",)}
