"""Database models for laszer//cade games and high-score leaderboards."""
import random
import re

from django.conf import settings
from django.db import models
from django.urls import reverse

CALLSIGN_ADJECTIVES = (
    "NEON", "CYBER", "LASER", "PIXEL", "SYNTH", "TURBO", "HYPER", "RETRO",
    "PULSE", "PRISM", "ASTRO", "SOLAR", "SONIC", "DELTA", "OMEGA", "VOLT",
    "GLITCH", "BINARY", "VECTOR", "COSMIC",
)

CALLSIGN_NOUNS = (
    "FOX", "OWL", "LYNX", "WOLF", "HAWK", "BEAR", "VIPER", "CRANE",
    "DRAKE", "OTTER", "TIGER", "RAVEN", "SHARK", "GECKO", "PANDA", "FALCON",
    "BADGER", "MANTIS", "COBRA", "COMET",
)

CALLSIGN_PATTERN = re.compile(
    r"^(" + "|".join(CALLSIGN_ADJECTIVES) + r")-(" + "|".join(CALLSIGN_NOUNS) + r")-\d{2}$"
)


def generate_arcade_callsign() -> str:
    """Generate a fun, zero-PII retro arcade callsign for unregistered players."""
    adj = random.choice(CALLSIGN_ADJECTIVES)
    noun = random.choice(CALLSIGN_NOUNS)
    num = random.randint(10, 99)
    return f"{adj}-{noun}-{num}"


def resolve_player_name(request, requested_callsign: str = "") -> str:
    """Return authenticated username, or a validated/fresh retro callsign for guests."""
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        return user.get_username()[:32]

    candidate = str(requested_callsign or "").strip().upper()
    if CALLSIGN_PATTERN.match(candidate):
        return candidate
    return generate_arcade_callsign()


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
    daily_seed_revision = models.PositiveIntegerField(
        default=0,
        help_text="Increment to manually regenerate today's daily letter values and reset client boards.",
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
        return reverse("arcade_game", urlconf="laszershow.urls", kwargs={"slug": self.slug})

    PREVIEW_ART_BY_SLUG = {
        "bug-zapper": "laszershow/assets/arcade/bug-zapper.svg",
        "cipher-score": "laszershow/assets/arcade/cipher-score.svg",
        "cipher-shift": "laszershow/assets/arcade/cipher-shift.svg",
        "signal-lock": "laszershow/assets/arcade/signal-lock.svg",
        "packet-rush": "laszershow/assets/arcade/packet-rush.svg",
    }
    DEFAULT_PREVIEW_ART = "laszershow/assets/arcade/default-cabinet.svg"

    @property
    def is_playable(self) -> bool:
        return bool(self.cabinet_template) and self.status != self.Status.COMING_SOON

    @property
    def preview_image_path(self) -> str:
        """Return static asset path for this cabinet's arcade marquee preview art."""
        return self.PREVIEW_ART_BY_SLUG.get(self.slug, self.DEFAULT_PREVIEW_ART)


class ArcadeScore(models.Model):
    """High score entry for a laszer//cade cabinet (supports guests via retro callsigns and future users)."""

    game = models.ForeignKey(
        ArcadeGame,
        on_delete=models.CASCADE,
        related_name="scores",
    )
    mode = models.CharField(
        max_length=32,
        default="default",
        db_index=True,
        help_text="Difficulty or mode bucket (e.g. default, easy, normal, hard, endless, daily).",
    )
    puzzle_date = models.DateField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Set for daily-reset leaderboards; null for all-time high scores.",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="arcade_scores",
    )
    player_name = models.CharField(max_length=32)
    score = models.IntegerField(db_index=True)
    is_archive_run = models.BooleanField(
        default=False,
        db_index=True,
        help_text="True when recorded after the live Pacific day ended (never displaces the Live-Day Champion).",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "created_at"]
        indexes = [
            models.Index(fields=["game", "mode", "puzzle_date", "-score", "created_at"]),
            models.Index(fields=["game", "mode", "puzzle_date", "is_archive_run", "-score", "created_at"]),
        ]
        verbose_name = "Arcade high score"
        verbose_name_plural = "Arcade high scores"

    def __str__(self):
        scope = f" ({self.puzzle_date})" if self.puzzle_date else ""
        return f"{self.game.slug} [{self.mode}{scope}] {self.player_name}: {self.score}"

    @classmethod
    def live_day_champion(cls, game, *, mode: str = "normal", puzzle_date=None):
        """Return the locked Live-Day Champion (#1 non-archive score) for a daily puzzle date."""
        if puzzle_date is None:
            return None
        return (
            cls.objects.filter(
                game=game,
                mode=mode,
                puzzle_date=puzzle_date,
                is_archive_run=False,
            )
            .order_by("-score", "created_at")
            .first()
        )

    @classmethod
    def top_scores(cls, game, *, mode: str = "default", puzzle_date=None, limit: int = 10) -> list:
        """Return serialized top-N leaderboard entries for a game/mode/date."""
        qs = cls.objects.filter(game=game, mode=mode)
        if puzzle_date is not None:
            qs = qs.filter(puzzle_date=puzzle_date)
        else:
            qs = qs.filter(puzzle_date__isnull=True)

        rows = qs.order_by("-score", "created_at")[:limit]
        return [
            {
                "rank": idx + 1,
                "player_name": row.player_name,
                "score": row.score,
                "is_registered": row.user_id is not None,
                "recorded_at": row.created_at.strftime("%b %d"),
            }
            for idx, row in enumerate(rows)
        ]
