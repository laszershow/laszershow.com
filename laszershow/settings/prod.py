# laszershow/settings/prod.py
import os
from .base import *  # noqa

# Check for temporary database settings (used during collectstatic)
import os
if os.environ.get('TEMP_DB_SETTINGS'):
    with open(os.environ.get('TEMP_DB_SETTINGS')) as f:
        exec(f.read())

# Environment indicator for AWS Secrets Manager
os.environ['DJANGO_ENVIRONMENT'] = 'prod'

DEBUG = False

ALLOWED_HOSTS = [
    'laszershow.com',
    'www.laszershow.com',
    os.environ.get('ALLOWED_HOST', ''),
]

# Full security settings for prod
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Database - Use PostgreSQL for prod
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

# Static files - Import CDN configuration
try:
    from .cdn import *  # noqa
except ImportError:
    # If CDN configuration is not available, use local settings
    STATIC_URL = '/static/'
    STATIC_ROOT = BASE_DIR / 'staticfiles'
    
    MEDIA_URL = '/media/'
    MEDIA_ROOT = BASE_DIR / 'media'

# Additional prod-specific settings
ADMINS = [
    ('Admin', os.environ.get('ADMIN_EMAIL', 'admin@laszershow.com')),
]