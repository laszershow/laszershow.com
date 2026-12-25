"""Views for the home app (landing page, updates feed, and about page)."""
import logging
from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from arcade.models import ArcadeGame
from home.models import SiteUpdate

logger = logging.getLogger(__name__)

FEED_PAGE_SIZE = 6


def _build_page_url(base_url: str, page: int) -> str:
    """Build a paginated feed URL."""
    if page and int(page) > 1:
        return f"{base_url}?{urlencode({'page': int(page)})}"
    return base_url


def _get_feed_context(request) -> dict:
    """Query and paginate published SiteUpdate entries for the home feed."""
    updates_qs = SiteUpdate.objects.filter(
        is_published=True,
        published_at__lte=timezone.now(),
    )

    paginator = Paginator(updates_qs, FEED_PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    home_url = reverse("home")
    api_url = reverse("home_feed_items")

    next_page_url = ""
    next_feed_api_url = ""
    if page_obj.has_next():
        next_page = page_obj.next_page_number()
        next_page_url = _build_page_url(home_url, next_page) + "#whats-new"
        next_feed_api_url = _build_page_url(api_url, next_page)

    prev_page_url = ""
    if page_obj.has_previous():
        prev_page = page_obj.previous_page_number()
        prev_page_url = _build_page_url(home_url, prev_page) + "#whats-new"

    remaining_count = max(0, paginator.count - page_obj.end_index()) if paginator.count else 0

    return {
        "feed_page": page_obj,
        "feed_total_count": paginator.count,
        "feed_remaining_count": remaining_count,
        "next_page_url": next_page_url,
        "prev_page_url": prev_page_url,
        "next_feed_api_url": next_feed_api_url,
    }


def _get_featured_game():
    """Return the currently featured playable laszer//cade game for the home page."""
    return (
        ArcadeGame.objects.filter(is_published=True, is_featured=True)
        .exclude(cabinet_template="")
        .exclude(status=ArcadeGame.Status.COMING_SOON)
        .order_by("display_order", "id")
        .first()
    )


def home(request):
    """Render the site landing page with the featured arcade game and updates feed."""
    context = _get_feed_context(request)
    context["featured_game"] = _get_featured_game()
    logger.info("Home page accessed (page=%s)", context["feed_page"].number)
    return render(request, "home/home.html", context)


def feed_items(request):
    """Return a JSON payload with the rendered HTML fragment for the requested feed page."""
    context = _get_feed_context(request)
    page_obj = context["feed_page"]
    html = render_to_string(
        "home/partials/feed_items.html",
        {"updates": page_obj},
        request=request,
    )
    logger.info("Feed page fragment fetched (page=%s)", page_obj.number)
    return JsonResponse(
        {
            "html": html,
            "page": page_obj.number,
            "total_pages": page_obj.paginator.num_pages,
            "total_count": context["feed_total_count"],
            "shown_count": page_obj.end_index() if context["feed_total_count"] else 0,
            "remaining_count": context["feed_remaining_count"],
            "has_next": page_obj.has_next(),
            "next_page": page_obj.next_page_number() if page_obj.has_next() else None,
            "next_page_url": context["next_page_url"],
            "next_api_url": context["next_feed_api_url"],
        }
    )


def about(request):
    """Render the dedicated about page."""
    logger.info("About page accessed")
    return render(request, "home/about.html")


BRAND_ASSETS = [
    {
        "slug": "mark-neon",
        "title": "primary neon mascot mark",
        "filename": "laszershow-mark-neon.svg",
        "static_path": "laszershow/assets/brand/laszershow-mark-neon.svg",
        "png_filename": "laszershow-mark-neon.png",
        "png_static_path": "laszershow/assets/brand/laszershow-mark-neon.png",
        "format": "svg",
        "dimensions": "512 × 512",
        "surface": "dark",
        "description": "Full-color primary emblem pairing the laszershow.com mascot with the neon prism ring. Best for dark backgrounds, avatars, and email signatures (PNG included).",
    },
    {
        "slug": "monogram-slashes",
        "title": "double-slash monogram",
        "filename": "laszershow-monogram-slashes.svg",
        "static_path": "laszershow/assets/brand/laszershow-monogram-slashes.svg",
        "format": "svg",
        "dimensions": "512 × 512",
        "surface": "dark",
        "description": "Compact geometric // badge echoing laszer//cade, laszer//focus, and laszer//lab. Ideal for app icons, small badges, and social thumbnails.",
    },
    {
        "slug": "mark-mono-light",
        "title": "monochrome mark (light)",
        "filename": "laszershow-mark-mono-light.svg",
        "static_path": "laszershow/assets/brand/laszershow-mark-mono-light.svg",
        "format": "svg",
        "dimensions": "512 × 512",
        "surface": "dark",
        "description": "Single-color white mascot emblem for dark surfaces, slide decks, video overlays, and dark-mode documentation.",
    },
    {
        "slug": "mark-mono-dark",
        "title": "monochrome mark (dark)",
        "filename": "laszershow-mark-mono-dark.svg",
        "static_path": "laszershow/assets/brand/laszershow-mark-mono-dark.svg",
        "format": "svg",
        "dimensions": "512 × 512",
        "surface": "light",
        "description": "Single-color dark obsidian mascot emblem for light backgrounds, printouts, stickers, and light-mode docs.",
    },
    {
        "slug": "wordmark-dark",
        "title": "horizontal wordmark (dark)",
        "filename": "laszershow-wordmark-dark.svg",
        "static_path": "laszershow/assets/brand/laszershow-wordmark-dark.svg",
        "format": "svg",
        "dimensions": "960 × 240",
        "surface": "dark",
        "wide": True,
        "description": "Primary horizontal lockup with the neon mascot mark and laszer//show wordmark for dark headers, READMEs, and partner listings.",
    },
    {
        "slug": "wordmark-light",
        "title": "horizontal wordmark (light)",
        "filename": "laszershow-wordmark-light.svg",
        "static_path": "laszershow/assets/brand/laszershow-wordmark-light.svg",
        "format": "svg",
        "dimensions": "960 × 240",
        "surface": "light",
        "wide": True,
        "description": "High-contrast horizontal lockup tailored for light backgrounds, press mentions, and light-mode READMEs.",
    },
    {
        "slug": "signature-banner",
        "title": "email signature banner",
        "filename": "laszershow-signature-banner.svg",
        "static_path": "laszershow/assets/brand/laszershow-signature-banner.svg",
        "png_filename": "laszershow-signature-banner.png",
        "png_static_path": "laszershow/assets/brand/laszershow-signature-banner.png",
        "format": "svg",
        "dimensions": "480 × 88",
        "surface": "light",
        "wide": True,
        "description": "Slim dark-pill horizontal wordmark banner designed for email signatures (displays cleanly at 240 × 44 on both light and dark mail clients; PNG included).",
    },
    {
        "slug": "social-card",
        "title": "social share card",
        "filename": "laszershow-social-card.svg",
        "static_path": "laszershow/assets/brand/laszershow-social-card.svg",
        "png_filename": "laszershow-social-card.png",
        "png_static_path": "laszershow/assets/brand/laszershow-social-card.png",
        "format": "svg",
        "dimensions": "1200 × 630",
        "surface": "dark",
        "wide": True,
        "description": "Standard 1200 × 630 Open Graph and link-preview card highlighting laszershow.com and its sub-brands (PNG included for social scrapers).",
    },
]

BRAND_PALETTE = [
    {"name": "laser pink", "hex": "#ff00cc", "css_class": "swatch-pink"},
    {"name": "arcade red", "hex": "#ff2a55", "css_class": "swatch-red"},
    {"name": "ember orange", "hex": "#ff8c00", "css_class": "swatch-orange"},
    {"name": "beam yellow", "hex": "#ffee00", "css_class": "swatch-yellow"},
    {"name": "electric cyan", "hex": "#00e5ff", "css_class": "swatch-cyan"},
    {"name": "neon lime", "hex": "#39ff14", "css_class": "swatch-lime"},
    {"name": "deep obsidian", "hex": "#080412", "css_class": "swatch-obsidian"},
]

BRAND_BUNDLE = {
    "filename": "laszershow-brand-assets.zip",
    "static_path": "laszershow/assets/brand/laszershow-brand-assets.zip",
}


def brand_assets(request):
    """Render the shareable brand assets and media kit subpage under readme."""
    logger.info("Brand assets page accessed")
    return render(
        request,
        "home/assets.html",
        {
            "brand_assets": BRAND_ASSETS,
            "brand_palette": BRAND_PALETTE,
            "brand_bundle": BRAND_BUNDLE,
        },
    )


def privacy(request):
    """Render the site privacy policy page."""
    logger.info("Privacy policy page accessed")
    return render(request, "home/privacy.html")


def terms(request):
    """Render the site terms of use page."""
    logger.info("Terms of use page accessed")
    return render(request, "home/terms.html")
