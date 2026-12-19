"""Template tags for site navigation."""
from django import template

register = template.Library()


@register.simple_tag
def nav_links():
    """Return top-level navigation links for the site navbar."""
    return [
        {"name": "home", "url": "/"},
        {"name": "about", "url": "/about/"},
        {"name": "projects", "url": "/projects/"},
        {"name": "qa_blog", "url": "/qa_blog/"},
    ]
