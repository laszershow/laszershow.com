"""Views for the home app (landing page, updates feed, and about page)."""
import hashlib
import logging
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from arcade.models import ArcadeGame
from home.forms import ContactForm
from home.models import ContactSubmission, SiteUpdate

logger = logging.getLogger(__name__)

FEED_PAGE_SIZE = 6
CONTACT_RATE_LIMIT = 3
CONTACT_RATE_WINDOW = 3600  # 1 hour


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


def _contact_rate_key(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",", 1)[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")
    digest = hashlib.sha256((ip or "unknown").encode("utf-8")).hexdigest()[:24]
    return f"home_contact_rate:{digest}"


def about(request):
    """Render the expanded /about/ page and handle spam-protected contact submissions."""
    if request.method == "POST":
        rate_key = _contact_rate_key(request)
        recent = cache.get(rate_key, 0)
        if recent >= CONTACT_RATE_LIMIT:
            form = ContactForm(request.POST)
            form.add_error(None, "Too many messages sent recently. Please try again later.")
            return render(request, "home/about.html", {"contact_form": form}, status=429)

        form = ContactForm(request.POST)
        if form.is_valid():
            # Silent honeypot trap: accept without storing or emailing
            if (form.cleaned_data.get("website") or "").strip():
                messages.success(request, "Thanks for reaching out — your note has been received.")
                return redirect(f"{reverse('about')}#contact")

            submission = ContactSubmission.objects.create(
                name=form.cleaned_data["name"],
                email=form.cleaned_data["email"],
                topic=form.cleaned_data["topic"],
                message=form.cleaned_data["message"],
            )
            cache.set(rate_key, recent + 1, timeout=CONTACT_RATE_WINDOW)

            # Best-effort email notification to contact@laszershow.com (DB is source of truth)
            try:
                send_mail(
                    subject=f"[laszershow.com] {submission.get_topic_display()} from {submission.name}",
                    message=(
                        f"From: {submission.name} ({submission.email or 'no email provided'})\n"
                        f"Topic: {submission.get_topic_display()}\n\n"
                        f"{submission.message}\n"
                    ),
                    from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@laszershow.com"),
                    recipient_list=["contact@laszershow.com"],
                    fail_silently=True,
                )
            except Exception:
                logger.exception("Failed to send contact notification email for submission #%s", submission.pk)

            logger.info("Contact submission #%s recorded (topic=%s)", submission.pk, submission.topic)
            messages.success(request, "Thanks for reaching out — your note has been received.")
            return redirect(f"{reverse('about')}#contact")

        return render(request, "home/about.html", {"contact_form": form}, status=400)

    logger.info("About page accessed")
    initial = {}
    if request.user.is_authenticated:
        initial = {"name": request.user.username, "email": request.user.email}
    return render(request, "home/about.html", {"contact_form": ContactForm(initial=initial)})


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
