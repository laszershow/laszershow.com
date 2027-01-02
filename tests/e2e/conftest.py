"""Pytest fixtures for Playwright headless browser E2E smoke and WCAG a11y tests."""
import os

# Playwright's sync API drives an internal asyncio loop; allow pytest-django's
# live_server fixture to execute DB setup in the same process.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def e2e_base_url(request):
    """Return E2E_BASE_URL if set (for post-deploy checks), else Django's live_server URL."""
    override = os.environ.get("E2E_BASE_URL", "").strip().rstrip("/")
    if override:
        return override
    live_server = request.getfixturevalue("live_server")
    return live_server.url.rstrip("/")


@pytest.fixture
def tracked_page(page):
    """Wrap Playwright's page fixture to capture uncaught JS errors and console errors."""
    page_errors = []
    console_errors = []

    page.on("pageerror", lambda exc: page_errors.append(str(exc)))

    def _on_console(msg):
        if msg.type != "error":
            return
        text = msg.text or ""
        # Ignore transient third-party font/icon CDN errors if offline
        if "fonts.googleapis.com" in text or "mirrors.creativecommons.org" in text:
            return
        console_errors.append(text)

    page.on("console", _on_console)
    page._e2e_page_errors = page_errors
    page._e2e_console_errors = console_errors
    return page


def assert_no_js_errors(page, context_label: str = ""):
    """Fail the test if any uncaught pageerror or app console error was recorded."""
    prefix = f"[{context_label}] " if context_label else ""
    assert not page._e2e_page_errors, f"{prefix}Uncaught page errors: {page._e2e_page_errors}"
    assert not page._e2e_console_errors, f"{prefix}Console errors: {page._e2e_console_errors}"
