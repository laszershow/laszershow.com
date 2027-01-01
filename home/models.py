"""Database models for the home app (site-wide updates feed)."""
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

ALLOWED_IMAGE_EXTENSIONS = ["png", "jpg", "jpeg", "webp", "gif", "svg"]


class SiteUpdate(models.Model):
    """A single entry in the homepage activity / updates feed."""

    class Category(models.TextChoices):
        BLOG = "blog", "Blog Post"
        PROJECT = "project", "Project"
        GAME = "game", "Game"
        GALLERY = "gallery", "Photo Gallery"
        SITE = "site", "Site Update"
        OTHER = "other", "Other"

    class Significance(models.TextChoices):
        MAJOR = "major", "Major"
        MINOR = "minor", "Minor"

    DEFAULT_CTA_LABELS = {
        Category.BLOG: "read post",
        Category.PROJECT: "view project",
        Category.GAME: "play game",
        Category.GALLERY: "view gallery",
        Category.SITE: "check it out",
        Category.OTHER: "view update",
    }

    title = models.CharField(max_length=140)
    summary = models.TextField(
        blank=True,
        help_text="Short blurb shown on major cards (or as an optional note on minor rows).",
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.SITE,
        db_index=True,
    )
    significance = models.CharField(
        max_length=10,
        choices=Significance.choices,
        default=Significance.MAJOR,
        db_index=True,
        help_text="Major updates render as full cards; minor updates render as compact changelog rows.",
    )
    url = models.CharField(
        max_length=300,
        blank=True,
        help_text="Optional internal path (e.g. /projects/laszershow-com/) or full https:// URL.",
    )
    link_label = models.CharField(
        max_length=60,
        blank=True,
        help_text="Optional button text for major cards (defaults automatically by category).",
    )
    image_file = models.FileField(
        upload_to="updates/",
        blank=True,
        validators=[FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS)],
        help_text="Optional preview image for major cards (persisted in media volume).",
    )
    image_url = models.URLField(
        blank=True,
        help_text="Optional external or static image URL if not uploading a file.",
    )
    is_pinned = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Pin this update to the top of the feed.",
    )
    is_published = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Uncheck to hide this item from the public feed.",
    )
    published_at = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        help_text="Controls feed ordering; edit to backdate or schedule.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Optional back-link to the originating model (BlogEntry, Project, ProjectUpdate, etc.)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="site_updates",
    )
    object_id = models.PositiveBigIntegerField(null=True, blank=True)
    source_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        ordering = ["-is_pinned", "-published_at", "-id"]
        indexes = [
            models.Index(fields=["is_published", "-is_pinned", "-published_at"]),
            models.Index(fields=["content_type", "object_id"]),
        ]
        verbose_name = "Site update"
        verbose_name_plural = "Site updates"

    def __str__(self):
        return f"[{self.get_significance_display()}] {self.title}"

    @property
    def is_major(self) -> bool:
        return self.significance == self.Significance.MAJOR

    @property
    def image_src(self) -> str:
        if self.image_file:
            return self.image_file.url
        return self.image_url

    @property
    def is_external_url(self) -> bool:
        return self.url.startswith(("http://", "https://"))

    @property
    def cta_label(self) -> str:
        if self.link_label:
            return self.link_label
        return self.DEFAULT_CTA_LABELS.get(self.category, "view update")

    @classmethod
    def for_source(cls, source):
        """Return the existing SiteUpdate linked to a source model instance, if any."""
        if not source or not getattr(source, "pk", None):
            return None
        ct = ContentType.objects.get_for_model(source, for_concrete_model=False)
        return cls.objects.filter(content_type=ct, object_id=source.pk).first()

    @classmethod
    def sync_from_source(
        cls,
        source,
        significance: str,
        *,
        category: str,
        title: str,
        summary: str = "",
        url: str = "",
        image_url: str = "",
        is_published: bool = True,
        published_at=None,
    ):
        """
        Create, update, or unpublish a feed entry linked to a source model instance.

        - If `significance` is empty/None: unpublish any existing linked feed entry
          (leaving it intact in admin in case you re-enable it later).
        - If `significance` is 'major' or 'minor': create a new feed entry if none
          exists, or update significance / URL / publish state on the existing one
          without clobbering any custom title or summary edited directly in admin.
        """
        ct = ContentType.objects.get_for_model(source, for_concrete_model=False)
        existing = cls.objects.filter(content_type=ct, object_id=source.pk).first()

        if not significance:
            if existing and existing.is_published:
                existing.is_published = False
                existing.save(update_fields=["is_published", "updated_at"])
            return existing

        if existing:
            changed_fields = []
            if existing.significance != significance:
                existing.significance = significance
                changed_fields.append("significance")
            if existing.is_published != is_published:
                existing.is_published = is_published
                changed_fields.append("is_published")
            if url and existing.url != url:
                existing.url = url
                changed_fields.append("url")
            if published_at is not None and existing.published_at != published_at:
                existing.published_at = published_at
                changed_fields.append("published_at")
            if changed_fields:
                changed_fields.append("updated_at")
                existing.save(update_fields=changed_fields)
            return existing

        return cls.objects.create(
            title=title[:140],
            summary=summary,
            category=category,
            significance=significance,
            url=url[:300],
            image_url=image_url,
            is_published=is_published,
            published_at=published_at or timezone.now(),
            content_type=ct,
            object_id=source.pk,
        )


class ContactSubmission(models.Model):
    """Spam-protected feedback / contact message submitted via /about/#contact."""

    class Topic(models.TextChoices):
        FEEDBACK = "feedback", "Site feedback"
        BUG = "bug", "Bug report"
        GAME_IDEA = "game_idea", "Game idea"
        COLLAB = "collab", "Collaboration / question"
        OTHER = "other", "Other"

    name = models.CharField(max_length=80)
    email = models.EmailField(blank=True)
    topic = models.CharField(max_length=20, choices=Topic.choices, default=Topic.FEEDBACK)
    message = models.TextField(max_length=2000)
    is_resolved = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Contact submission"
        verbose_name_plural = "Contact submissions"

    def __str__(self):
        return f"[{self.get_topic_display()}] {self.name} ({self.created_at:%Y-%m-%d})"
