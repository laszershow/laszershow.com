"""Root URL configuration for laszershow.com."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from laszershow.admin import configure_admin_site
from laszershow.views import ads_txt, health_check

configure_admin_site()

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("home.urls")),
    path("analytics/", include("analytics.urls")),
    path("laszercade/", include("arcade.urls")),
    path("projects/", include("projects.urls")),
    path("focus/", include("focus.urls")),
    path("health/", health_check, name="health_check"),
    path("ads.txt", ads_txt, name="ads_txt"),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
