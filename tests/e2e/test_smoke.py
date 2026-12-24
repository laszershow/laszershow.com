"""Playwright end-to-end smoke tests across desktop and mobile viewports."""
import re

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import assert_no_js_errors

DESKTOP_VIEWPORT = {"width": 1280, "height": 800}
MOBILE_VIEWPORT = {"width": 390, "height": 844}

PLAYABLE_CABINETS = [
    ("cipher-shift", "#cipher-shift-app"),
    ("cipher-score", "#cipher-score-app"),
    ("bug-zapper", "#bug-zapper-canvas"),
    ("signal-lock", "#signal-lock-app"),
    ("packet-rush", "#packet-rush-app"),
]

STATIC_ROUTES = [
    "/focus/",
    "/metrics/",
    "/about/",
    "/privacy/",
    "/terms/",
]


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_home_page_featured_game_and_ajax_feed_pagination(tracked_page, e2e_base_url):
    tracked_page.set_viewport_size(DESKTOP_VIEWPORT)
    resp = tracked_page.goto(f"{e2e_base_url}/", wait_until="networkidle")
    assert resp is not None and resp.status == 200

    expect(tracked_page.locator("#cipher-shift-app")).to_be_visible()
    feed_items = tracked_page.locator("#feed-list .feed-item")
    initial_count = feed_items.count()
    assert initial_count > 0

    load_more = tracked_page.locator("#feed-load-more")
    if load_more.count() > 0:
        load_more.click()
        tracked_page.wait_for_function(
            "prev => document.querySelectorAll('#feed-list .feed-item').length > prev",
            arg=initial_count,
        )
        assert feed_items.count() > initial_count

    assert_no_js_errors(tracked_page, "home desktop")


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_mobile_navbar_toggle_opens_and_closes(tracked_page, e2e_base_url):
    tracked_page.set_viewport_size(MOBILE_VIEWPORT)
    resp = tracked_page.goto(f"{e2e_base_url}/", wait_until="networkidle")
    assert resp is not None and resp.status == 200

    toggler = tracked_page.locator(".navbar-toggler")
    menu = tracked_page.locator("#navbarSupportedContent")
    expect(toggler).to_be_visible()
    expect(toggler).to_have_attribute("aria-expanded", "false")

    toggler.click()
    expect(toggler).to_have_attribute("aria-expanded", "true")
    expect(menu).to_have_class(re.compile(r"\bis-open\b"))

    toggler.click()
    expect(toggler).to_have_attribute("aria-expanded", "false")

    assert_no_js_errors(tracked_page, "mobile navbar")


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_arcade_lobby_cabinets_and_cipher_score_guess(tracked_page, e2e_base_url):
    tracked_page.set_viewport_size(DESKTOP_VIEWPORT)
    resp = tracked_page.goto(f"{e2e_base_url}/laszercade/", wait_until="networkidle")
    assert resp is not None and resp.status == 200
    expect(tracked_page.locator(".arcade-cabinet")).not_to_have_count(0)

    for slug, root_selector in PLAYABLE_CABINETS:
        cab_resp = tracked_page.goto(f"{e2e_base_url}/laszercade/{slug}/", wait_until="networkidle")
        assert cab_resp is not None and cab_resp.status == 200, f"{slug} returned {cab_resp}"
        expect(tracked_page.locator(root_selector)).to_be_visible()

    # Submit a valid 5-letter word in Cipher Score and confirm tries decrement
    tracked_page.goto(f"{e2e_base_url}/laszercade/cipher-score/", wait_until="networkidle")
    expect(tracked_page.locator("#cs-tries-left")).to_have_text("5 / 5")
    tracked_page.fill("#cs-input", "CRANE")
    tracked_page.click("#cs-submit-btn")
    expect(tracked_page.locator("#cs-tries-left")).to_have_text("4 / 5")

    # Leaderboard panel should finish loading cleanly without console errors
    expect(tracked_page.locator("#arcade-leaderboard")).to_be_visible()
    assert_no_js_errors(tracked_page, "arcade cabinets")


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_lab_tech_filter_and_screenshot_lightbox(tracked_page, e2e_base_url):
    tracked_page.set_viewport_size(DESKTOP_VIEWPORT)
    resp = tracked_page.goto(f"{e2e_base_url}/lab/", wait_until="networkidle")
    assert resp is not None and resp.status == 200

    # Click a stack filter pill and confirm URL query updates
    django_pill = tracked_page.locator('.tech-filter-bar a[href*="tech=django"]').first
    expect(django_pill).to_be_visible()
    django_pill.click()
    tracked_page.wait_for_load_state("networkidle")
    assert "tech=django" in tracked_page.url

    # Open laszercade lab detail and test screenshot lightbox modal
    detail_resp = tracked_page.goto(f"{e2e_base_url}/lab/laszercade/", wait_until="networkidle")
    assert detail_resp is not None and detail_resp.status == 200
    trigger = tracked_page.locator(".screenshot-trigger").first
    expect(trigger).to_be_visible()
    trigger.click()

    lightbox = tracked_page.locator("#screenshot-lightbox")
    expect(lightbox).to_have_attribute("open", "")
    tracked_page.click("#lightbox-close")
    expect(lightbox).not_to_have_attribute("open", "")

    assert_no_js_errors(tracked_page, "lab filter and lightbox")


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("viewport", [DESKTOP_VIEWPORT, MOBILE_VIEWPORT], ids=["desktop", "mobile"])
def test_public_pages_load_cleanly_without_console_errors(tracked_page, e2e_base_url, viewport):
    tracked_page.set_viewport_size(viewport)
    for route in STATIC_ROUTES:
        resp = tracked_page.goto(f"{e2e_base_url}{route}", wait_until="networkidle")
        assert resp is not None and resp.status == 200, f"{route} returned {resp}"
    assert_no_js_errors(tracked_page, f"public pages {viewport['width']}px")
