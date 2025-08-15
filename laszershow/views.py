from django.http import JsonResponse
from django.urls import path
import logging

logger = logging.getLogger(__name__)

def health_check(request):
    logger.info("Health check performed")
    return JsonResponse({"status": "healthy"})
