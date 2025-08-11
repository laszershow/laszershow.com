from django import template
from laszershow.urls import urlpatterns

register = template.Library()

@register.simple_tag
def nav_links():
    nav_links = [
        {'name': 'home', 'url': '/'},
        {'name': 'projects', 'url': '/projects/'},
        {'name': 'qa_blog', 'url': '/qa_blog/'},
    ]
    return nav_links

@register.filter
def href_str(link):
    return_str = f"<a href='{link['url']}'>{link['name']}</a>"
    return return_str