"""Zero-PII daily aggregate metric counters."""
from datetime import timedelta

from django.db import IntegrityError, models, transaction
from django.db.models import F, Min, Sum
from django.utils import timezone


class DailyMetric(models.Model):
    """Aggregate daily counter with zero PII (no IPs, user agents, cookies, or IDs)."""

    class EventType(models.TextChoices):
        PAGEVIEW = "pageview", "Page View"
        GAME_START = "game_start", "Game Started"
        GAME_OVER = "game_over", "Game Completed"
        FEED_LOAD_MORE = "feed_load_more", "Feed Load More"
        OUTBOUND_CLICK = "outbound_click", "Outbound Click"

    date = models.DateField(default=timezone.localdate, db_index=True)
    event_type = models.CharField(
        max_length=32,
        choices=EventType.choices,
        db_index=True,
    )
    target = models.CharField(
        max_length=120,
        db_index=True,
        help_text="Normalized page path (e.g. '/') or generic event target (e.g. 'bug_zapper').",
    )
    count = models.PositiveBigIntegerField(default=0)

    class Meta:
        ordering = ["-date", "-count", "event_type", "target"]
        constraints = [
            models.UniqueConstraint(
                fields=["date", "event_type", "target"],
                name="unique_daily_metric",
            ),
        ]
        indexes = [
            models.Index(fields=["event_type", "date"]),
            models.Index(fields=["event_type", "target"]),
        ]
        verbose_name = "Daily metric"
        verbose_name_plural = "Daily metrics"

    def __str__(self):
        return f"{self.date} | {self.event_type} | {self.target}: {self.count}"

    @staticmethod
    def normalize_target(raw_target: str) -> str:
        """Strip query strings/fragments and normalize length to keep targets strictly non-PII."""
        if not raw_target:
            return ""
        cleaned = str(raw_target).strip().split("?", 1)[0].split("#", 1)[0].strip()
        return cleaned[:120]

    @classmethod
    def record(cls, event_type: str, target: str, *, event_date=None, increment: int = 1):
        """Atomically increment the daily counter for (date, event_type, target)."""
        clean_target = cls.normalize_target(target)
        if not clean_target or increment < 1:
            return None

        metric_date = event_date or timezone.localdate()
        updated = cls.objects.filter(
            date=metric_date,
            event_type=event_type,
            target=clean_target,
        ).update(count=F("count") + increment)

        if updated:
            return updated

        try:
            with transaction.atomic():
                cls.objects.create(
                    date=metric_date,
                    event_type=event_type,
                    target=clean_target,
                    count=increment,
                )
        except IntegrityError:
            cls.objects.filter(
                date=metric_date,
                event_type=event_type,
                target=clean_target,
            ).update(count=F("count") + increment)
        return 1

    @classmethod
    def get_public_summary(cls, days: int = 30) -> dict:
        """Return aggregate zero-PII stats suitable for polling on the projects page."""
        today = timezone.localdate()
        cutoff = today - timedelta(days=max(1, days) - 1)

        totals_by_type = dict(
            cls.objects.values("event_type")
            .annotate(total=Sum("count"))
            .values_list("event_type", "total")
        )

        recent_pageviews = (
            cls.objects.filter(
                event_type=cls.EventType.PAGEVIEW,
                date__gte=cutoff,
            ).aggregate(total=Sum("count"))["total"]
            or 0
        )

        top_pages = list(
            cls.objects.filter(event_type=cls.EventType.PAGEVIEW)
            .values("target")
            .annotate(views=Sum("count"))
            .order_by("-views", "target")[:5]
        )

        earliest = cls.objects.aggregate(first_date=Min("date"))["first_date"]

        return {
            "window_days": days,
            "tracking_since": earliest.isoformat() if earliest else None,
            "total_pageviews": totals_by_type.get(cls.EventType.PAGEVIEW, 0),
            "recent_pageviews": recent_pageviews,
            "games_started": totals_by_type.get(cls.EventType.GAME_START, 0),
            "games_completed": totals_by_type.get(cls.EventType.GAME_OVER, 0),
            "feed_load_more": totals_by_type.get(cls.EventType.FEED_LOAD_MORE, 0),
            "outbound_clicks": totals_by_type.get(cls.EventType.OUTBOUND_CLICK, 0),
            "top_pages": [
                {"path": row["target"], "views": row["views"]} for row in top_pages
            ],
        }
