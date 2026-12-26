"""Security middleware for Django Admin subdomain routing and login brute-force throttling."""
import hashlib
import logging

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, HttpResponseNotFound

logger = logging.getLogger(__name__)


def _request_hostname(request) -> str:
    """Return the normalized lowercase hostname (without port) for a request."""
    return request.get_host().split(":", 1)[0].strip().lower()


class AdminSubdomainMiddleware:
    """
    Route Django Admin exclusively to ADMIN_SUBDOMAIN_HOST when configured.

    - Requests to ADMIN_SUBDOMAIN_HOST (e.g. admin.laszershow.com) use
      `laszershow.admin_urls` so Django Admin is served at `/`.
    - Requests to any other host (e.g. laszershow.com) receive 404 on
      `ADMIN_URL_PATH` so the admin panel is never exposed on the main domain.
    - When ADMIN_SUBDOMAIN_HOST is blank (local dev / tests), this middleware is a no-op.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        admin_host = getattr(settings, "ADMIN_SUBDOMAIN_HOST", "").strip().lower()
        if not admin_host:
            return self.get_response(request)

        if _request_hostname(request) == admin_host:
            request.urlconf = "laszershow.admin_urls"
            return self.get_response(request)

        admin_prefix = getattr(settings, "ADMIN_URL_PATH", "admin/").strip("/")
        if admin_prefix and (
            request.path == f"/{admin_prefix}" or request.path.startswith(f"/{admin_prefix}/")
        ):
            return HttpResponseNotFound("Not found.")

        return self.get_response(request)


class AdminLoginThrottleMiddleware:
    """
    Cache-backed brute-force lockout for Django Admin login POST requests.

    Tracks consecutive failed login attempts per hashed client IP over a sliding
    lockout window (default: 5 attempts / 15 minutes). Resets immediately on a
    successful login redirect (302).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    @staticmethod
    def _client_key(request) -> str:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = forwarded.split(",", 1)[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "")
        digest = hashlib.sha256((ip or "unknown").encode("utf-8")).hexdigest()[:24]
        return f"admin_login_fail:{digest}"

    @staticmethod
    def _is_admin_login_post(request) -> bool:
        if request.method != "POST":
            return False
        admin_host = getattr(settings, "ADMIN_SUBDOMAIN_HOST", "").strip().lower()
        if admin_host and _request_hostname(request) == admin_host:
            return request.path == "/login/"
        admin_prefix = getattr(settings, "ADMIN_URL_PATH", "admin/").strip("/")
        login_path = f"/{admin_prefix}/login/"
        return request.path == login_path

    def __call__(self, request):
        if not self._is_admin_login_post(request):
            return self.get_response(request)

        max_attempts = int(getattr(settings, "ADMIN_LOGIN_MAX_ATTEMPTS", 5))
        lockout_seconds = int(getattr(settings, "ADMIN_LOGIN_LOCKOUT_SECONDS", 900))
        cache_key = self._client_key(request)

        attempts = cache.get(cache_key, 0)
        if attempts >= max_attempts:
            logger.warning("Throttled repeated failed admin login attempt (key=%s)", cache_key)
            resp = HttpResponse(
                "Too many failed login attempts. Please wait 15 minutes and try again.",
                status=429,
                content_type="text/plain",
            )
            resp["Retry-After"] = str(lockout_seconds)
            return resp

        response = self.get_response(request)

        if response.status_code in (301, 302):
            cache.delete(cache_key)
        elif response.status_code == 200:
            cache.set(cache_key, attempts + 1, timeout=lockout_seconds)

        return response


class PrivateNoStoreMiddleware:
    """Prevent shared proxies/CDNs from caching account or admin pages."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        admin_prefix = getattr(settings, "ADMIN_URL_PATH", "admin/").strip("/")
        is_private_path = request.path.startswith("/accounts/") or (
            admin_prefix and request.path.startswith(f"/{admin_prefix}/")
        )
        admin_host = getattr(settings, "ADMIN_SUBDOMAIN_HOST", "").strip().lower()
        if is_private_path or (admin_host and _request_hostname(request) == admin_host):
            response["Cache-Control"] = "private, no-store"
        return response
