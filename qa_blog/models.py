"""Database models for the QA blog app."""
from django.db import models
from django.urls import reverse
from taggit.managers import TaggableManager


class BlogCategory(models.Model):
    title = models.CharField(max_length=100, db_index=True)
    slug = models.SlugField(max_length=100, db_index=True)

    class Meta:
        ordering = ["title"]
        verbose_name_plural = "Blog categories"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return f"{reverse('qa_blog')}?category={self.slug}"


class BlogEntry(models.Model):
    title = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    summary = models.CharField(
        max_length=260,
        blank=True,
        help_text="Optional short preview displayed on the QA blog index.",
    )
    body = models.TextField()
    posted = models.DateField(db_index=True, auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    category = models.ForeignKey("qa_blog.BlogCategory", on_delete=models.CASCADE)
    tags = TaggableManager(blank=True)
    is_published = models.BooleanField(
        default=False,
        help_text="Uncheck to save as a private draft.",
    )

    class Meta:
        ordering = ["-posted", "-id"]
        verbose_name_plural = "Blog entries"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("view_blog_entry", kwargs={"slug": self.slug})

    @property
    def excerpt(self) -> str:
        if self.summary:
            return self.summary
        text = self.body.strip()
        if len(text) <= 220:
            return text
        return text[:217].rsplit(" ", 1)[0] + "..."
