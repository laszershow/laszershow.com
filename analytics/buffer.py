"""Cache-backed buffering for zero-PII pageview and DAU/MAU/YAU writes.

In production (`ANALYTICS_BUFFER_ENABLED=true` with shared Redis cache),
PageViewMiddleware increments per-(day, path) counters and visitor hash sets in
cache instead of hitting PostgreSQL on every GET. A distributed lock flushes
buffered counters in a single atomic transaction every
`ANALYTICS_FLUSH_INTERVAL_SECONDS` (or on demand via `manage.py flush_analytics`).
"""
from datetime import date
import logging
import threading

from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from analytics.models import ActiveVisitorBucket, DailyMetric

logger = logging.getLogger(__name__)

PV_INDEX_KEY = "analytics:buf:pv_keys"
VISITOR_BUF_KEY = "analytics:buf:visitors"
AUTO_FLUSH_LOCK_KEY = "analytics:buf:auto_flush_lock"
BUFFER_TTL_SECONDS = 3600


def _pv_counter_key(day_iso: str, target: str) -> str:
    return f"analytics:buf:pv:{day_iso}:{target}"


def record_buffered_pageview(request, *, event_date=None) -> None:
    """
    Buffer a pageview increment and period-salted visitor hashes in cache (zero DB writes).
    """
    day = event_date or timezone.localdate()
    day_iso = day.isoformat()
    target = DailyMetric.normalize_target(request.path)

    # 1. Atomic pageview counter increment
    counter_key = _pv_counter_key(day_iso, target)
    if not cache.add(counter_key, 1, timeout=BUFFER_TTL_SECONDS):
        try:
            cache.incr(counter_key)
        except ValueError:
            cache.set(counter_key, 1, timeout=BUFFER_TTL_SECONDS)

    pv_keys = cache.get(PV_INDEX_KEY) or set()
    entry_tuple = (day_iso, target)
    if entry_tuple not in pv_keys:
        pv_keys = set(pv_keys)
        pv_keys.add(entry_tuple)
        cache.set(PV_INDEX_KEY, pv_keys, timeout=BUFFER_TTL_SECONDS)

    # 2. Deduplicated period-salted visitor hashes (daily, monthly, yearly)
    fingerprint = ActiveVisitorBucket._extract_client_fingerprint(request)
    if fingerprint and fingerprint != "|":
        periods = (
            (ActiveVisitorBucket.PeriodType.DAILY, day_iso),
            (ActiveVisitorBucket.PeriodType.MONTHLY, day.strftime("%Y-%m")),
            (ActiveVisitorBucket.PeriodType.YEARLY, day.strftime("%Y")),
        )
        visitors = cache.get(VISITOR_BUF_KEY) or set()
        new_items = {
            (ptype, pkey, ActiveVisitorBucket._hash_for_period(fingerprint, ptype, pkey))
            for ptype, pkey in periods
        }
        if not new_items.issubset(visitors):
            merged = set(visitors) | new_items
            cache.set(VISITOR_BUF_KEY, merged, timeout=BUFFER_TTL_SECONDS)


def maybe_trigger_async_flush() -> None:
    """Spawn a non-blocking background flush when the flush interval lock expires."""
    interval = int(getattr(settings, "ANALYTICS_FLUSH_INTERVAL_SECONDS", 60))
    if interval <= 0:
        return
    if cache.add(AUTO_FLUSH_LOCK_KEY, 1, timeout=interval):
        thread = threading.Thread(target=flush_pageview_buffer, daemon=True)
        thread.start()


def flush_pageview_buffer() -> dict:
    """Drain buffered pageview counters and visitor hashes into PostgreSQL in a batch."""
    pv_keys = cache.get(PV_INDEX_KEY) or set()
    cache.delete(PV_INDEX_KEY)

    flushed_pageviews = 0
    for day_iso, target in pv_keys:
        counter_key = _pv_counter_key(day_iso, target)
        delta = cache.get(counter_key)
        if not delta:
            continue
        cache.delete(counter_key)
        delta = int(delta)
        if delta <= 0:
            continue

        day = date.fromisoformat(day_iso)
        updated = DailyMetric.objects.filter(
            date=day,
            event_type=DailyMetric.EventType.PAGEVIEW,
            target=target,
        ).update(count=F("count") + delta)
        if not updated:
            try:
                with transaction.atomic():
                    DailyMetric.objects.create(
                        date=day,
                        event_type=DailyMetric.EventType.PAGEVIEW,
                        target=target,
                        count=delta,
                    )
            except IntegrityError:
                DailyMetric.objects.filter(
                    date=day,
                    event_type=DailyMetric.EventType.PAGEVIEW,
                    target=target,
                ).update(count=F("count") + delta)
        flushed_pageviews += delta

    visitors = cache.get(VISITOR_BUF_KEY) or set()
    cache.delete(VISITOR_BUF_KEY)
    flushed_visitors = 0
    if visitors:
        rows = [
            ActiveVisitorBucket(period_type=ptype, period_key=pkey, visitor_hash=vhash)
            for ptype, pkey, vhash in visitors
        ]
        ActiveVisitorBucket.objects.bulk_create(rows, ignore_conflicts=True)
        flushed_visitors = len(rows)

    if flushed_pageviews or flushed_visitors:
        logger.info(
            "Flushed buffered analytics (pageviews=%d, visitor_buckets=%d)",
            flushed_pageviews,
            flushed_visitors,
        )
    return {"pageviews": flushed_pageviews, "visitors": flushed_visitors}
