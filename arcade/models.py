"""Database models for laszer//cade games."""
from django.db import models
from django.urls import reverse


class ArcadeGame(models.Model):
    """A playable cabinet or upcoming experiment housed in laszer//cade."""

    class Status(models.TextChoices):
        PLAYABLE = "playable", "Playable"
        BETA = "beta", "Beta"
        COMING_SOON = "coming_soon", "Coming Soon"

    title = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    tagline = models.CharField(
        max_length=220,
        help_text="Short one-line pitch shown on the laszer//cade cabinet card.",
    )
    description = models.TextField(
        blank=True,
        help_text="Longer notes, rules, or backstory displayed on the game cabinet page.",
    )
    genre = models.CharField(
        max_length=40,
        default="Arcade",
        help_text="Short genre tag (e.g. Laser Defense, Puzzle, Reflex).",
    )
    controls_hint = models.CharField(
        max_length=140,
        blank=True,
        help_text="Quick control summary (e.g. Tap or click to fire laser).",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PLAYABLE,
        db_index=True,
    )
    cabinet_template = models.CharField(
        max_length=120,
        blank=True,
        help_text="Django template partial for the playable game (e.g. arcade/partials/bug_zapper.html).",
    )
    script_path = models.CharField(
        max_length=160,
        blank=True,
        help_text="Optional static JS path for this game (e.g. laszershow/bug_zapper.js).",
    )
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True, db_index=True)
    display_order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first in the laszer//cade lobby.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "-is_featured", "title"]
        verbose_name = "Arcade game"
        verbose_name_plural = "Arcade games"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("arcade_game", kwargs={"slug": self.slug})

    @property
    def is_playable(self) -> bool:
        return bool(self.cabinet_template) and self.status != self.Status.COMING_SOON
