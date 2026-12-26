"""Custom Django template context processors for laszershow.com."""
from django.conf import settings


def _clean_slot_id(raw_value: str) -> str:
    """Return a valid numeric AdSense slot ID, or empty string for unset/placeholder values."""
    cleaned = str(raw_value or "").strip()
    return cleaned if cleaned.isdigit() else ""


def adsense_config(request) -> dict:
    """Expose optional, env-driven Google AdSense config (dormant unless configured)."""
    client_id = getattr(settings, "ADSENSE_CLIENT_ID", "").strip()
    allow_in_debug = getattr(settings, "ADSENSE_ENABLE_IN_DEBUG", False)
    enabled = bool(client_id) and (not settings.DEBUG or allow_in_debug)

    return {
        "adsense": {
            "enabled": enabled,
            "client_id": client_id,
            "slots": {
                "home": _clean_slot_id(getattr(settings, "ADSENSE_SLOT_HOME", "")),
                "blog": _clean_slot_id(getattr(settings, "ADSENSE_SLOT_BLOG", "")),
                "projects": _clean_slot_id(getattr(settings, "ADSENSE_SLOT_PROJECTS", "")),
                "arcade": _clean_slot_id(getattr(settings, "ADSENSE_SLOT_ARCADE", "")),
            },
        }
    }


def _clean_https_url(raw_value: str) -> str:
    """Return a validated https:// URL string, or empty string for unset/invalid values."""
    cleaned = str(raw_value or "").strip()
    return cleaned if cleaned.startswith("https://") and len(cleaned) > 10 else ""


def supporter_config(request) -> dict:
    """Expose optional, zero-write supporter/sponsor URLs (dormant unless configured)."""
    sponsor_url = _clean_https_url(getattr(settings, "SPONSOR_URL", ""))
    kofi_url = _clean_https_url(getattr(settings, "KOFI_URL", ""))
    return {
        "supporter": {
            "enabled": bool(sponsor_url or kofi_url),
            "sponsor_url": sponsor_url,
            "kofi_url": kofi_url,
        }
    }
