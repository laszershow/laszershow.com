"""Root URL configuration for laszershow.com."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.generic.base import RedirectView
from accounts.views import profile_view
from analytics.views import metrics_page, qa_metrics_export, qa_metrics_page, record_test_run
from laszershow.admin import configure_admin_site
from laszershow.sitemaps import SITEMAPS
from laszershow.views import ads_txt, health_check, robots_txt

configure_admin_site()

urlpatterns = [
    path(settings.ADMIN_URL_PATH, admin.site.urls),
    path("", include("home.urls")),
    path("accounts/", include("accounts.urls")),
    path("u/<str:username>/", profile_view, name="user_profile"),
    path("analytics/", include("analytics.urls")),
    path("laszercade/", include("arcade.urls")),
    path("lab/", include("projects.urls")),
    path("projects/", RedirectView.as_view(pattern_name="lab", permanent=True)),
    path("projects/<slug:slug>/", RedirectView.as_view(pattern_name="lab_detail", permanent=True)),
    path("focus/", include("focus.urls")),
    path("metrics/", metrics_page, name="metrics"),
    path("metrics/qa/", qa_metrics_page, name="qa_metrics"),
    path("metrics/qa/export/", qa_metrics_export, name="qa_metrics_export"),
    path("api/test-runs/", record_test_run, name="api_record_test_run"),
    path("health/", health_check, name="health_check"),
    path("ads.txt", ads_txt, name="ads_txt"),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="django.contrib.sitemaps.views.sitemap"),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
