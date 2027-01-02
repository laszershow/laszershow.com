"""Dedicated URLconf served on the admin subdomain (e.g. admin.laszershow.com)."""
from django.contrib import admin
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import path

from focus.views import preview_markdown
from laszershow.admin import configure_admin_site
from laszershow.views import health_check

configure_admin_site()


def admin_favicon(request):
    """Redirect /favicon.ico on the admin subdomain to the static neon favicon."""
    return redirect(static("laszershow/assets/favicon.svg"))


urlpatterns = [
    path("health/", health_check, name="health_check"),
    path("favicon.ico", admin_favicon, name="admin_favicon"),
    path("focus/admin-preview/", preview_markdown, name="focus_markdown_preview"),
    path("", admin.site.urls),
]
