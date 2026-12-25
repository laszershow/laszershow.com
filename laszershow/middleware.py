"""Security middleware for Django Admin login brute-force throttling."""
import hashlib
import logging

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

logger = logging.getLogger(__name__)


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
