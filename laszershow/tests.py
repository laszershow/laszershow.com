"""Tests for core project endpoints, admin branding, static SVGs, AdSense groundwork, and release utilities."""
from pathlib import Path
import xml.etree.ElementTree as ET
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from scripts.compute_next_version import (
    compute_next_version,
    is_valid_conventional_title,
)


class SeoEndpointsTests(TestCase):
    def test_robots_txt_returns_sitemap_and_disallows_admin(self):
        resp = self.client.get("/robots.txt")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "text/plain")
        self.assertContains(resp, "Disallow: /admin/")
        self.assertContains(resp, "Sitemap: https://laszershow.com/sitemap.xml")

    def test_sitemap_xml_lists_public_content(self):
        resp = self.client.get("/sitemap.xml")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("xml", resp["Content-Type"])
        self.assertContains(resp, "/laszercade/cipher-shift/")
        self.assertContains(resp, "/focus/the-currency-of-qa/")
        self.assertContains(resp, "/lab/laszershow-com/")

    def test_open_graph_and_meta_tags_render(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'name="description"')
        self.assertContains(resp, 'property="og:title"')
        self.assertContains(resp, 'rel="canonical"')
        self.assertContains(resp, 'property="og:image"')
        self.assertContains(resp, "laszershow-social-card.png")
        self.assertContains(resp, 'name="twitter:card" content="summary_large_image"')
        self.assertContains(resp, 'name="twitter:image"')

    def test_responsive_banner_picture_and_lightweight_svg(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'class="site-banner-link"')
        self.assertContains(resp, "main_banner.svg")
        self.assertContains(resp, "laszershow-mark-neon.svg")
        self.assertContains(resp, 'fetchpriority="high"')

    def test_banner_and_title_gradient_stops_match(self):
        base_dir = Path(__file__).resolve().parent / "static" / "laszershow"
        css = (base_dir / "site.css").read_text(encoding="utf-8")
        self.assertIn(
            "--gradient-banner-beam: linear-gradient(90deg, var(--color-pink) 0%, #ff2d55 35%, var(--color-yellow) 68%, var(--color-cyan) 100%);",
            css,
        )
        expected_stops = [
            ("0", "#ff00cc"),
            ("0.35", "#ff2d55"),
            ("0.68", "#ffff00"),
            ("1", "#00e5ff"),
        ]
        root = ET.parse(base_dir / "assets" / "main_banner.svg").getroot()
        grad = root.find(".//{http://www.w3.org/2000/svg}linearGradient[@id='prism']")
        self.assertIsNotNone(grad, "Missing #prism in main_banner.svg")
        stops = [
            (s.attrib["offset"], s.attrib["stop-color"].lower())
            for s in grad.findall("{http://www.w3.org/2000/svg}stop")
        ]
        self.assertEqual(stops, expected_stops, "Gradient mismatch in main_banner.svg")

    def test_sr_only_utility_class_defined_in_site_css(self):
        css_path = Path(__file__).resolve().parent / "static" / "laszershow" / "site.css"
        css = css_path.read_text(encoding="utf-8")
        self.assertIn(".sr-only {", css)
        self.assertIn("clip: rect(0, 0, 0, 0);", css)

    @override_settings(STATIC_ASSET_VERSION="abc123def456")
    def test_static_asset_version_appended_automatically(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "/static/laszershow/site.css?v=abc123def456")
        self.assertContains(resp, "/static/laszershow/assets/main_banner.svg?v=abc123def456")

    @override_settings(STATIC_ASSET_VERSION="")
    def test_static_asset_version_omitted_when_blank(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'href="/static/laszershow/site.css"')

    def test_account_and_admin_routes_emit_private_no_store_cache_control(self):
        login_resp = self.client.get("/accounts/login/")
        self.assertEqual(login_resp.status_code, 200)
        self.assertEqual(login_resp["Cache-Control"], "private, no-store")

        admin_login = self.client.get("/admin/login/")
        self.assertEqual(admin_login.status_code, 200)
        self.assertEqual(admin_login["Cache-Control"], "private, no-store")


class SecurityHardeningTests(TestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    def test_caddyfile_defines_csp_and_security_headers(self):
        caddyfile = (Path(__file__).resolve().parent.parent / "Caddyfile").read_text(encoding="utf-8")
        self.assertIn("Content-Security-Policy", caddyfile)
        self.assertIn("Referrer-Policy", caddyfile)
        self.assertIn("Permissions-Policy", caddyfile)
        self.assertIn("frame-ancestors 'none'", caddyfile)
        self.assertIn("-Server", caddyfile)

    @override_settings(ADMIN_LOGIN_MAX_ATTEMPTS=3, ADMIN_LOGIN_LOCKOUT_SECONDS=900)
    def test_admin_login_throttles_after_repeated_failures_and_resets_on_success(self):
        User = get_user_model()
        User.objects.create_superuser(username="sec_admin", email="sec@example.com", password="good-password-123")

        for _ in range(3):
            resp = self.client.post(
                "/admin/login/",
                data={"username": "sec_admin", "password": "wrong-password"},
                REMOTE_ADDR="198.51.100.42",
            )
            self.assertEqual(resp.status_code, 200)

        locked = self.client.post(
            "/admin/login/",
            data={"username": "sec_admin", "password": "wrong-password"},
            REMOTE_ADDR="198.51.100.42",
        )
        self.assertEqual(locked.status_code, 429)
        self.assertEqual(locked["Retry-After"], "900")

        # Different IP can still log in and clears its own counter on 302
        ok = self.client.post(
            "/admin/login/",
            data={"username": "sec_admin", "password": "good-password-123"},
            REMOTE_ADDR="198.51.100.99",
        )
        self.assertEqual(ok.status_code, 302)

    @override_settings(ADMIN_URL_PATH="secret-console/")
    def test_robots_txt_uses_configured_admin_url_path(self):
        resp = self.client.get("/robots.txt")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Disallow: /secret-console/")

    @override_settings(
        ADMIN_SUBDOMAIN_HOST="admin.laszershow.com",
        ALLOWED_HOSTS=["laszershow.com", "admin.laszershow.com", "testserver"],
        ADMIN_LOGIN_MAX_ATTEMPTS=2,
        ADMIN_LOGIN_LOCKOUT_SECONDS=60,
    )
    def test_admin_subdomain_routing_and_main_domain_block(self):
        main_admin = self.client.get("/admin/", HTTP_HOST="laszershow.com")
        self.assertEqual(main_admin.status_code, 404)
        main_login = self.client.get("/admin/login/", HTTP_HOST="laszershow.com")
        self.assertEqual(main_login.status_code, 404)

        sub_root = self.client.get("/", HTTP_HOST="admin.laszershow.com")
        self.assertEqual(sub_root.status_code, 302)
        self.assertIn("/login/", sub_root["Location"])

        sub_login = self.client.get("/login/", HTTP_HOST="admin.laszershow.com")
        self.assertEqual(sub_login.status_code, 200)

        for _ in range(2):
            resp = self.client.post(
                "/login/",
                {"username": "sec_admin", "password": "wrong-password"},
                HTTP_HOST="admin.laszershow.com",
                REMOTE_ADDR="203.0.113.55",
            )
            self.assertEqual(resp.status_code, 200)
        locked = self.client.post(
            "/login/",
            {"username": "sec_admin", "password": "wrong-password"},
            HTTP_HOST="admin.laszershow.com",
            REMOTE_ADDR="203.0.113.55",
        )
        self.assertEqual(locked.status_code, 429)


class HealthCheckTests(TestCase):
    def test_health_check_returns_200_with_database_ok(self):
        resp = self.client.get(reverse("health_check"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "healthy", "database": "ok"})

    def test_health_check_returns_503_when_database_fails(self):
        from unittest.mock import patch
        from django.db import DatabaseError

        with patch("laszershow.views.connection.cursor", side_effect=DatabaseError("db down")):
            resp = self.client.get(reverse("health_check"))
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.json(), {"status": "unhealthy", "database": "error"})


class EmailConfigurationTests(TestCase):
    def test_send_test_email_command_delivers_message(self):
        from django.core import mail
        from django.core.management import call_command

        call_command("send_test_email", "qa@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["qa@example.com"])
        self.assertIn("laszershow.com", mail.outbox[0].subject)

    def test_send_test_email_rejects_invalid_address(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            call_command("send_test_email", "not-an-email")



class ErrorPageTests(TestCase):
    def test_custom_404_template_renders(self):
        resp = self.client.get("/this-page-definitely-does-not-exist/")
        self.assertEqual(resp.status_code, 404)
        self.assertTemplateUsed(resp, "404.html")
        self.assertContains(resp, "signal lost", status_code=404)
        self.assertContains(resp, "/laszercade/", status_code=404)

    def test_custom_500_template_renders_without_context_or_db(self):
        html = render_to_string("500.html", {})
        self.assertIn("500", html)
        self.assertIn("something blew a fuse", html)
        self.assertIn('href="/"', html)


class AdminAndChromeTests(TestCase):
    def test_navbar_renders_updated_labels_and_metrics_link(self):
        resp = self.client.get("/metrics/")
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")
        expected_labels = [
            ">base</a>",
            ">laszer//cade</a>",
            ">laszer//focus</a>",
            ">laszer//lab</a>",
            ">metrics</a>",
            ">readme</a>",
        ]
        positions = [html.find(label) for label in expected_labels]
        self.assertTrue(all(pos != -1 for pos in positions), f"Missing nav labels: {positions}")
        self.assertEqual(positions, sorted(positions), "Navbar items out of expected order")
        self.assertContains(resp, 'class="nav-link active" aria-current="page" href="/metrics/"')

    def test_mobile_menu_icon_uses_white_chevron_in_circle(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'stroke="#ffffff"')
        self.assertContains(resp, 'M 352,158 L 208,300 L 352,442')
        self.assertNotContains(resp, "menu-neon-rainbow")

    def test_no_bootstrap_jquery_or_popper_cdns(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "bootstrap.min")
        self.assertNotContains(resp, "jquery-3.3.1")
        self.assertNotContains(resp, "popper.min")

    def test_branded_admin_index_renders_live_overview_for_superuser(self):
        User = get_user_model()
        admin_user = User.objects.create_superuser(
            username="site_owner",
            email="owner@example.com",
            password="password123",
        )
        self.client.force_login(admin_user)
        resp = self.client.get(reverse("admin:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "laszershow.com // admin")
        self.assertContains(resp, "admin-overview-grid")
        self.assertContains(resp, "laszer//focus")
        self.assertContains(resp, "featured game")


class StaticSvgValidityTests(SimpleTestCase):
    def test_all_static_svgs_are_valid_xml(self):
        assets_root = Path(__file__).resolve().parent / "static"
        svg_files = sorted(assets_root.rglob("*.svg"))
        self.assertGreater(len(svg_files), 0, "Expected at least one static SVG asset")
        for svg_path in svg_files:
            with self.subTest(svg=str(svg_path)):
                ET.parse(svg_path)


class AdSenseGroundworkTests(TestCase):
    @override_settings(ADSENSE_CLIENT_ID="", ADSENSE_PUBLISHER_ID="")
    def test_adsense_dormant_by_default(self):
        ads_resp = self.client.get("/ads.txt")
        self.assertEqual(ads_resp.status_code, 404)

        home_resp = self.client.get("/")
        self.assertEqual(home_resp.status_code, 200)
        self.assertNotContains(home_resp, "adsbygoogle.js")
        self.assertNotContains(home_resp, "ad-slot-wrapper")

    @override_settings(
        DEBUG=False,
        ADSENSE_CLIENT_ID="ca-pub-1234567890123456",
        ADSENSE_PUBLISHER_ID="",
        ADSENSE_SLOT_BASE="9876543210",
    )
    def test_adsense_activates_when_configured_in_production(self):
        ads_resp = self.client.get("/ads.txt")
        self.assertEqual(ads_resp.status_code, 200)
        self.assertEqual(ads_resp["Content-Type"], "text/plain")
        self.assertEqual(
            ads_resp.content.decode("utf-8"),
            "google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n",
        )

        home_resp = self.client.get("/")
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'name="google-adsense-account" content="ca-pub-1234567890123456"')
        self.assertContains(home_resp, "adsbygoogle.js?client=ca-pub-1234567890123456")
        self.assertContains(home_resp, 'class="ad-slot-frame"')
        self.assertContains(home_resp, 'class="adsbygoogle ad-slot-unit"')
        self.assertContains(home_resp, 'data-ad-slot="9876543210"')
        self.assertNotContains(home_resp, 'style="display:block"')

    @override_settings(
        DEBUG=False,
        ADSENSE_CLIENT_ID="ca-pub-1234567890123456",
        ADSENSE_PUBLISHER_ID="",
        ADSENSE_SLOT_BASE="disabled",
    )
    def test_adsense_ignores_non_numeric_placeholder_slot_ids(self):
        home_resp = self.client.get("/")
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, "adsbygoogle.js?client=ca-pub-1234567890123456")
        self.assertNotContains(home_resp, "ad-slot-wrapper")


class VersionScriptTests(SimpleTestCase):
    def test_valid_conventional_titles(self):
        self.assertTrue(is_valid_conventional_title("feat: add user accounts"))
        self.assertTrue(is_valid_conventional_title("fix(navbar): align toggle"))
        self.assertTrue(is_valid_conventional_title("feat!: break api"))
        self.assertTrue(is_valid_conventional_title("docs: update README"))

    def test_invalid_conventional_titles(self):
        self.assertFalse(is_valid_conventional_title("update readme"))
        self.assertFalse(is_valid_conventional_title("feat:missing space"))
        self.assertFalse(is_valid_conventional_title("wip: messy commit"))

    def test_minor_bump_for_feat(self):
        self.assertEqual(compute_next_version("v1.0.0", "feat: add auto release"), "v1.1.0")
        self.assertEqual(compute_next_version("v1.2.3", "feat(blog): add tags"), "v1.3.0")

    def test_patch_bump_for_fix_perf_refactor(self):
        self.assertEqual(compute_next_version("v1.0.0", "fix: navbar contrast"), "v1.0.1")
        self.assertEqual(compute_next_version("v1.0.1", "perf: cache queries"), "v1.0.2")
        self.assertEqual(compute_next_version("v1.0.2", "refactor(views): simplify"), "v1.0.3")

    def test_major_bump_for_breaking_changes(self):
        self.assertEqual(compute_next_version("v1.2.3", "feat!: overhaul schema"), "v2.0.0")
        self.assertEqual(
            compute_next_version("v1.2.3", "feat: new auth\n\nBREAKING CHANGE: drops old tokens"),
            "v2.0.0",
        )

    def test_non_release_types_return_none(self):
        self.assertIsNone(compute_next_version("v1.0.0", "docs: update contributing guide"))

    def test_github_merge_commit_uses_pr_title_line(self):
        self.assertEqual(
            compute_next_version(
                "v1.27.0",
                "Merge pull request #165 from laszershow/develop\n\nfeat: daily promotion",
            ),
            "v1.28.0",
        )
        self.assertEqual(
            compute_next_version(
                "v1.27.0",
                "Merge pull request #166 from laszershow/develop\n\nfix: patch batch",
            ),
            "v1.27.1",
        )
        self.assertEqual(
            compute_next_version(
                "v1.27.0",
                "Merge pull request #167 from laszershow/develop\n\nfeat!: breaking release",
            ),
            "v2.0.0",
        )
        self.assertIsNone(
            compute_next_version(
                "v1.27.0",
                "Merge pull request #168 from laszershow/develop\n\nchore: maintenance batch",
            )
        )


class StaticAssetBudgetTests(SimpleTestCase):
    """Guard CloudFront egress and mobile LCP by capping static asset sizes in CI."""

    MAX_BYTES_BY_EXT = {
        ".svg": 60 * 1024,
        ".css": 100 * 1024,
        ".js": 100 * 1024,
        ".png": 350 * 1024,
        ".jpg": 350 * 1024,
        ".jpeg": 350 * 1024,
        ".webp": 350 * 1024,
        ".zip": 500 * 1024,
    }
    HOME_INITIAL_BUNDLE_MAX_BYTES = 250 * 1024
    HOME_INITIAL_ASSETS = (
        "laszershow/site.css",
        "laszershow/arcade.css",
        "laszershow/scripts.js",
        "laszershow/analytics.js",
        "laszershow/feed.js",
        "laszershow/leaderboard.js",
        "laszershow/cipher_shift.js",
        "laszershow/assets/main_banner.svg",
        "laszershow/assets/bg_images/base.png",
    )

    def test_individual_static_assets_stay_within_size_budgets(self):
        static_root = Path(__file__).resolve().parent / "static"
        oversized = []
        for path in static_root.rglob("*"):
            if not path.is_file() or path.name == ".DS_Store":
                continue
            limit = self.MAX_BYTES_BY_EXT.get(path.suffix.lower())
            if limit is None:
                continue
            size = path.stat().st_size
            if size > limit:
                rel = path.relative_to(static_root)
                oversized.append(f"{rel} ({size / 1024:.1f} KB > {limit / 1024:.0f} KB)")
        self.assertEqual(oversized, [], f"Static assets exceed size budget: {oversized}")

    def test_home_initial_bundle_stays_under_budget(self):
        static_root = Path(__file__).resolve().parent / "static"
        total = sum((static_root / rel).stat().st_size for rel in self.HOME_INITIAL_ASSETS)
        self.assertLessEqual(
            total,
            self.HOME_INITIAL_BUNDLE_MAX_BYTES,
            f"Initial home bundle is {total / 1024:.1f} KB (limit {self.HOME_INITIAL_BUNDLE_MAX_BYTES / 1024:.0f} KB)",
        )


class SupporterLinksTests(TestCase):
    @override_settings(SPONSOR_URL="", KOFI_URL="")
    def test_supporter_bar_dormant_when_unconfigured(self):
        for url in ("/about/", "/laszercade/", "/focus/the-currency-of-qa/"):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
            self.assertNotContains(resp, "supporter-bar")

    @override_settings(
        SPONSOR_URL="https://github.com/sponsors/laszershow",
        KOFI_URL="https://ko-fi.com/laszershow",
    )
    def test_supporter_bar_renders_on_readme_arcade_and_focus_when_configured(self):
        for url in ("/about/", "/laszercade/", "/focus/the-currency-of-qa/"):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, "supporter-bar")
            self.assertContains(resp, "https://github.com/sponsors/laszershow")
            self.assertContains(resp, "https://ko-fi.com/laszershow")

    @override_settings(SPONSOR_URL="http://insecure.example.com", KOFI_URL="unset")
    def test_supporter_bar_ignores_non_https_or_placeholder_urls(self):
        resp = self.client.get("/about/")
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "supporter-bar")


class LoadTestScriptTests(SimpleTestCase):
    def test_summarize_results_computes_percentiles_and_error_rate(self):
        from scripts.load_test import percentile, summarize_results

        self.assertEqual(percentile([10.0, 20.0, 30.0, 40.0, 50.0], 50), 30.0)
        self.assertEqual(percentile([10.0, 20.0, 30.0, 40.0, 50.0], 95), 50.0)

        summary = summarize_results(
            [(200, 12.4), (200, 24.6), (200, 48.2), (500, 100.0)],
            total_seconds=2.0,
        )
        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["ok"], 3)
        self.assertEqual(summary["errors"], 1)
        self.assertEqual(summary["error_rate_pct"], 25.0)
        self.assertEqual(summary["rps"], 2.0)
        self.assertEqual(summary["max_ms"], 100.0)
        self.assertIsNone(compute_next_version("v1.0.0", "chore: tidy gitignore"))
        self.assertIsNone(compute_next_version("v1.0.0", "ci: speed up caching"))


class AccessibilityPreferencesTests(TestCase):
    """Verify #63 footer accessibility toggle controls render cleanly."""

    def test_accessibility_toggles_rendered_in_base_footer(self):
        resp = self.client.get(reverse("home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'id="a11y-contrast-toggle"')
        self.assertContains(resp, 'id="a11y-motion-toggle"')
        self.assertContains(resp, 'aria-pressed="false"')
