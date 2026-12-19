"""Views for the projects showcase app."""
import logging
from django.shortcuts import render

logger = logging.getLogger(__name__)


def projects(request):
    """Render the projects page."""
    logger.info("Projects page accessed")
    return render(request, "projects/projects.html")
