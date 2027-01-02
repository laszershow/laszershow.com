"""Site-wide RSS 2.0 feed for published what's new updates."""
from django.contrib.syndication.views import Feed
from django.urls import reverse_lazy
from django.utils import timezone

from home.models import SiteUpdate


class SiteUpdatesRssFeed(Feed):
    """RSS 2.0 feed exposing the 25 most recent published SiteUpdate announcements."""

    title = "laszershow.com — what's new"
    link = reverse_lazy("home")
    description = "Latest laszer//focus posts, laszer//cade cabinets, laszer//lab projects, and site updates."

    def items(self):
        return SiteUpdate.objects.filter(
            is_published=True,
            published_at__lte=timezone.now(),
        )[:25]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.summary or item.title

    def item_link(self, item):
        return item.url or "/"

    def item_pubdate(self, item):
        return item.published_at

    def item_categories(self, item):
        return [item.get_category_display()]
