"""Database models for the projects showcase app."""
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse

ALLOWED_IMAGE_EXTENSIONS = ["png", "jpg", "jpeg", "webp", "gif", "svg"]


def _parse_lines(text: str):
    """Split multiline text into clean bullet/paragraph items."""
    items = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(("- ", "* ")):
            line = line[2:].strip()
        items.append(line)
    return items


class Technology(models.Model):
    """A reusable technology, framework, or cloud service tag."""

    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Technologies"

    def __str__(self):
        return self.name


class Project(models.Model):
    """A portfolio project with goals, stack, learnings, links, screenshots, and devlog."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        ARCHIVED = "archived", "Archived"

    title = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    tagline = models.CharField(
        max_length=220,
        help_text="Short one-line summary displayed on project cards.",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    goals = models.TextField(
        help_text="What you set out to build or solve (one point per line).",
    )
    architecture_notes = models.TextField(
        blank=True,
        help_text="Optional notes on how it's built, tradeoffs, or infrastructure.",
    )
    learnings = models.TextField(
        blank=True,
        help_text="Key takeaways, surprises, or lessons learned (one point per line).",
    )
    technologies = models.ManyToManyField(
        Technology,
        blank=True,
        related_name="projects",
    )
    live_url = models.URLField(blank=True)
    repo_url = models.URLField(blank=True)
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "-is_featured", "-updated_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("lab_detail", urlconf="laszershow.urls", kwargs={"slug": self.slug})

    @property
    def goal_items(self):
        return _parse_lines(self.goals)

    @property
    def learning_items(self):
        return _parse_lines(self.learnings)

    @property
    def architecture_items(self):
        return _parse_lines(self.architecture_notes)


class ProjectScreenshot(models.Model):
    """A screenshot or diagram attached to a project."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="screenshots",
    )
    title = models.CharField(max_length=120)
    image_file = models.FileField(
        upload_to="projects/screenshots/",
        blank=True,
        validators=[FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS)],
        help_text="Upload an image (persisted in Docker media_volume and served at /media/).",
    )
    image_url = models.CharField(
        max_length=255,
        blank=True,
        help_text="Optional external URL or static path (e.g. /static/laszershow/assets/...).",
    )
    caption = models.CharField(max_length=240, blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        return f"{self.project.title} — {self.title}"

    @property
    def src(self) -> str:
        if self.image_file:
            return self.image_file.url
        return self.image_url


class ProjectLink(models.Model):
    """Additional links for a project (write-ups, docs, demos, etc.)."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="extra_links",
    )
    label = models.CharField(max_length=80)
    url = models.URLField()
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        return f"{self.project.title} — {self.label}"


class ProjectUpdate(models.Model):
    """Optional devlog / changelog entry tracking milestones and notable changes."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="updates",
    )
    date = models.DateField()
    version = models.CharField(
        max_length=32,
        blank=True,
        help_text="Optional release tag (e.g., v1.1.0).",
    )
    title = models.CharField(max_length=140)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        prefix = f"[{self.version}] " if self.version else ""
        return f"{prefix}{self.title}"
