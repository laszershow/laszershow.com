"""API endpoints for recording generic zero-PII events and polling aggregate summaries."""
import json
import re
from urllib.parse import urlparse

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_control
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from analytics.middleware import is_bot_request
from analytics.models import DailyMetric

ALLOWED_CLIENT_EVENTS = {
    DailyMetric.EventType.GAME_START,
    DailyMetric.EventType.GAME_OVER,
    DailyMetric.EventType.FEED_LOAD_MORE,
    DailyMetric.EventType.OUTBOUND_CLICK,
}

TARGET_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._:/-]{0,79}$")


def _is_same_host_origin(request) -> bool:
    """Reject cross-site event spam when Origin or Referer is supplied."""
    host = request.get_host().split(":", 1)[0].lower()
    for header in ("HTTP_ORIGIN", "HTTP_REFERER"):
        value = request.META.get(header)
        if value:
            parsed_host = (urlparse(value).hostname or "").lower()
            if parsed_host and parsed_host != host:
                return False
    return True


@csrf_exempt
@require_POST
def record_event(request):
    """Record a single allowlisted generic interaction counter (no cookies or PII)."""
    if is_bot_request(request):
        return JsonResponse({"recorded": False}, status=202)

    if not _is_same_host_origin(request):
        return JsonResponse({"error": "invalid origin"}, status=403)

    if len(request.body or b"") > 512:
        return JsonResponse({"error": "payload too large"}, status=400)

    try:
        payload = json.loads((request.body or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "invalid json"}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "invalid payload"}, status=400)

    event_type = str(payload.get("event_type", "")).strip().lower()
    target = str(payload.get("target", "")).strip().lower()

    if event_type not in ALLOWED_CLIENT_EVENTS:
        return JsonResponse({"error": "unsupported event_type"}, status=400)

    if not TARGET_PATTERN.match(target):
        return JsonResponse({"error": "invalid target"}, status=400)

    DailyMetric.record(event_type, target)
    return JsonResponse({"recorded": True}, status=202)


@require_GET
@cache_control(public=True, max_age=60)
def summary(request):
    """Return aggregate zero-PII site metrics for polling on project pages."""
    raw_days = request.GET.get("days", "30")
    try:
        days = max(1, min(365, int(raw_days)))
    except ValueError:
        days = 30

    return JsonResponse(DailyMetric.get_public_summary(days=days))


@require_GET
def metrics_page(request):
    """Render the public zero-PII metrics dashboard page."""
    stats = DailyMetric.get_public_summary(days=30)
    max_daily_pv = max((row["views"] for row in stats["daily_pageviews"]), default=0)
    daily_chart = [
        {
            **row,
            "pct": round((row["views"] / max_daily_pv) * 100) if max_daily_pv > 0 else 0,
        }
        for row in stats["daily_pageviews"]
    ]
    max_game_starts = max((row["starts"] for row in stats["games_breakdown"]), default=0)
    games_chart = [
        {
            **row,
            "share_pct": round((row["starts"] / max_game_starts) * 100) if max_game_starts > 0 else 0,
        }
        for row in stats["games_breakdown"]
    ]
    return render(
        request,
        "analytics/metrics.html",
        {
            "stats": stats,
            "daily_chart": daily_chart,
            "games_chart": games_chart,
            "meta_description": "Live zero-PII site metrics for laszershow.com — active visitors, visits, and arcade runs.",
        },
    )
