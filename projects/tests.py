"""Tests for the projects showcase models, seeded data, and views."""
from datetime import date
from django.test import TestCase
from django.urls import reverse
from laszershow.base_tests import BaseTemplateTests
from projects.models import (
    Project,
    ProjectLink,
    ProjectScreenshot,
    ProjectUpdate,
    Technology,
)


class ProjectsListTests(BaseTemplateTests):
    url_path = "/lab/"
    template_name = "projects/projects.html"

    def test_projects_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header, "Projects header title not found")
        self.assertEqual(header.text, "laszer//lab")

    def test_seeded_laszershow_project_appears_on_list(self):
        response = self.client.get(reverse("lab"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "laszershow.com")
        self.assertContains(response, "/lab/laszershow-com/")
        self.assertContains(response, "laszercade")
        self.assertContains(response, "/lab/laszercade/")

    def test_legacy_projects_urls_redirect_permanently_to_lab(self):
        list_resp = self.client.get("/projects/")
        self.assertRedirects(list_resp, "/lab/", status_code=301)

        detail_resp = self.client.get("/projects/laszershow-com/")
        self.assertRedirects(detail_resp, "/lab/laszershow-com/", status_code=301)

    def test_filter_by_technology(self):
        response = self.client.get(reverse("lab") + "?tech=django")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "laszershow.com")

        empty_response = self.client.get(reverse("lab") + "?tech=nonexistent-tech")
        self.assertEqual(empty_response.status_code, 200)
        self.assertContains(empty_response, "nothing matches that filter yet")

    def test_unpublished_project_is_hidden_from_list_and_detail(self):
        draft = Project.objects.create(
            title="Secret Draft",
            slug="secret-draft",
            tagline="Not ready yet",
            goals="Keep hidden until published",
            is_published=False,
        )
        list_resp = self.client.get(reverse("lab"))
        self.assertNotContains(list_resp, "Secret Draft")

        detail_resp = self.client.get(draft.get_absolute_url())
        self.assertEqual(detail_resp.status_code, 404)


class ProjectDetailAndModelTests(TestCase):
    def test_seeded_laszershow_detail_page_renders_all_sections(self):
        project = Project.objects.get(slug="laszershow-com")
        response = self.client.get(project.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "projects/project_detail.html")
        self.assertContains(response, "goals:")
        self.assertContains(response, "how it's built:")
        self.assertContains(response, "learnings:")
        self.assertContains(response, "recent changes")
        self.assertContains(response, "v1.0.0")
        self.assertContains(response, "v1.1.0")
        self.assertContains(response, "v1.7.0")
        self.assertEqual(project.screenshots.count(), 0)
        self.assertNotContains(response, "screenshots:")

    def test_seeded_laszercade_detail_page_reflects_all_five_cabinets(self):
        project = Project.objects.get(slug="laszercade")
        response = self.client.get(project.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "cipher shift")
        self.assertContains(response, "v0.3.0")
        self.assertContains(response, "screenshots:")
        self.assertContains(response, "cipher-shift.svg")
        self.assertContains(response, "bug-zapper.svg")

    def test_seeded_ai_dev_partner_project_renders(self):
        project = Project.objects.get(slug="ai-dev-partner")
        response = self.client.get(project.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ai dev partner")
        self.assertContains(response, "no-slop-truth")
        self.assertContains(response, "v0.1.0")

    def test_seeded_laszer_pulse_project_renders(self):
        project = Project.objects.get(slug="laszer-pulse")
        response = self.client.get(project.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "laszer//pulse")
        self.assertContains(response, "/metrics/qa/")

    def test_project_screenshots_links_and_updates(self):
        tech = Technology.objects.create(name="Pytest", slug="pytest-test")
        project = Project.objects.create(
            title="QA Helper",
            slug="qa-helper",
            tagline="Automated smoke test runner",
            status=Project.Status.IN_PROGRESS,
            goals="- Catch regressions early\n- Keep runs fast",
            learnings="Always isolate test state",
            live_url="https://example.com",
            repo_url="https://github.com/laszershow/qa-helper",
        )
        project.technologies.add(tech)

        shot = ProjectScreenshot.objects.create(
            project=project,
            title="Dashboard view",
            image_url="https://example.com/screen.png",
            caption="Main test summary",
        )
        link = ProjectLink.objects.create(
            project=project,
            label="architecture doc",
            url="https://example.com/docs",
        )
        update = ProjectUpdate.objects.create(
            project=project,
            date=date(2026, 12, 19),
            version="v0.1.0",
            title="Initial prototype",
            notes="First working CLI run.",
        )

        self.assertEqual(project.goal_items, ["Catch regressions early", "Keep runs fast"])
        self.assertEqual(project.learning_items, ["Always isolate test state"])
        self.assertEqual(shot.src, "https://example.com/screen.png")
        self.assertIn("Dashboard view", str(shot))
        self.assertIn("architecture doc", str(link))
        self.assertEqual(str(update), "[v0.1.0] Initial prototype")

        response = self.client.get(project.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dashboard view")
        self.assertContains(response, "https://example.com/screen.png")
        self.assertContains(response, "architecture doc")
        self.assertContains(response, "Initial prototype")
