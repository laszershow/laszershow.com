"""Project-level utility views (healthcheck, ads.txt, and robots.txt)."""
import logging
from django.conf import settings
from django.db import DatabaseError, connection
from django.http import HttpResponse, JsonResponse

logger = logging.getLogger(__name__)


def health_check(request):
    """Return 200 when Django and PostgreSQL/SQLite respond, or 503 on DB error."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        logger.exception("Health check failed: database unreachable")
        return JsonResponse({"status": "unhealthy", "database": "error"}, status=503)

    logger.info("Health check performed")
    return JsonResponse({"status": "healthy", "database": "ok"})


def ads_txt(request):
    """Serve /ads.txt for Google AdSense verification when publisher ID is configured."""
    publisher_id = getattr(settings, "ADSENSE_PUBLISHER_ID", "").strip()
    if not publisher_id:
        client_id = getattr(settings, "ADSENSE_CLIENT_ID", "").strip()
        if client_id:
            publisher_id = client_id.removeprefix("ca-")

    if not publisher_id:
        return HttpResponse("ads.txt is not configured.\n", status=404, content_type="text/plain")

    body = f"google.com, {publisher_id}, DIRECT, f08c47fec0942fa0\n"
    response = HttpResponse(body, content_type="text/plain")
    response["Cache-Control"] = "public, max-age=3600"
    return response


def robots_txt(request):
    """Serve /robots.txt referencing the dynamic XML sitemap."""
    admin_prefix = getattr(settings, "ADMIN_URL_PATH", "admin/").strip("/")
    lines = [
        "User-agent: *",
        f"Disallow: /{admin_prefix}/",
        "Disallow: /analytics/event/",
        "Sitemap: https://laszershow.com/sitemap.xml",
        "",
    ]
    response = HttpResponse("\n".join(lines), content_type="text/plain")
    response["Cache-Control"] = "public, max-age=3600"
    return response
