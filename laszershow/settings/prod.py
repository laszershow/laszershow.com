"""Production Django settings for laszershow.com."""
import os
from django.core.exceptions import ImproperlyConfigured
from .base import *  # noqa: F401, F403

IS_DOCKER_BUILD = os.environ.get("IS_DOCKER_BUILD", "false").lower() == "true"

DEBUG = False

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if IS_DOCKER_BUILD:
        # Placeholder only during Docker image build (collectstatic); never used at runtime
        SECRET_KEY = "docker-build-placeholder-secret-key"
    else:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY environment variable must be set in production.")

# Dedicated Django Admin subdomain (blocks /admin/ on main domain)
ADMIN_SUBDOMAIN_HOST = os.environ.get("ADMIN_SUBDOMAIN_HOST", "admin.laszershow.com").strip().lower()

# Allowed hosts (production domains + optional comma-separated ALLOWED_HOSTS env var)
_extra_hosts = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]
ALLOWED_HOSTS = [
    "laszershow.com",
    "www.laszershow.com",
    "admin.laszershow.com",
    "localhost",
    "127.0.0.1",
    *_extra_hosts,
]
if ADMIN_SUBDOMAIN_HOST and ADMIN_SUBDOMAIN_HOST not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(ADMIN_SUBDOMAIN_HOST)

CSRF_TRUSTED_ORIGINS = [
    "https://laszershow.com",
    "https://www.laszershow.com",
    "https://admin.laszershow.com",
]
if ADMIN_SUBDOMAIN_HOST and f"https://{ADMIN_SUBDOMAIN_HOST}" not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(f"https://{ADMIN_SUBDOMAIN_HOST}")

CORS_ALLOWED_ORIGINS = [
    "https://laszershow.com",
    "https://www.laszershow.com",
]

# Security (Caddy terminates TLS and forwards X-Forwarded-Proto: https)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = os.environ.get("SECURE_SSL_REDIRECT", "true").lower() == "true"
SECURE_REDIRECT_EXEMPT = [r"^health/$"]
SESSION_COOKIE_SECURE = SECURE_SSL_REDIRECT
CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Database: PostgreSQL in production (in-memory SQLite only during Docker build)
if IS_DOCKER_BUILD:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
else:
    _db_options = {}
    _db_sslmode = os.environ.get("DB_SSLMODE", "").strip()
    if _db_sslmode:
        _db_options["sslmode"] = _db_sslmode

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "laszershow"),
            "USER": os.environ.get("DB_USER", "laszershow"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "db"),
            "PORT": os.environ.get("DB_PORT", "5432"),
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
            "OPTIONS": _db_options,
        }
    }

# Shared Redis cache in production (shares rate-limiters, hot reads, & analytics buffer across workers)
REDIS_URL = os.environ.get("REDIS_URL", "").strip()
if not IS_DOCKER_BUILD and REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
            "KEY_PREFIX": "laszershow",
        }
    }

HOT_READ_CACHE_TTL = int(os.environ.get("HOT_READ_CACHE_TTL", "30"))
ANALYTICS_BUFFER_ENABLED = os.environ.get("ANALYTICS_BUFFER_ENABLED", "true").lower() == "true"

# Static files: AWS S3 + CloudFront CDN when configured at runtime
CDN_DOMAIN = os.environ.get("CDN_DOMAIN")
S3_STORAGE_BUCKET = os.environ.get("S3_STORAGE_BUCKET")

if not IS_DOCKER_BUILD and CDN_DOMAIN and S3_STORAGE_BUCKET:
    AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("S3_USER_ACCESS_KEY")
    AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY") or os.environ.get("S3_USER_SECRET")
    AWS_STORAGE_BUCKET_NAME = S3_STORAGE_BUCKET
    AWS_S3_REGION_NAME = os.environ.get("S3_REGION", "us-west-2")
    AWS_S3_CUSTOM_DOMAIN = CDN_DOMAIN
    AWS_S3_OBJECT_PARAMETERS = {
        "CacheControl": "public, max-age=0, s-maxage=86400, must-revalidate"
    }
    AWS_QUERYSTRING_AUTH = False
    # CloudFront OAC buckets disable object ACLs; set S3_DEFAULT_ACL only if required
    AWS_DEFAULT_ACL = os.environ.get("S3_DEFAULT_ACL") or None

    STATIC_LOCATION = "static"
    STATIC_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/{STATIC_LOCATION}/"
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "laszershow.storage.VersionedS3StaticStorage",
            "OPTIONS": {"location": STATIC_LOCATION},
        },
    }

ADMINS = [
    ("Admin", os.environ.get("ADMIN_EMAIL", "admin@laszershow.com")),
]
