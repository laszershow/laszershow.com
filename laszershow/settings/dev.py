# laszershow/settings/dev.py
import os
from pathlib import Path
from dotenv import load_dotenv
from .base import *  # noqa

# Load environment variables from .env.dev file for local dev
env_path = Path(BASE_DIR) / '.env.dev'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    print(f"Loaded environment variables from {env_path}")
else:
    print(f"Warning: {env_path} not found. Set up .env.dev with 'python -m invoke setup-dev-env'")

# SECURITY WARNING: don't run with debug turned on in prod!
DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Override secret key for dev
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-dev-key-for-local-dev-only')

# Database - Use SQLite for dev
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Static files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Turn off security features in dev
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False