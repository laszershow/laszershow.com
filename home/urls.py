"""URL routes for the home app."""
from django.urls import path
from home import views

urlpatterns = [
    path("", views.home, name="home"),
    path("feed/", views.feed_items, name="home_feed_items"),
    path("about/", views.about, name="about"),
    path("about/assets/", views.brand_assets, name="brand_assets"),
    path("privacy/", views.privacy, name="privacy"),
    path("terms/", views.terms, name="terms"),
]
