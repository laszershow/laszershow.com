"""Views for the home app."""
import logging
from django.shortcuts import render

logger = logging.getLogger(__name__)


def home(request):
    """Render the site landing page."""
    logger.info("Home page accessed")
    return render(request, "home/home.html")
