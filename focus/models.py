"""Database models for the laszer//focus blog app."""
from django.conf import settings
from django.db import models
from django.urls import reverse
from taggit.managers import TaggableManager


class FocusCategory(models.Model):
    title = models.CharField(max_length=100, db_index=True)
    slug = models.SlugField(max_length=100, db_index=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Focus category"
        verbose_name_plural = "Focus categories"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return f"{reverse('focus')}?category={self.slug}"


class FocusEntry(models.Model):
    title = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    summary = models.CharField(
        max_length=260,
        blank=True,
        help_text="Optional short preview displayed on the laszer//focus index.",
    )
    hero_image = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional static asset path (e.g. laszershow/assets/focus/currency-of-qa.svg).",
    )
    hero_alt = models.CharField(
        max_length=200,
        blank=True,
        help_text="Accessible alt text describing the post graphic.",
    )
    body = models.TextField()
    posted = models.DateField(db_index=True, auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    category = models.ForeignKey("focus.FocusCategory", on_delete=models.CASCADE)
    tags = TaggableManager(blank=True)
    is_published = models.BooleanField(
        default=False,
        help_text="Uncheck to save as a private draft.",
    )

    class Meta:
        ordering = ["-posted", "-id"]
        verbose_name = "Focus entry"
        verbose_name_plural = "Focus entries"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("view_focus_entry", kwargs={"slug": self.slug})

    @property
    def excerpt(self) -> str:
        if self.summary:
            return self.summary
        text = self.body.strip()
        if len(text) <= 220:
            return text
        return text[:217].rsplit(" ", 1)[0] + "..."


class BlogComment(models.Model):
    """Moderated plain-text comment (with 1-level replies) on a laszer//focus post."""

    entry = models.ForeignKey(
        FocusEntry,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="focus_comments",
    )
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="replies",
    )
    body = models.TextField(max_length=1500)
    is_approved = models.BooleanField(default=True, db_index=True)
    is_deleted = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["entry", "is_approved", "is_deleted", "created_at"]),
        ]
        verbose_name = "Focus comment"
        verbose_name_plural = "Focus comments"

    def __str__(self):
        return f"@{self.author.username} on {self.entry.slug}"
