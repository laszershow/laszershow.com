"""Custom Django template context processors for laszershow.com."""
from django.conf import settings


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
                "home": getattr(settings, "ADSENSE_SLOT_HOME", "").strip(),
                "blog": getattr(settings, "ADSENSE_SLOT_BLOG", "").strip(),
                "projects": getattr(settings, "ADSENSE_SLOT_PROJECTS", "").strip(),
                "arcade": getattr(settings, "ADSENSE_SLOT_ARCADE", "").strip(),
            },
        }
    }
