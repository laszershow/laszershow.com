"""Staging settings for laszershow project."""
from .base import *

# SECURITY WARNING: keep the secret key used in staging secret!
SECRET_KEY = os.environ.get('LASZERSHOW_DJANGO_DEV_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

ALLOWED_HOSTS = ['localhost', '0.0.0.0', '127.0.0.1']

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# CORS settings
CORS_ALLOW_ALL_ORIGINS = True