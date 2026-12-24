"""Project-level Django Admin site branding and live overview dashboard."""
from datetime import timedelta

from django.contrib import admin
from django.db.models import Sum
from django.utils import timezone


def configure_admin_site():
    """Apply laszershow.com branding and attach live overview metrics to the admin index."""
    admin.site.site_header = "laszershow.com // admin"
    admin.site.site_title = "laszershow.com admin"
    admin.site.index_title = "site control panel"
    admin.site.index_template = "admin/custom_index.html"

    if getattr(admin.site.index, "_laszershow_wrapped", False):
        return

    original_index = admin.site.index

    def index_with_overview(request, extra_context=None):
        from analytics.models import DailyMetric
        from arcade.models import ArcadeGame, ArcadeScore
        from focus.models import FocusEntry
        from home.models import SiteUpdate

        cutoff = timezone.localdate() - timedelta(days=29)
        featured = (
            ArcadeGame.objects.filter(is_published=True, is_featured=True)
            .order_by("display_order", "id")
            .values_list("title", flat=True)
            .first()
        )
        recent_views = (
            DailyMetric.objects.filter(
                event_type=DailyMetric.EventType.PAGEVIEW,
                date__gte=cutoff,
            ).aggregate(total=Sum("count"))["total"]
            or 0
        )

        context = dict(extra_context or {})
        context["admin_overview"] = {
            "focus_published": FocusEntry.objects.filter(is_published=True).count(),
            "focus_drafts": FocusEntry.objects.filter(is_published=False).count(),
            "featured_game": featured or "none",
            "total_scores": ArcadeScore.objects.count(),
            "site_updates": SiteUpdate.objects.filter(is_published=True).count(),
            "recent_pageviews": recent_views,
        }
        return original_index(request, extra_context=context)

    index_with_overview._laszershow_wrapped = True
    admin.site.index = index_with_overview
