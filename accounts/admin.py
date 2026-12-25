"""Django admin configuration for user profiles."""
from django.contrib import admin

from accounts.models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "bio", "created_at", "updated_at")
    search_fields = ("user__username", "user__email", "bio")
    readonly_fields = ("created_at", "updated_at")
