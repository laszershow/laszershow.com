"""S3 and CloudFront CDN configuration for static files in production."""
import os

AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("S3_USER_ACCESS_KEY")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY") or os.environ.get("S3_USER_SECRET")
AWS_STORAGE_BUCKET_NAME = os.environ.get("S3_STORAGE_BUCKET")
AWS_S3_REGION_NAME = os.environ.get("S3_REGION", "us-west-2")
AWS_S3_CUSTOM_DOMAIN = os.environ.get("CDN_DOMAIN")  # e.g., dc1wty5ummk5g.cloudfront.net
AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": "max-age=86400",
}
AWS_QUERYSTRING_AUTH = False
# Modern S3 buckets using CloudFront OAC disable ACLs (Object Ownership = Bucket owner enforced).
# Override via S3_DEFAULT_ACL="public-read" only if your bucket explicitly requires object ACLs.
AWS_DEFAULT_ACL = os.environ.get("S3_DEFAULT_ACL") or None

STATIC_LOCATION = "static"
STATIC_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/{STATIC_LOCATION}/"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "storages.backends.s3.S3StaticStorage",
        "OPTIONS": {
            "location": STATIC_LOCATION,
        },
    },
}
