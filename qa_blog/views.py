"""Views for the QA blog app."""
import logging
from django.shortcuts import get_object_or_404, render
from qa_blog.models import BlogEntry

logger = logging.getLogger(__name__)


def qa_blog(request):
    """Render the QA blog index page."""
    logger.info("QA Blog page accessed")
    return render(request, "qa_blog/qa_blog.html")


def view_blog_entry(request, slug):
    """Render a single QA blog entry by slug."""
    entry = get_object_or_404(BlogEntry, slug=slug)
    logger.info("Viewing blog entry: %s", entry.title)
    return render(request, "qa_blog/blog_entry.html", {"entry": entry})
