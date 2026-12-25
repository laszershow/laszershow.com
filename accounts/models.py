"""Lightweight user profile model for laszershow.com accounts."""
from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Optional bio and claimed guest callsign history linked to a Django user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    bio = models.CharField(
        max_length=280,
        blank=True,
        help_text="Optional short bio displayed on your public /u/<username>/ profile.",
    )
    claimed_callsigns = models.JSONField(
        default=list,
        blank=True,
        help_text="List of guest arcade callsigns claimed by this account.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "User profile"
        verbose_name_plural = "User profiles"

    def __str__(self):
        return f"@{self.user.username}"

    @classmethod
    def for_user(cls, user):
        """Return (and lazily create) the UserProfile for an authenticated user."""
        profile, _ = cls.objects.get_or_create(user=user)
        return profile
