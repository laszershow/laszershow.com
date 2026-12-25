"""Dedicated URLconf served on the admin subdomain (e.g. admin.laszershow.com)."""
from django.contrib import admin
from django.urls import path

from laszershow.admin import configure_admin_site
from laszershow.views import health_check

configure_admin_site()

urlpatterns = [
    path("health/", health_check, name="health_check"),
    path("", admin.site.urls),
]
