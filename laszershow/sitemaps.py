"""Dynamic XML sitemaps for public pages, games, focus posts, and projects."""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from arcade.models import ArcadeGame
from focus.models import FocusEntry
from projects.models import Project


class StaticViewSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return ["home", "arcade", "focus", "lab", "metrics", "qa_metrics", "about", "brand_assets", "privacy", "terms"]

    def location(self, item):
        return reverse(item)


class ArcadeGameSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return ArcadeGame.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


class FocusEntrySitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return FocusEntry.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


class ProjectSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return Project.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


SITEMAPS = {
    "static": StaticViewSitemap,
    "arcade": ArcadeGameSitemap,
    "focus": FocusEntrySitemap,
    "lab": ProjectSitemap,
}
