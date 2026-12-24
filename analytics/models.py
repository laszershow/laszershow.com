"""Zero-PII daily aggregate metric counters and period-salted DAU/MAU/YAU buckets."""
from datetime import timedelta
import hashlib

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.db.models import F, Min, Sum
from django.utils import timezone


class ActiveVisitorBucket(models.Model):
    """
    Period-salted opaque hash set for zero-PII DAU / MAU / YAU counts.

    Each period (day, month, year) mixes the period key and SECRET_KEY into the
    SHA-256 hash so hashes are strictly unlinkable across periods and never store
    raw IP addresses, User-Agents, or cookies.
    """

    class PeriodType(models.TextChoices):
        DAILY = "daily", "Daily"
        MONTHLY = "monthly", "Monthly"
        YEARLY = "yearly", "Yearly"

    period_type = models.CharField(
        max_length=10,
        choices=PeriodType.choices,
        db_index=True,
    )
    period_key = models.CharField(
        max_length=10,
        db_index=True,
        help_text="UTC period key: YYYY-MM-DD (daily), YYYY-MM (monthly), or YYYY (yearly).",
    )
    visitor_hash = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-period_key", "period_type"]
        constraints = [
            models.UniqueConstraint(
                fields=["period_type", "period_key", "visitor_hash"],
                name="unique_active_visitor_bucket",
            ),
        ]
        indexes = [
            models.Index(fields=["period_type", "period_key"]),
        ]
        verbose_name = "Active visitor bucket"
        verbose_name_plural = "Active visitor buckets"

    def __str__(self):
        return f"{self.period_type} | {self.period_key} | {self.visitor_hash[:8]}"

    @staticmethod
    def _extract_client_fingerprint(request) -> str:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = forwarded.split(",", 1)[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")
        ua = request.META.get("HTTP_USER_AGENT", "")
        return f"{ip}|{ua}"

    @staticmethod
    def _hash_for_period(fingerprint: str, period_type: str, period_key: str) -> str:
        secret = getattr(settings, "SECRET_KEY", "") or "laszershow-fallback"
        payload = f"{secret}:{period_type}:{period_key}:{fingerprint}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]

    @classmethod
    def record_visit(cls, request, *, event_date=None):
        """Record an opaque unique visitor hash for today's daily, monthly, and yearly buckets."""
        day = event_date or timezone.localdate()
        fingerprint = cls._extract_client_fingerprint(request)
        if not fingerprint or fingerprint == "|":
            return

        periods = [
            (cls.PeriodType.DAILY, day.isoformat()),
            (cls.PeriodType.MONTHLY, day.strftime("%Y-%m")),
            (cls.PeriodType.YEARLY, day.strftime("%Y")),
        ]
        rows = [
            cls(
                period_type=ptype,
                period_key=pkey,
                visitor_hash=cls._hash_for_period(fingerprint, ptype, pkey),
            )
            for ptype, pkey in periods
        ]
        cls.objects.bulk_create(rows, ignore_conflicts=True)

    @classmethod
    def get_active_counts(cls, *, ref_date=None) -> dict:
        """Return exact zero-PII DAU, MAU, and YAU counts for the reference date."""
        day = ref_date or timezone.localdate()
        day_key = day.isoformat()
        month_key = day.strftime("%Y-%m")
        year_key = day.strftime("%Y")

        return {
            "dau": cls.objects.filter(
                period_type=cls.PeriodType.DAILY,
                period_key=day_key,
            ).count(),
            "mau": cls.objects.filter(
                period_type=cls.PeriodType.MONTHLY,
                period_key=month_key,
            ).count(),
            "yau": cls.objects.filter(
                period_type=cls.PeriodType.YEARLY,
                period_key=year_key,
            ).count(),
        }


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

        # Per-game aggregate breakdown across all arcade games
        starts_by_game = dict(
            cls.objects.filter(event_type=cls.EventType.GAME_START)
            .values("target")
            .annotate(total=Sum("count"))
            .values_list("target", "total")
        )
        completions_by_game = dict(
            cls.objects.filter(event_type=cls.EventType.GAME_OVER)
            .values("target")
            .annotate(total=Sum("count"))
            .values_list("target", "total")
        )
        all_game_keys = sorted(
            set(starts_by_game.keys()) | set(completions_by_game.keys()),
            key=lambda k: (-starts_by_game.get(k, 0), -completions_by_game.get(k, 0), k),
        )
        games_breakdown = []
        for game_key in all_game_keys:
            starts = starts_by_game.get(game_key, 0)
            completions = completions_by_game.get(game_key, 0)
            rate = round((completions / starts) * 100) if starts > 0 else 0
            games_breakdown.append(
                {
                    "game": game_key,
                    "label": game_key.replace("_", " ").replace("-", " "),
                    "starts": starts,
                    "completions": completions,
                    "completion_rate": min(100, rate),
                }
            )

        # Last 14 days daily pageview trend (zero-filled for continuous chart)
        trend_days = 14
        trend_start = today - timedelta(days=trend_days - 1)
        daily_pv_map = dict(
            cls.objects.filter(
                event_type=cls.EventType.PAGEVIEW,
                date__gte=trend_start,
                date__lte=today,
            )
            .values("date")
            .annotate(total=Sum("count"))
            .values_list("date", "total")
        )
        daily_pageviews = []
        for offset in range(trend_days):
            d = trend_start + timedelta(days=offset)
            daily_pageviews.append(
                {
                    "date": d.isoformat(),
                    "label": d.strftime("%b %d"),
                    "views": daily_pv_map.get(d, 0),
                }
            )

        earliest = cls.objects.aggregate(first_date=Min("date"))["first_date"]
        active_users = ActiveVisitorBucket.get_active_counts(ref_date=today)

        return {
            "window_days": days,
            "tracking_since": earliest.isoformat() if earliest else None,
            "dau": active_users["dau"],
            "mau": active_users["mau"],
            "yau": active_users["yau"],
            "total_pageviews": totals_by_type.get(cls.EventType.PAGEVIEW, 0),
            "recent_pageviews": recent_pageviews,
            "games_started": totals_by_type.get(cls.EventType.GAME_START, 0),
            "games_completed": totals_by_type.get(cls.EventType.GAME_OVER, 0),
            "feed_load_more": totals_by_type.get(cls.EventType.FEED_LOAD_MORE, 0),
            "outbound_clicks": totals_by_type.get(cls.EventType.OUTBOUND_CLICK, 0),
            "games_breakdown": games_breakdown,
            "daily_pageviews": daily_pageviews,
            "top_pages": [
                {"path": row["target"], "views": row["views"]} for row in top_pages
            ],
        }
