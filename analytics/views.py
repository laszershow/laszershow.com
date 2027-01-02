"""API endpoints for zero-PII events, summaries, and historical QA test telemetry."""
import hmac
import json
import re
from urllib.parse import urlparse

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import cache_control
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from analytics.middleware import is_bot_request
from analytics.models import DailyMetric, TestCaseFailure, TestRun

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


def _extract_bearer_token(request) -> str:
    auth_header = request.META.get("HTTP_AUTHORIZATION", "").strip()
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return ""


def _parse_non_negative_int(value, default: int = 0) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, parsed)


def _parse_optional_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


@csrf_exempt
@require_POST
def record_test_run(request):
    """Ingest a CI or nightly Playwright test run into laszer//pulse via Bearer token.

    Expected JSON payload:
        suite (`unit` | `playwright-e2e` | `prod-smoke`), status (`passed` | `failed`),
        total, passed, failed, skipped, duration_seconds, optional coverage_pct,
        commit_sha, branch, pr_number, workflow_url, ran_at (ISO-8601), and
        failures (`[{test_name, duration_seconds, category}]`).
    """
    expected_token = getattr(settings, "TEST_TELEMETRY_TOKEN", "")
    if not expected_token:
        return JsonResponse({"error": "telemetry ingestion not configured"}, status=503)

    provided_token = _extract_bearer_token(request)
    if not provided_token:
        return JsonResponse({"error": "missing bearer token"}, status=401)

    if not hmac.compare_digest(provided_token, expected_token):
        return JsonResponse({"error": "invalid bearer token"}, status=403)

    if len(request.body or b"") > 65_536:
        return JsonResponse({"error": "payload too large"}, status=400)

    try:
        payload = json.loads((request.body or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "invalid json"}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"error": "invalid payload"}, status=400)

    suite = str(payload.get("suite", "")).strip().lower()
    status = str(payload.get("status", "")).strip().lower()
    valid_suites = {choice for choice, _ in TestRun.Suite.choices}
    valid_statuses = {choice for choice, _ in TestRun.Status.choices}

    if suite not in valid_suites:
        return JsonResponse({"error": "invalid suite"}, status=400)
    if status not in valid_statuses:
        return JsonResponse({"error": "invalid status"}, status=400)

    passed = _parse_non_negative_int(payload.get("passed"))
    failed = _parse_non_negative_int(payload.get("failed"))
    skipped = _parse_non_negative_int(payload.get("skipped"))
    total = _parse_non_negative_int(payload.get("total"), default=passed + failed + skipped)
    duration_seconds = max(0.0, _parse_optional_float(payload.get("duration_seconds")) or 0.0)
    coverage_pct = _parse_optional_float(payload.get("coverage_pct"))
    if coverage_pct is not None:
        coverage_pct = max(0.0, min(100.0, round(coverage_pct, 2)))

    pr_raw = payload.get("pr_number")
    pr_number = _parse_non_negative_int(pr_raw) if pr_raw not in (None, "") else None
    if pr_number == 0:
        pr_number = None

    workflow_url = str(payload.get("workflow_url", "")).strip()[:200]
    if workflow_url and not workflow_url.startswith(("https://", "http://")):
        workflow_url = ""

    ran_at_raw = payload.get("ran_at")
    ran_at = parse_datetime(str(ran_at_raw)) if ran_at_raw else None

    create_kwargs = {
        "suite": suite,
        "status": status,
        "commit_sha": str(payload.get("commit_sha", "")).strip()[:40],
        "branch": str(payload.get("branch", "")).strip()[:120],
        "pr_number": pr_number,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "total": total,
        "duration_seconds": round(duration_seconds, 2),
        "coverage_pct": coverage_pct,
        "workflow_url": workflow_url,
    }
    if ran_at is not None:
        create_kwargs["ran_at"] = ran_at

    run = TestRun.objects.create(**create_kwargs)

    raw_failures = payload.get("failures") or []
    if isinstance(raw_failures, list) and raw_failures:
        failure_rows = []
        for item in raw_failures[:50]:
            if not isinstance(item, dict):
                continue
            test_name = str(item.get("test_name", "")).strip()[:240]
            if not test_name:
                continue
            failure_rows.append(
                TestCaseFailure(
                    run=run,
                    test_name=test_name,
                    duration_seconds=round(max(0.0, _parse_optional_float(item.get("duration_seconds")) or 0.0), 3),
                    category=str(item.get("category", "")).strip()[:80],
                )
            )
        if failure_rows:
            TestCaseFailure.objects.bulk_create(failure_rows)

    TestCaseFailure.prune_old(days=90)
    return JsonResponse({"id": run.pk, "recorded": True}, status=201)


@require_GET
def qa_metrics_page(request):
    """Render the public historical QA test automation dashboard."""
    summary_data = TestRun.get_public_dashboard_summary(limit=30)
    return render(
        request,
        "analytics/qa_metrics.html",
        {
            "qa": summary_data,
            "coverage_chart": summary_data["coverage_daily"],
            "meta_description": "Live historical CI unit, coverage, and nightly Playwright E2E smoke test telemetry for laszershow.com.",
        },
    )


@require_GET
def qa_metrics_export(request):
    """Expose recent public QA TestRun records (zero PII) for local dev sync."""
    raw_limit = request.GET.get("limit", "30")
    try:
        limit = max(1, min(50, int(raw_limit)))
    except (TypeError, ValueError):
        limit = 30

    runs_qs = TestRun.objects.prefetch_related("failures").order_by("-ran_at", "-id")[:limit]
    runs_payload = []
    for run in runs_qs:
        runs_payload.append(
            {
                "suite": run.suite,
                "status": run.status,
                "commit_sha": run.commit_sha,
                "branch": run.branch,
                "pr_number": run.pr_number,
                "passed": run.passed,
                "failed": run.failed,
                "skipped": run.skipped,
                "total": run.total,
                "duration_seconds": run.duration_seconds,
                "coverage_pct": run.coverage_pct,
                "workflow_url": run.workflow_url,
                "ran_at": run.ran_at.isoformat(),
                "failures": [
                    {
                        "test_name": f.test_name,
                        "duration_seconds": f.duration_seconds,
                        "category": f.category,
                    }
                    for f in run.failures.all()
                ],
            }
        )

    response = JsonResponse({"runs": runs_payload, "count": len(runs_payload)})
    response["Cache-Control"] = "public, max-age=60, s-maxage=120"
    return response
