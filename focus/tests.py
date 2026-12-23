"""Tests for laszer//focus models, drafts, filtering, and templates."""
from django.test import TestCase
from django.urls import reverse
from focus.models import FocusCategory, FocusEntry
from laszershow.base_tests import BaseTemplateTests


class FocusIndexTests(BaseTemplateTests):
    url_path = "/focus/"
    template_name = "focus/focus.html"

    def test_focus_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header, "laszer//focus header title not found")
        self.assertEqual(header.get_text(), "laszer//focus")

    def test_empty_focus_shows_brewing_message(self):
        FocusEntry.objects.all().delete()
        response = self.client.get(reverse("focus"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "first posts brewing")

    def test_three_seeded_launch_posts_render_with_svg_graphics(self):
        response = self.client.get(reverse("focus"))
        self.assertEqual(response.status_code, 200)
        expected = [
            ("the-currency-of-qa", "currency-of-qa.svg"),
            ("running-a-full-stack-django-site-on-aws-for-7-dollars", "seven-dollar-stack.svg"),
            ("designing-color-blind-friendly-browser-games", "colorblind-games.svg"),
        ]
        for slug, svg_name in expected:
            self.assertContains(response, f"/focus/{slug}/")
            self.assertContains(response, f"assets/focus/{svg_name}")
            detail = self.client.get(reverse("view_focus_entry", kwargs={"slug": slug}))
            self.assertEqual(detail.status_code, 200)
            self.assertContains(detail, f"assets/focus/{svg_name}")


class FocusModelAndViewTests(TestCase):
    def setUp(self):
        self.category = FocusCategory.objects.create(
            title="Test Automation",
            slug="test-automation",
        )
        self.published_entry = FocusEntry.objects.create(
            title="Catching Flaky Tests",
            slug="catching-flaky-tests",
            summary="Practical ways to hunt down non-deterministic CI failures.",
            body="First paragraph on isolating state.\n\nSecond paragraph on retries.",
            category=self.category,
            is_published=True,
        )
        self.published_entry.tags.add("pytest", "ci")

        self.draft_entry = FocusEntry.objects.create(
            title="Unfinished Draft",
            slug="unfinished-draft",
            body="Work in progress",
            category=self.category,
            is_published=False,
        )

    def test_model_string_representations_and_urls(self):
        self.assertEqual(str(self.category), "Test Automation")
        self.assertEqual(str(self.published_entry), "Catching Flaky Tests")
        self.assertEqual(
            self.published_entry.get_absolute_url(),
            reverse("view_focus_entry", kwargs={"slug": "catching-flaky-tests"}),
        )
        self.assertEqual(
            self.category.get_absolute_url(),
            f"{reverse('focus')}?category=test-automation",
        )
        self.assertEqual(
            self.published_entry.excerpt,
            "Practical ways to hunt down non-deterministic CI failures.",
        )

    def test_list_shows_published_and_hides_drafts(self):
        response = self.client.get(reverse("focus"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Catching Flaky Tests")
        self.assertNotContains(response, "Unfinished Draft")

    def test_filter_by_category_and_tag(self):
        cat_resp = self.client.get(reverse("focus") + "?category=test-automation")
        self.assertContains(cat_resp, "Catching Flaky Tests")

        tag_resp = self.client.get(reverse("focus") + "?tag=pytest")
        self.assertContains(tag_resp, "Catching Flaky Tests")

        empty_resp = self.client.get(reverse("focus") + "?tag=missing-tag")
        self.assertContains(empty_resp, "nothing matches that filter yet")

    def test_detail_renders_published_and_404s_for_draft(self):
        detail_resp = self.client.get(self.published_entry.get_absolute_url())
        self.assertEqual(detail_resp.status_code, 200)
        self.assertTemplateUsed(detail_resp, "focus/focus_entry.html")
        self.assertContains(detail_resp, "First paragraph on isolating state.")
        self.assertContains(detail_resp, "#pytest")

        draft_resp = self.client.get(self.draft_entry.get_absolute_url())
        self.assertEqual(draft_resp.status_code, 404)
