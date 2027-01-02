"""Static file storage backends with automatic deploy-version cache-busting.

Uses `?v=<STATIC_ASSET_VERSION>` query-string versioning instead of hashed
filenames so S3/CloudFront URLs stay stable across container rollbacks and
static paths referenced in CSS/JS never break between deploys.
"""
from django.conf import settings
from django.contrib.staticfiles.storage import StaticFilesStorage


def append_asset_version(url: str) -> str:
    """Append `?v=<STATIC_ASSET_VERSION>` to a static URL when configured."""
    version = getattr(settings, "STATIC_ASSET_VERSION", "").strip()
    if not version:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}v={version}"


class VersionedStaticFilesStorage(StaticFilesStorage):
    """Local/default static storage that appends STATIC_ASSET_VERSION when set."""

    def url(self, name):
        return append_asset_version(super().url(name))


try:
    from storages.backends.s3 import S3StaticStorage
except ImportError:  # pragma: no cover - django-storages is installed in prod/dev
    S3StaticStorage = None

if S3StaticStorage is not None:

    class VersionedS3StaticStorage(S3StaticStorage):
        """S3/CloudFront static storage that appends STATIC_ASSET_VERSION when set."""

        def url(self, name, parameters=None, expire=None, http_method=None):
            return append_asset_version(
                super().url(name, parameters=parameters, expire=expire, http_method=http_method)
            )
