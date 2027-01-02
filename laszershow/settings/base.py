"""Base Django settings for laszershow.com."""
import os
from pathlib import Path

import django

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
DEBUG = False
ALLOWED_HOSTS = []

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.sitemaps",
    "django.contrib.staticfiles",
    # Third-party apps
    "corsheaders",
    "taggit",
    # Project apps
    "laszershow",
    "home",
    "accounts",
    "analytics",
    "arcade",
    "projects",
    "focus",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "laszershow.middleware.AdminSubdomainMiddleware",
    "laszershow.middleware.AdminLoginThrottleMiddleware",
    "laszershow.middleware.PrivateNoStoreMiddleware",
    "analytics.middleware.PageViewMiddleware",
]

ROOT_URLCONF = "laszershow.urls"
WSGI_APPLICATION = "laszershow.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "laszershow" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.static",
                "laszershow.context_processors.adsense_config",
                "laszershow.context_processors.supporter_config",
            ],
        },
    },
]

# Default database (overridden in prod.py; dev.py optionally uses Postgres if DB_NAME is set)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static & media files (prod.py switches staticfiles to S3 + CloudFront when configured)
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").exists() else []
STATIC_ASSET_VERSION = os.environ.get("STATIC_ASSET_VERSION", "").strip()
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "laszershow.storage.VersionedStaticFilesStorage"},
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "mediafiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Match Django 6.0+ default (https) on Django 5.x local environments without emitting warnings.
if django.VERSION < (6, 0):
    FORMS_URLFIELD_ASSUME_HTTPS = True

# Optional Google AdSense configuration (dormant until ADSENSE_CLIENT_ID is set)
ADSENSE_CLIENT_ID = os.environ.get("ADSENSE_CLIENT_ID", "").strip()
ADSENSE_PUBLISHER_ID = os.environ.get("ADSENSE_PUBLISHER_ID", "").strip()
ADSENSE_ENABLE_IN_DEBUG = os.environ.get("ADSENSE_ENABLE_IN_DEBUG", "false").lower() == "true"
ADSENSE_SLOT_BASE = os.environ.get("ADSENSE_SLOT_BASE", "").strip()
ADSENSE_SLOT_CADE = os.environ.get("ADSENSE_SLOT_CADE", "").strip()
ADSENSE_SLOT_FOCUS = os.environ.get("ADSENSE_SLOT_FOCUS", "").strip()
ADSENSE_SLOT_LAB = os.environ.get("ADSENSE_SLOT_LAB", "").strip()

# Optional zero-write supporter / sponsor links (dormant until set to an https:// URL)
SPONSOR_URL = os.environ.get("SPONSOR_URL", "").strip()
KOFI_URL = os.environ.get("KOFI_URL", "").strip()

# Bearer token authenticating CI/nightly QA telemetry POSTs to /api/test-runs/
TEST_TELEMETRY_TOKEN = os.environ.get("TEST_TELEMETRY_TOKEN", "").strip()

# Hardened Django Admin path, optional dedicated subdomain, & login brute-force lockout.
# When ADMIN_SUBDOMAIN_HOST is set (production), AdminSubdomainMiddleware serves admin at `/`
# on that subdomain and returns 404 for ADMIN_URL_PATH on the main domain.
_raw_admin_path = os.environ.get("ADMIN_URL_PATH", "admin/").strip().strip("/")
ADMIN_URL_PATH = f"{_raw_admin_path}/" if _raw_admin_path else "admin/"
ADMIN_SUBDOMAIN_HOST = os.environ.get("ADMIN_SUBDOMAIN_HOST", "").strip().lower()
ADMIN_LOGIN_MAX_ATTEMPTS = int(os.environ.get("ADMIN_LOGIN_MAX_ATTEMPTS", "5"))
ADMIN_LOGIN_LOCKOUT_SECONDS = int(os.environ.get("ADMIN_LOGIN_LOCKOUT_SECONDS", "900"))

# Short-TTL read cache (0 = off in local dev/tests; overridden to 30s in prod.py)
HOT_READ_CACHE_TTL = int(os.environ.get("HOT_READ_CACHE_TTL", "0"))

# Cache-buffered PageViewMiddleware writes (off in dev/tests; enabled in prod.py)
ANALYTICS_BUFFER_ENABLED = os.environ.get("ANALYTICS_BUFFER_ENABLED", "false").lower() == "true"
ANALYTICS_FLUSH_INTERVAL_SECONDS = int(os.environ.get("ANALYTICS_FLUSH_INTERVAL_SECONDS", "60"))

# Transactional SMTP email (e.g., Resend free tier smtp.resend.com:587; console fallback when unset)
EMAIL_HOST = os.environ.get("EMAIL_HOST", "").strip()
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "true").lower() == "true"
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "").strip()
DEFAULT_FROM_EMAIL = (
    os.environ.get("DEFAULT_FROM_EMAIL", "").strip()
    or "laszershow.com <noreply@laszershow.com>"
)
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_TIMEOUT = 10
EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
    if EMAIL_HOST
    else "django.core.mail.backends.console.EmailBackend"
)

LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

# Container-friendly 12-factor logging to stdout/stderr
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "laszershow": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
