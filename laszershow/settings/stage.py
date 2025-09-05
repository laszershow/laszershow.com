# laszershow/settings/stage.py
import os
from .base import *  # noqa

# Environment indicator for AWS Secrets Manager
os.environ['DJANGO_ENVIRONMENT'] = 'stage'

DEBUG = False

ALLOWED_HOSTS = [
    'stage.laszershow.com',
    os.environ.get('ALLOWED_HOST', ''),
]

# Security settings - less strict than prod but still secure
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 3600  # 1 hour
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Database - Use PostgreSQL for stage
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5432'),
    }
}

# Static files - Import CDN configuration if available
try:
    from .cdn import *  # noqa
except ImportError:
    # If CDN configuration is not available, use local settings
    STATIC_URL = '/static/'
    STATIC_ROOT = BASE_DIR / 'staticfiles'
    
    MEDIA_URL = '/media/'
    MEDIA_ROOT = BASE_DIR / 'media'