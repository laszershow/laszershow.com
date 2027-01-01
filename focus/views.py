"""Views for the laszer//focus app and moderated post comments."""
import json
import logging
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Prefetch, Q
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from focus.markdown_utils import estimate_reading_time, render_markdown
from focus.models import BlogComment, FocusCategory, FocusEntry

logger = logging.getLogger(__name__)

FOCUS_PAGE_SIZE = 8
COMMENT_RATE_LIMIT = 5
COMMENT_RATE_WINDOW = 300  # 5 minutes
COMMENT_MAX_LENGTH = 1500


def _build_focus_query_string(*, category: str = "", tag: str = "", q: str = "", page: int = 1) -> str:
    params = {}
    if category:
        params["category"] = category
    if tag:
        params["tag"] = tag
    if q:
        params["q"] = q
    if page and int(page) > 1:
        params["page"] = int(page)
    encoded = urlencode(params)
    return f"?{encoded}" if encoded else ""


def focus_index(request):
    """Render the laszer//focus index with optional category, tag, keyword search, and pagination."""
    active_category = request.GET.get("category", "").strip()
    active_tag = request.GET.get("tag", "").strip()
    search_query = request.GET.get("q", "").strip()[:100]
    now = timezone.now()

    entries_qs = (
        FocusEntry.objects.published()
        .select_related("category")
        .prefetch_related("tags")
    )

    if active_category:
        entries_qs = entries_qs.filter(category__slug=active_category)
    if active_tag:
        entries_qs = entries_qs.filter(tags__slug=active_tag).distinct()
    if search_query:
        entries_qs = entries_qs.filter(
            Q(title__icontains=search_query)
            | Q(summary__icontains=search_query)
            | Q(body__icontains=search_query)
        )

    paginator = Paginator(entries_qs, FOCUS_PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    prev_page_qs = (
        _build_focus_query_string(
            category=active_category,
            tag=active_tag,
            q=search_query,
            page=page_obj.previous_page_number(),
        )
        if page_obj.has_previous()
        else ""
    )
    next_page_qs = (
        _build_focus_query_string(
            category=active_category,
            tag=active_tag,
            q=search_query,
            page=page_obj.next_page_number(),
        )
        if page_obj.has_next()
        else ""
    )

    categories = (
        FocusCategory.objects.filter(
            focusentry__is_published=True,
            focusentry__published_at__lte=now,
        )
        .distinct()
        .order_by("title")
    )

    logger.info(
        "laszer//focus page accessed (category=%s, tag=%s, q=%s, page=%s)",
        active_category or "all",
        active_tag or "all",
        search_query or "none",
        page_obj.number,
    )
    return render(
        request,
        "focus/focus.html",
        {
            "entries": page_obj,
            "page_obj": page_obj,
            "prev_page_qs": prev_page_qs,
            "next_page_qs": next_page_qs,
            "categories": categories,
            "active_category": active_category,
            "active_tag": active_tag,
            "search_query": search_query,
        },
    )


def view_focus_entry(request, slug):
    """Render a single published laszer//focus entry (or staff preview for scheduled/draft posts)."""
    visible_replies = BlogComment.objects.filter(
        is_approved=True,
        is_deleted=False,
    ).select_related("author")

    base_qs = FocusEntry.objects.select_related("category").prefetch_related("tags")
    if request.user.is_staff:
        entry = get_object_or_404(base_qs, slug=slug)
    else:
        entry = get_object_or_404(base_qs.published(), slug=slug)

    published_qs = FocusEntry.objects.published()
    prev_entry = (
        published_qs.filter(
            Q(published_at__lt=entry.published_at)
            | Q(published_at=entry.published_at, pk__lt=entry.pk)
        )
        .order_by("-published_at", "-pk")
        .first()
    )
    next_entry = (
        published_qs.filter(
            Q(published_at__gt=entry.published_at)
            | Q(published_at=entry.published_at, pk__gt=entry.pk)
        )
        .order_by("published_at", "pk")
        .first()
    )

    top_comments = list(
        BlogComment.objects.filter(
            entry=entry,
            parent__isnull=True,
            is_approved=True,
            is_deleted=False,
        )
        .select_related("author")
        .prefetch_related(Prefetch("replies", queryset=visible_replies, to_attr="visible_replies"))
    )
    comment_count = sum(1 + len(c.visible_replies) for c in top_comments)

    logger.info("Viewing focus entry: %s", entry.title)
    return render(
        request,
        "focus/focus_entry.html",
        {
            "entry": entry,
            "prev_entry": prev_entry,
            "next_entry": next_entry,
            "comments": top_comments,
            "comment_count": comment_count,
            "is_preview": entry.status_label != "Live",
        },
    )


@login_required
@require_POST
def create_comment(request, slug):
    """Create a plain-text comment or 1-level reply on a published laszer//focus post."""
    entry = get_object_or_404(FocusEntry.objects.published(), slug=slug)

    rate_key = f"focus_comment_rate:{request.user.pk}"
    recent = cache.get(rate_key, 0)
    if recent >= COMMENT_RATE_LIMIT:
        return HttpResponse(
            "Too many comments posted recently. Please wait a few minutes and try again.",
            status=429,
            content_type="text/plain",
        )

    body = (request.POST.get("body") or "").strip()
    if len(body) < 2:
        messages.error(request, "Comment must be at least 2 characters.")
        return redirect(f"{entry.get_absolute_url()}#discussion")
    if len(body) > COMMENT_MAX_LENGTH:
        messages.error(request, f"Comment cannot exceed {COMMENT_MAX_LENGTH} characters.")
        return redirect(f"{entry.get_absolute_url()}#discussion")

    parent = None
    raw_parent_id = (request.POST.get("parent_id") or "").strip()
    if raw_parent_id.isdigit():
        candidate = BlogComment.objects.filter(
            pk=int(raw_parent_id),
            entry=entry,
            is_approved=True,
            is_deleted=False,
        ).first()
        if candidate:
            # Enforce 1-level threading by attaching replies to the root comment
            parent = candidate.parent if candidate.parent_id else candidate

    BlogComment.objects.create(
        entry=entry,
        author=request.user,
        parent=parent,
        body=body,
        is_approved=True,
    )
    cache.set(rate_key, recent + 1, timeout=COMMENT_RATE_WINDOW)
    messages.success(request, "Comment posted.")
    return redirect(f"{entry.get_absolute_url()}#discussion")


@login_required
@require_POST
def delete_comment(request, comment_id):
    """Soft-delete a comment owned by the current user (or by staff)."""
    comment = get_object_or_404(
        BlogComment.objects.select_related("entry"),
        pk=comment_id,
    )
    if comment.author_id != request.user.pk and not request.user.is_staff:
        return HttpResponseForbidden("You can only delete your own comments.")

    comment.is_deleted = True
    comment.save(update_fields=["is_deleted", "updated_at"])
    messages.info(request, "Comment deleted.")
    return redirect(f"{comment.entry.get_absolute_url()}#discussion")


@require_POST
def preview_markdown(request):
    """Staff-only live Markdown preview endpoint for the Django Admin studio."""
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({"error": "staff access required"}, status=403)

    if request.content_type and "application/json" in request.content_type:
        try:
            payload = json.loads((request.body or b"{}").decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            payload = {}
        raw_body = str(payload.get("body", "")) if isinstance(payload, dict) else ""
    else:
        raw_body = request.POST.get("body", "")

    word_count = len(raw_body.split()) if raw_body.strip() else 0
    return JsonResponse(
        {
            "html": render_markdown(raw_body),
            "word_count": word_count,
            "reading_time_minutes": estimate_reading_time(raw_body) if word_count else 0,
        }
    )
