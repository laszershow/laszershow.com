"""Root URL configuration for laszershow.com."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from laszershow.views import health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("home.urls")),
    path("projects/", include("projects.urls")),
    path("qa_blog/", include("qa_blog.urls")),
    path("health/", health_check, name="health_check"),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
