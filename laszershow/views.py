"""Project-level utility views."""
import logging
from django.http import JsonResponse

logger = logging.getLogger(__name__)


def health_check(request):
    """Return a JSON health status response for container healthchecks."""
    logger.info("Health check performed")
    return JsonResponse({"status": "healthy"})
