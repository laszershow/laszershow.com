"""Local development settings for the laszershow project."""
import os
from dotenv import load_dotenv
from .base import *  # noqa: F401, F403

# Load local .env file if present (never required to run dev/tests)
env_path = BASE_DIR / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-dev-key-for-local-development-only",
)

# Use PostgreSQL locally if DB_NAME is configured (e.g., via Docker Compose),
# otherwise fall back to SQLite for zero-config local dev and unit tests.
if os.environ.get("DB_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME"),
            "USER": os.environ.get("DB_USER", "laszershow"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# Disable HTTPS-only security settings in local dev
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Never send real emails from local dev
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
