"""Template tags for site navigation."""
from django import template

register = template.Library()

NAV_ITEMS = [
    {"name": "base", "url": "/"},
    {"name": "laszer//cade", "url": "/laszercade/"},
    {"name": "laszer//focus", "url": "/focus/"},
    {"name": "laszer//lab", "url": "/projects/"},
    {"name": "metrics", "url": "/metrics/"},
    {"name": "readme", "url": "/about/"},
]


@register.simple_tag(takes_context=True)
def nav_links(context):
    """Return top-level navigation links with active state for the current path."""
    request = context.get("request")
    current_path = request.path if request else ""
    links = []
    for item in NAV_ITEMS:
        url = item["url"]
        is_active = current_path == url or (url != "/" and current_path.startswith(url))
        links.append({**item, "active": is_active})
    return links
