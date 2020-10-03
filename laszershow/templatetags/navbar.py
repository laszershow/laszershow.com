from django import template
from laszershow.urls import urlpatterns

register = template.Library()

@register.simple_tag
def nav_links():
	nav_links = [('lszrshw', '/' ), ('prjcts', '/projects'), ('q@_blg','/qa_blog')]
	return nav_links

@register.filter
def href_str(link):
	return_str = f""
	return return_str