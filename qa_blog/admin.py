"""Django admin configuration for the QA blog app."""
from django.contrib import admin
from qa_blog.models import BlogCategory, BlogEntry


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    list_display = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(BlogEntry)
class BlogEntryAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "posted")
    list_filter = ("category", "posted")
    search_fields = ("title", "body")
    exclude = ("posted",)
    prepopulated_fields = {"slug": ("title",)}
