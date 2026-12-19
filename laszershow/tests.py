"""Tests for core project endpoints and release automation utilities."""
from django.test import SimpleTestCase
from scripts.compute_next_version import (
    compute_next_version,
    is_valid_conventional_title,
)


class HealthCheckTests(SimpleTestCase):
    def test_health_check_returns_healthy_json(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy"})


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
