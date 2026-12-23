"""Views for the laszer//focus app."""
import logging
from django.shortcuts import get_object_or_404, render
from focus.models import FocusCategory, FocusEntry

logger = logging.getLogger(__name__)


def focus_index(request):
    """Render the laszer//focus index with optional category or tag filtering."""
    active_category = request.GET.get("category", "").strip()
    active_tag = request.GET.get("tag", "").strip()

    entries = (
        FocusEntry.objects.filter(is_published=True)
        .select_related("category")
        .prefetch_related("tags")
    )

    if active_category:
        entries = entries.filter(category__slug=active_category)
    if active_tag:
        entries = entries.filter(tags__slug=active_tag).distinct()

    categories = (
        FocusCategory.objects.filter(focusentry__is_published=True)
        .distinct()
        .order_by("title")
    )

    logger.info(
        "laszer//focus page accessed (category=%s, tag=%s)",
        active_category or "all",
        active_tag or "all",
    )
    return render(
        request,
        "focus/focus.html",
        {
            "entries": entries,
            "categories": categories,
            "active_category": active_category,
            "active_tag": active_tag,
        },
    )


def view_focus_entry(request, slug):
    """Render a single published laszer//focus entry by slug."""
    entry = get_object_or_404(
        FocusEntry.objects.select_related("category").prefetch_related("tags"),
        slug=slug,
        is_published=True,
    )
    logger.info("Viewing focus entry: %s", entry.title)
    return render(request, "focus/focus_entry.html", {"entry": entry})
