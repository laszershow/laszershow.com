"""Database models for the laszer//focus blog app."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe
from taggit.managers import TaggableManager

from focus.markdown_utils import estimate_reading_time, render_markdown

PACIFIC_TZ = ZoneInfo("America/Los_Angeles")
ALLOWED_FOCUS_IMAGE_EXTENSIONS = ["png", "jpg", "jpeg", "webp", "gif", "svg"]


def next_wednesday_release(reference=None) -> datetime:
    """
    Return the next upcoming Wednesday at 9:00 AM America/Los_Angeles (as a UTC-aware datetime).

    Always strictly in the future: if called on a Wednesday at or after 9:00 AM PT,
    returns the following Wednesday.
    """
    now_pt = (reference or timezone.now()).astimezone(PACIFIC_TZ)
    days_ahead = (2 - now_pt.weekday()) % 7  # Monday=0, Tuesday=1, Wednesday=2
    target_date = now_pt.date() + timedelta(days=days_ahead)
    target_pt = datetime.combine(target_date, time(9, 0), tzinfo=PACIFIC_TZ)
    if target_pt <= now_pt:
        target_pt = datetime.combine(target_date + timedelta(days=7), time(9, 0), tzinfo=PACIFIC_TZ)
    return target_pt.astimezone(ZoneInfo("UTC"))


def next_open_wednesday_release(reference=None, *, exclude_pk=None) -> datetime:
    """
    Return the first upcoming Wednesday (9:00 AM PT, UTC-aware) that does not
    already have a published/scheduled FocusEntry on that PT calendar date.
    """
    candidate = next_wednesday_release(reference=reference)
    qs = FocusEntry.objects.filter(is_published=True, published_at__gte=candidate - timedelta(days=1))
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    booked_pt_dates = {
        dt.astimezone(PACIFIC_TZ).date()
        for dt in qs.values_list("published_at", flat=True)
        if dt is not None
    }
    while candidate.astimezone(PACIFIC_TZ).date() in booked_pt_dates:
        next_pt_date = candidate.astimezone(PACIFIC_TZ).date() + timedelta(days=7)
        candidate = datetime.combine(next_pt_date, time(9, 0), tzinfo=PACIFIC_TZ).astimezone(ZoneInfo("UTC"))
    return candidate


class FocusEntryQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True, published_at__lte=timezone.now())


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
        return f"{reverse('focus', urlconf='laszershow.urls')}?category={self.slug}"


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
    hero_image_file = models.FileField(
        upload_to="focus/",
        blank=True,
        validators=[FileExtensionValidator(ALLOWED_FOCUS_IMAGE_EXTENSIONS)],
        help_text="Optional uploaded hero graphic (persisted in /media/focus/ — no code deploy needed).",
    )
    hero_alt = models.CharField(
        max_length=200,
        blank=True,
        help_text="Accessible alt text describing the post graphic.",
    )
    body = models.TextField()
    posted = models.DateField(db_index=True, auto_now_add=True)
    published_at = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        help_text="Release date/time. Defaults to now (same-day release); set a future timestamp to schedule.",
    )
    updated_at = models.DateTimeField(auto_now=True)
    category = models.ForeignKey("focus.FocusCategory", on_delete=models.CASCADE)
    tags = TaggableManager(blank=True)
    is_published = models.BooleanField(
        default=False,
        help_text="Uncheck to save as a private draft.",
    )

    objects = FocusEntryQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-id"]
        verbose_name = "Focus entry"
        verbose_name_plural = "Focus entries"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("view_focus_entry", urlconf="laszershow.urls", kwargs={"slug": self.slug})

    @property
    def status_label(self) -> str:
        if not self.is_published:
            return "Draft"
        if self.published_at and self.published_at > timezone.now():
            return "Scheduled"
        return "Live"

    @property
    def excerpt(self) -> str:
        if self.summary:
            return self.summary
        text = self.body.strip()
        if len(text) <= 220:
            return text
        return text[:217].rsplit(" ", 1)[0] + "..."

    @property
    def body_html(self) -> str:
        return mark_safe(render_markdown(self.body))

    @property
    def hero_src(self) -> str:
        """Return uploaded media URL if present, else static hero asset URL."""
        if self.hero_image_file:
            return self.hero_image_file.url
        if self.hero_image:
            return static(self.hero_image)
        return ""

    @property
    def reading_time_minutes(self) -> int:
        return estimate_reading_time(self.body)


class FocusAsset(models.Model):
    """Uploaded inline image/diagram asset for referencing inside laszer//focus Markdown posts."""

    title = models.CharField(max_length=120)
    image_file = models.FileField(
        upload_to="focus/assets/",
        validators=[FileExtensionValidator(ALLOWED_FOCUS_IMAGE_EXTENSIONS)],
        help_text="Uploaded graphic persisted in /media/focus/assets/.",
    )
    alt_text = models.CharField(
        max_length=200,
        blank=True,
        help_text="Accessible description used in the Markdown snippet.",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-uploaded_at", "-id"]
        verbose_name = "Focus media asset"
        verbose_name_plural = "Focus media assets"

    def __str__(self):
        return self.title

    @property
    def markdown_snippet(self) -> str:
        alt = (self.alt_text or self.title).replace("]", "")
        return f"![{alt}]({self.image_file.url})" if self.image_file else ""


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
