"""Zero-PII daily aggregate metric counters, period-salted DAU/MAU/YAU buckets, and QA telemetry.

Privacy invariant:
- No cookies, raw IP addresses, user-agent strings, or cross-period visitor IDs
  are ever persisted. Active-visitor buckets store only a truncated SHA-256 hash
  salted with SECRET_KEY + the current day/month/year key.
"""
from datetime import timedelta
import hashlib

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.db.models import Avg, Count, F, Min, Sum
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


class TestRun(models.Model):
    """Historical automated test execution record (CI unit, Playwright E2E, nightly prod smoke)."""

    __test__ = False

    class Suite(models.TextChoices):
        UNIT = "unit", "Unit & Coverage"
        PLAYWRIGHT_E2E = "playwright-e2e", "Playwright E2E"
        PROD_SMOKE = "prod-smoke", "Prod Smoke"

    class Status(models.TextChoices):
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"

    suite = models.CharField(max_length=24, choices=Suite.choices, db_index=True)
    status = models.CharField(max_length=12, choices=Status.choices, db_index=True)
    commit_sha = models.CharField(max_length=40, blank=True)
    branch = models.CharField(max_length=120, blank=True)
    pr_number = models.PositiveIntegerField(null=True, blank=True)
    passed = models.PositiveIntegerField(default=0)
    failed = models.PositiveIntegerField(default=0)
    skipped = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    duration_seconds = models.FloatField(default=0.0)
    coverage_pct = models.FloatField(null=True, blank=True)
    workflow_url = models.URLField(blank=True)
    ran_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-ran_at", "-id"]
        indexes = [
            models.Index(fields=["suite", "-ran_at"]),
            models.Index(fields=["status", "-ran_at"]),
        ]
        verbose_name = "Test run"
        verbose_name_plural = "Test runs"

    def __str__(self):
        short_sha = self.commit_sha[:7] if self.commit_sha else "local"
        return f"{self.suite} | {self.status} | {short_sha} ({self.passed}/{self.total})"

    @property
    def short_sha(self) -> str:
        return self.commit_sha[:7] if self.commit_sha else "—"

    @classmethod
    def get_public_dashboard_summary(cls, limit: int = 30) -> dict:
        """Compute aggregate pass-rate, coverage, streak, nightly status, and recent history."""
        all_qs = cls.objects.all()
        total_runs = all_qs.count()
        passed_runs = all_qs.filter(status=cls.Status.PASSED).count()
        pass_rate_pct = round((passed_runs / total_runs) * 100, 1) if total_runs else 0.0

        latest_cov_run = (
            all_qs.filter(coverage_pct__isnull=False)
            .only("coverage_pct")
            .first()
        )
        latest_coverage_pct = (
            round(latest_cov_run.coverage_pct, 1) if latest_cov_run else None
        )

        avg_e2e_raw = all_qs.filter(
            suite__in=[cls.Suite.PLAYWRIGHT_E2E, cls.Suite.PROD_SMOKE],
            duration_seconds__gt=0,
        ).aggregate(avg=Avg("duration_seconds"))["avg"]
        avg_e2e_duration_s = round(avg_e2e_raw, 1) if avg_e2e_raw is not None else None

        # Consecutive green streak from newest runs
        green_streak = 0
        for status in all_qs.values_list("status", flat=True)[:100]:
            if status == cls.Status.PASSED:
                green_streak += 1
            else:
                break

        latest_nightly = all_qs.filter(suite=cls.Suite.PROD_SMOKE).first()

        strip_source = list(all_qs.prefetch_related("failures")[:limit])
        # Oldest -> newest for timeline strip (up to 30 pills)
        strip_runs = list(reversed(strip_source))
        # Detailed table truncated to 15 most recent runs for compact mobile viewing
        recent_runs = strip_source[:15]

        # Last 7 calendar days daily-averaged coverage trend
        today_utc = timezone.now().date()
        cov_start = timezone.now() - timedelta(days=7)
        cov_by_day: dict = {}
        for row in all_qs.filter(
            coverage_pct__isnull=False,
            ran_at__gte=cov_start,
        ).only("coverage_pct", "ran_at"):
            day = row.ran_at.date()
            cov_by_day.setdefault(day, []).append(float(row.coverage_pct))

        coverage_daily = []
        has_any_cov = bool(cov_by_day)
        if has_any_cov:
            for offset in range(6, -1, -1):
                day = today_utc - timedelta(days=offset)
                vals = cov_by_day.get(day, [])
                avg_val = round(sum(vals) / len(vals), 1) if vals else None
                coverage_daily.append(
                    {
                        "date": day.isoformat(),
                        "label": day.strftime("%b %d"),
                        "value": avg_val,
                        "pct": round(max(0.0, min(100.0, avg_val))) if avg_val is not None else 0,
                        "runs": len(vals),
                    }
                )

        cutoff_90d = timezone.now() - timedelta(days=90)
        top_failures = list(
            TestCaseFailure.objects.filter(run__ran_at__gte=cutoff_90d)
            .values("test_name", "category")
            .annotate(occurrences=Count("id"), avg_duration=Avg("duration_seconds"))
            .order_by("-occurrences", "test_name")[:8]
        )

        return {
            "total_runs": total_runs,
            "pass_rate_pct": pass_rate_pct,
            "latest_coverage_pct": latest_coverage_pct,
            "avg_e2e_duration_s": avg_e2e_duration_s,
            "green_streak": green_streak,
            "latest_nightly": latest_nightly,
            "recent_runs": recent_runs,
            "strip_runs": strip_runs,
            "coverage_daily": coverage_daily,
            "top_failures": [
                {
                    "test_name": row["test_name"],
                    "category": row["category"] or "Failure",
                    "occurrences": row["occurrences"],
                    "avg_duration": round(row["avg_duration"] or 0.0, 2),
                }
                for row in top_failures
            ],
        }


class TestCaseFailure(models.Model):
    """Per-test failure record (name, duration, and short category only — no raw tracebacks)."""

    __test__ = False

    run = models.ForeignKey(
        TestRun,
        on_delete=models.CASCADE,
        related_name="failures",
    )
    test_name = models.CharField(max_length=240, db_index=True)
    duration_seconds = models.FloatField(default=0.0)
    category = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["-duration_seconds", "test_name"]
        verbose_name = "Test case failure"
        verbose_name_plural = "Test case failures"

    def __str__(self):
        return f"{self.test_name} ({self.category or 'Failure'})"

    @classmethod
    def prune_old(cls, days: int = 90) -> int:
        """Delete detailed per-case failure rows older than N days while keeping TestRun aggregates."""
        cutoff = timezone.now() - timedelta(days=max(1, days))
        deleted, _ = cls.objects.filter(run__ran_at__lt=cutoff).delete()
        return deleted
