"""Tests for core project endpoints, static SVGs, AdSense groundwork, and release automation utilities."""
from pathlib import Path
import xml.etree.ElementTree as ET
from django.test import SimpleTestCase, TestCase, override_settings
from scripts.compute_next_version import (
    compute_next_version,
    is_valid_conventional_title,
)


class StaticSvgValidityTests(SimpleTestCase):
    def test_all_static_svgs_are_valid_xml(self):
        assets_root = Path(__file__).resolve().parent / "static"
        svg_files = sorted(assets_root.rglob("*.svg"))
        self.assertGreater(len(svg_files), 0, "Expected at least one static SVG asset")
        for svg_path in svg_files:
            with self.subTest(svg=str(svg_path)):
                ET.parse(svg_path)


class HealthCheckTests(SimpleTestCase):
    def test_health_check_returns_healthy_json(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy"})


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
        ADSENSE_SLOT_HOME="9876543210",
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
        ADSENSE_SLOT_HOME="unset",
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
        self.assertIsNone(compute_next_version("v1.0.0", "chore: tidy gitignore"))
        self.assertIsNone(compute_next_version("v1.0.0", "ci: speed up caching"))
