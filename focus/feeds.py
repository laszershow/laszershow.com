"""RSS 2.0 feed for published laszer//focus articles."""
from django.contrib.syndication.views import Feed
from django.urls import reverse_lazy

from focus.models import FocusEntry


class FocusRssFeed(Feed):
    """RSS 2.0 feed exposing the 20 most recent published laszer//focus posts."""

    title = "laszer//focus — laszershow.com"
    link = reverse_lazy("focus")
    description = "Deep dives on QA, test automation, browser game design, and lean web engineering."

    def items(self):
        return FocusEntry.objects.published().select_related("category")[:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.excerpt

    def item_pubdate(self, item):
        return item.published_at

    def item_updateddate(self, item):
        return item.updated_at

    def item_categories(self, item):
        return [item.category.title] if item.category_id else []
