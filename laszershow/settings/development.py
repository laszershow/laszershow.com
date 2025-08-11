"""Development settings for laszershow project."""
from .base import *

# SECURITY WARNING: keep the secret key used in development secret!
SECRET_KEY = os.environ.get('LASZERSHOW_DJANGO_DEV_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']

SECURE_SSL_REDIRECT = False

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# CORS settings
CORS_ALLOW_ALL_ORIGINS = True