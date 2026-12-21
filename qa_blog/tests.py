"""Tests for the QA blog models, drafts, filtering, and templates."""
from django.test import TestCase
from django.urls import reverse
from laszershow.base_tests import BaseTemplateTests
from qa_blog.models import BlogCategory, BlogEntry


class QABlogTests(BaseTemplateTests):
    url_path = "/qa_blog/"
    template_name = "qa_blog/qa_blog.html"

    def test_blog_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header, "Blog header title not found")
        self.assertEqual(header.text, "qa_blog")

    def test_empty_blog_shows_brewing_message(self):
        response = self.client.get(reverse("qa_blog"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "first posts brewing")


class BlogModelAndViewTests(TestCase):
    def setUp(self):
        self.category = BlogCategory.objects.create(
            title="Test Automation",
            slug="test-automation",
        )
        self.published_entry = BlogEntry.objects.create(
            title="Catching Flaky Tests",
            slug="catching-flaky-tests",
            summary="Practical ways to hunt down non-deterministic CI failures.",
            body="First paragraph on isolating state.\n\nSecond paragraph on retries.",
            category=self.category,
            is_published=True,
        )
        self.published_entry.tags.add("pytest", "ci")

        self.draft_entry = BlogEntry.objects.create(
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
            reverse("view_blog_entry", kwargs={"slug": "catching-flaky-tests"}),
        )
        self.assertEqual(
            self.category.get_absolute_url(),
            f"{reverse('qa_blog')}?category=test-automation",
        )
        self.assertEqual(
            self.published_entry.excerpt,
            "Practical ways to hunt down non-deterministic CI failures.",
        )

    def test_list_shows_published_and_hides_drafts(self):
        response = self.client.get(reverse("qa_blog"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Catching Flaky Tests")
        self.assertNotContains(response, "Unfinished Draft")

    def test_filter_by_category_and_tag(self):
        cat_resp = self.client.get(reverse("qa_blog") + "?category=test-automation")
        self.assertContains(cat_resp, "Catching Flaky Tests")

        tag_resp = self.client.get(reverse("qa_blog") + "?tag=pytest")
        self.assertContains(tag_resp, "Catching Flaky Tests")

        empty_resp = self.client.get(reverse("qa_blog") + "?tag=missing-tag")
        self.assertContains(empty_resp, "nothing matches that filter yet")

    def test_detail_renders_published_and_404s_for_draft(self):
        detail_resp = self.client.get(self.published_entry.get_absolute_url())
        self.assertEqual(detail_resp.status_code, 200)
        self.assertTemplateUsed(detail_resp, "qa_blog/blog_entry.html")
        self.assertContains(detail_resp, "First paragraph on isolating state.")
        self.assertContains(detail_resp, "#pytest")

        draft_resp = self.client.get(self.draft_entry.get_absolute_url())
        self.assertEqual(draft_resp.status_code, 404)
