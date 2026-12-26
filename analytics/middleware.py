"""Zero-PII pageview counting middleware."""
import logging

from django.conf import settings

from analytics.buffer import maybe_trigger_async_flush, record_buffered_pageview
from analytics.models import ActiveVisitorBucket, DailyMetric

logger = logging.getLogger(__name__)

IGNORED_PATH_PREFIXES = (
    "/admin/",
    "/analytics/",
    "/health/",
    "/static/",
    "/media/",
)

IGNORED_EXACT_PATHS = {
    "/ads.txt",
    "/favicon.ico",
    "/robots.txt",
    "/sitemap.xml",
}

BOT_USER_AGENT_TOKENS = (
    "bot",
    "crawler",
    "spider",
    "slurp",
    "curl/",
    "wget/",
    "python-requests",
    "headlesschrome",
    "lighthouse",
    "uptimerobot",
    "pingdom",
    "monitoring",
)


def is_bot_request(request) -> bool:
    """Heuristically detect automated crawlers without storing the User-Agent."""
    ua = (request.META.get("HTTP_USER_AGENT") or "").lower()
    if not ua:
        return False
    return any(token in ua for token in BOT_USER_AGENT_TOKENS)


def should_count_pageview(request, response) -> bool:
    """Return True if this request represents a public HTML pageview worth counting."""
    if request.method != "GET" or response.status_code != 200:
        return False

    path = request.path or "/"
    if path in IGNORED_EXACT_PATHS or path.startswith(IGNORED_PATH_PREFIXES):
        return False

    content_type = response.get("Content-Type", "").lower()
    if "text/html" not in content_type:
        return False

    if is_bot_request(request):
        return False

    return True


class PageViewMiddleware:
    """Increment aggregate daily pageview counts without storing any PII."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if should_count_pageview(request, response):
            try:
                if getattr(settings, "ANALYTICS_BUFFER_ENABLED", False):
                    record_buffered_pageview(request)
                    maybe_trigger_async_flush()
                else:
                    DailyMetric.record(DailyMetric.EventType.PAGEVIEW, request.path)
                    ActiveVisitorBucket.record_visit(request)
            except Exception:
                logger.warning("Failed to record pageview metric for %s", request.path, exc_info=True)
        return response
