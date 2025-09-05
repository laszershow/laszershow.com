import os

"""
S3 and CloudFront settings for static files.
Import this in your environment-specific settings files.
"""
   
# AWS S3 Configuration
S3_USER_ACCESS_KEY = os.environ.get('S3_USER_ACCESS_KEY')  # Use environment variables in prod
S3_USER_SECRET = os.environ.get('S3_USER_SECRET')  # Use environment variables in prod
S3_STORAGE_BUCKET = os.environ.get('S3_STORAGE_BUCKET')
CDN_DOMAIN = os.environ.get('CDN_DOMAIN')  # e.g., d1234abcd.cloudfront.net
S3_OBJECT_PARAMETERS = {
    'CacheControl': 'max-age=86400',  # 1 day cache
}
S3_STATIC_LOCATION = 'static'
S3_DEFAULT_ACL = 'public-read'
S3_REGION = os.environ.get('S3_REGION', 'us-west-2')
   
# Static files configuration
STATICFILES_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
STATIC_URL = f'https://{CDN_DOMAIN}/{S3_STATIC_LOCATION}/'
   
# Optional: Media files configuration if you have user-uploaded content
DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
MEDIA_URL = f'https://{CDN_DOMAIN}/media/'