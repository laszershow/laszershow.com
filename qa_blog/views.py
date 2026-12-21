"""Views for the QA blog app."""
import logging
from django.shortcuts import get_object_or_404, render
from qa_blog.models import BlogCategory, BlogEntry

logger = logging.getLogger(__name__)


def qa_blog(request):
    """Render the QA blog index with optional category or tag filtering."""
    active_category = request.GET.get("category", "").strip()
    active_tag = request.GET.get("tag", "").strip()

    entries = (
        BlogEntry.objects.filter(is_published=True)
        .select_related("category")
        .prefetch_related("tags")
    )

    if active_category:
        entries = entries.filter(category__slug=active_category)
    if active_tag:
        entries = entries.filter(tags__slug=active_tag).distinct()

    categories = (
        BlogCategory.objects.filter(blogentry__is_published=True)
        .distinct()
        .order_by("title")
    )

    logger.info(
        "QA Blog page accessed (category=%s, tag=%s)",
        active_category or "all",
        active_tag or "all",
    )
    return render(
        request,
        "qa_blog/qa_blog.html",
        {
            "entries": entries,
            "categories": categories,
            "active_category": active_category,
            "active_tag": active_tag,
        },
    )


def view_blog_entry(request, slug):
    """Render a single published QA blog entry by slug."""
    entry = get_object_or_404(
        BlogEntry.objects.select_related("category").prefetch_related("tags"),
        slug=slug,
        is_published=True,
    )
    logger.info("Viewing blog entry: %s", entry.title)
    return render(request, "qa_blog/blog_entry.html", {"entry": entry})
