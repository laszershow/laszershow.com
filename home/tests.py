"""Tests for the home page, updates feed, admin opt-in publishing, and about page."""
from datetime import date, timedelta
from pathlib import Path
import zipfile

from django.conf import settings
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from arcade.models import ArcadeGame
from home.models import SiteUpdate
from home.views import BRAND_ASSETS, BRAND_BUNDLE, FEED_PAGE_SIZE
from laszershow.base_tests import BaseTemplateTests
from projects.admin import ProjectAdmin
from projects.models import Project, ProjectUpdate
from focus.admin import FocusEntryAdmin
from focus.models import FocusCategory, FocusEntry


class HomeTests(BaseTemplateTests):
    url_path = "/"
    template_name = "home/home.html"

    def test_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header, "Header title not found")
        self.assertEqual(header.text, "laszershow.com", "Header title has incorrect text")

    def test_typewriter_animation_exists(self):
        soup = self.get_soup()
        typewriter = soup.find(class_="txt-rotate")
        self.assertIsNotNone(typewriter, "Typewriter animation element not found")
        self.assertTrue(typewriter.has_attr("data-rotate"), "Typewriter missing data-rotate attribute")

    def test_content_blocks_exist(self):
        soup = self.get_soup()
        content_blocks = soup.find_all(class_="content-block")
        self.assertGreaterEqual(len(content_blocks), 2, "Expected at least 2 content blocks on home page")

    def test_featured_arcade_game_renders_and_rotates_on_home(self):
        soup = self.get_soup()
        self.assertIsNotNone(soup.find(id="cipher-shift-app"), "Featured Cipher Shift widget missing")
        self.assertIsNotNone(soup.find(id="csh-board"), "Cipher Shift board missing")
        self.assertIsNotNone(soup.find(id="csh-form"), "Cipher Shift form missing")

        # Rotating the featured flag swaps the homepage game without template edits
        ArcadeGame.objects.filter(slug="cipher-shift").update(is_featured=False)
        ArcadeGame.objects.filter(slug="bug-zapper").update(is_featured=True)
        rotated_soup = self.get_soup()
        self.assertIsNotNone(rotated_soup.find("canvas", id="bug-zapper-canvas"), "Rotated Bug Zapper canvas missing")

    def test_links_to_about_page(self):
        soup = self.get_soup()
        about_links = soup.find_all("a", href="/about/")
        self.assertGreaterEqual(len(about_links), 2, "Expected nav and content links to /about/")

    def test_seeded_retroactive_updates_appear_with_pagination(self):
        page1 = self.client.get(reverse("home"))
        self.assertEqual(page1.status_code, 200)
        self.assertContains(page1, "what's new:")
        self.assertContains(page1, "laszer//pulse")
        self.assertContains(page1, "the currency of qa")
        self.assertContains(page1, "new laszer//cade cabinet: cipher shift!")
        self.assertContains(page1, 'id="feed-load-more"')

        page2 = self.client.get(reverse("home_feed_items") + "?page=2")
        self.assertEqual(page2.status_code, 200)
        payload2 = page2.json()
        self.assertIn("laszer//focus engine is live", payload2["html"])
        self.assertTrue(payload2["has_next"])

        page3 = self.client.get(reverse("home_feed_items") + "?page=3")
        self.assertEqual(page3.status_code, 200)
        payload3 = page3.json()
        self.assertIn("first mini-game: bug zapper!", payload3["html"])
        self.assertIn("laszershow.com v1.0.0 relaunch", payload3["html"])
        self.assertFalse(payload3["has_next"])

    def test_empty_feed_renders_whats_new_section(self):
        SiteUpdate.objects.all().delete()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "what's new:")
        self.assertContains(response, "The site feed is wired up and ready")


class AboutTests(BaseTemplateTests):
    url_path = "/about/"
    template_name = "home/about.html"

    def test_about_header_appears(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header, "About header title not found")
        self.assertEqual(header.text, "about")

    def test_about_content_blocks_exist(self):
        soup = self.get_soup()
        content_blocks = soup.find_all(class_="content-block")
        self.assertGreaterEqual(len(content_blocks), 2, "Expected site & creator content blocks on about page")
        self.assertIn("notes on the creator:", soup.get_text())
        self.assertIsNotNone(soup.find("a", href="/about/assets/"), "Expected link to /about/assets/ on readme page")


class BrandAssetsTests(BaseTemplateTests):
    url_path = "/about/assets/"
    template_name = "home/assets.html"

    def test_brand_assets_page_lists_all_downloadable_assets_and_bundle(self):
        soup = self.get_soup()
        header = soup.find("h1", class_="header-title")
        self.assertIsNotNone(header)
        self.assertEqual(header.text, "brand assets")

        # Back link to readme
        self.assertIsNotNone(soup.find("a", href="/about/"))

        # Every brand asset file exists on disk and has a download link
        static_root = Path(settings.BASE_DIR) / "laszershow" / "static"
        download_links = {
            a.get("download"): a.get("href")
            for a in soup.find_all("a", attrs={"download": True})
        }
        self.assertIn(BRAND_BUNDLE["filename"], download_links)

        for asset in BRAND_ASSETS:
            self.assertIn(asset["filename"], download_links)
            asset_path = static_root / asset["static_path"]
            self.assertTrue(asset_path.is_file(), f"Missing brand asset file: {asset_path}")
            if asset.get("png_static_path"):
                self.assertIn(asset["png_filename"], download_links)
                self.assertTrue((static_root / asset["png_static_path"]).is_file())

        # Site-only chrome such as main_banner.svg must not appear as a brand download
        self.assertNotIn("main_banner.svg", download_links)

        # Zip bundle exists and contains every listed SVG plus README.txt
        bundle_path = static_root / BRAND_BUNDLE["static_path"]
        self.assertTrue(bundle_path.is_file(), f"Missing brand kit bundle: {bundle_path}")
        with zipfile.ZipFile(bundle_path, "r") as zf:
            names = set(zf.namelist())
        self.assertIn("laszershow-brand-assets/README.txt", names)
        for asset in BRAND_ASSETS:
            self.assertIn(f"laszershow-brand-assets/{asset['filename']}", names)


class PrivacyPolicyTests(BaseTemplateTests):
    url_path = "/privacy/"
    template_name = "home/privacy.html"

    def test_privacy_policy_content_and_github_contact(self):
        response = self.client.get(reverse("privacy"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "privacy policy")
        self.assertContains(response, "Google AdSense")
        self.assertContains(response, "localStorage")
        self.assertContains(response, "https://github.com/laszershow/laszershow.com/issues")
        self.assertContains(response, "mailto:contact@laszershow.com")


class TermsOfUseTests(BaseTemplateTests):
    url_path = "/terms/"
    template_name = "home/terms.html"

    def test_terms_of_use_content_and_footer_links(self):
        response = self.client.get(reverse("terms"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "terms of use")
        self.assertContains(response, "CC BY-SA 4.0")
        self.assertContains(response, 'href="/privacy/"')
        self.assertContains(response, 'href="/terms/"')
        self.assertContains(response, "mailto:contact@laszershow.com")


class SiteUpdateFeedTests(TestCase):
    def setUp(self):
        SiteUpdate.objects.all().delete()
        self.now = timezone.now()

    def test_model_helpers_and_string_representation(self):
        major = SiteUpdate.objects.create(
            title="New QA Post",
            category=SiteUpdate.Category.BLOG,
            significance=SiteUpdate.Significance.MAJOR,
            url="/focus/new-post/",
            image_url="https://example.com/thumb.png",
        )
        external = SiteUpdate.objects.create(
            title="External Demo",
            category=SiteUpdate.Category.GAME,
            significance=SiteUpdate.Significance.MINOR,
            url="https://example.com/play",
            link_label="launch demo",
        )
        self.assertEqual(str(major), "[Major] New QA Post")
        self.assertTrue(major.is_major)
        self.assertFalse(major.is_external_url)
        self.assertEqual(major.cta_label, "read post")
        self.assertEqual(major.image_src, "https://example.com/thumb.png")

        self.assertFalse(external.is_major)
        self.assertTrue(external.is_external_url)
        self.assertEqual(external.cta_label, "launch demo")

    def test_feed_ordering_visibility_and_major_minor_rendering(self):
        older_pinned = SiteUpdate.objects.create(
            title="Pinned Announcement",
            summary="Always shown first.",
            category=SiteUpdate.Category.SITE,
            significance=SiteUpdate.Significance.MAJOR,
            is_pinned=True,
            published_at=self.now - timedelta(days=10),
        )
        newer_minor = SiteUpdate.objects.create(
            title="Tweaked CDN headers",
            summary="Faster cache refresh.",
            category=SiteUpdate.Category.SITE,
            significance=SiteUpdate.Significance.MINOR,
            published_at=self.now - timedelta(hours=1),
        )
        SiteUpdate.objects.create(
            title="Hidden Draft Update",
            is_published=False,
            published_at=self.now,
        )
        SiteUpdate.objects.create(
            title="Future Scheduled Update",
            is_published=True,
            published_at=self.now + timedelta(days=2),
        )

        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")

        self.assertIn(older_pinned.title, html)
        self.assertIn(newer_minor.title, html)
        self.assertNotIn("Hidden Draft Update", html)
        self.assertNotIn("Future Scheduled Update", html)

        # Pinned item renders before newer non-pinned item
        self.assertLess(html.index(older_pinned.title), html.index(newer_minor.title))
        # Major renders as card, minor renders as compact row (without extra level pills)
        self.assertIn("feed-card-major", html)
        self.assertIn("feed-row-minor", html)
        self.assertIn('data-category="site"', html)
        self.assertNotIn("feed-level-tag", html)
        self.assertNotIn("feed-filter-bar", html)

    def test_pagination_and_load_more_json_endpoint(self):
        total = FEED_PAGE_SIZE + 3
        for idx in range(total):
            SiteUpdate.objects.create(
                title=f"Update #{idx + 1}",
                category=SiteUpdate.Category.SITE,
                significance=SiteUpdate.Significance.MAJOR,
                published_at=self.now - timedelta(minutes=idx),
            )

        page1 = self.client.get(reverse("home"))
        self.assertEqual(page1.status_code, 200)
        self.assertContains(page1, "Update #1")
        self.assertContains(page1, f"Update #{FEED_PAGE_SIZE}")
        self.assertNotContains(page1, f"Update #{FEED_PAGE_SIZE + 1}")
        self.assertContains(page1, 'id="feed-load-more"')
        self.assertContains(page1, "load more (3 more)")

        # AJAX / fetch partial endpoint for page 2
        api_resp = self.client.get(reverse("home_feed_items") + "?page=2")
        self.assertEqual(api_resp.status_code, 200)
        payload = api_resp.json()
        self.assertEqual(payload["page"], 2)
        self.assertEqual(payload["total_count"], total)
        self.assertEqual(payload["shown_count"], total)
        self.assertEqual(payload["remaining_count"], 0)
        self.assertFalse(payload["has_next"])
        self.assertIn(f"Update #{FEED_PAGE_SIZE + 1}", payload["html"])
        self.assertIn(f"Update #{total}", payload["html"])

        # No-JS direct fallback to /?page=2
        page2 = self.client.get(reverse("home") + "?page=2")
        self.assertEqual(page2.status_code, 200)
        self.assertContains(page2, f"Update #{total}")
        self.assertContains(page2, "newer updates")
        self.assertNotContains(page2, 'id="feed-load-more"')


class FeedAdminOptInTests(TestCase):
    def setUp(self):
        SiteUpdate.objects.all().delete()
        self.site = AdminSite()
        self.factory = RequestFactory()
        User = get_user_model()
        self.staff_user = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="password123",
        )
        self.category = FocusCategory.objects.create(title="QA", slug="qa")

    def _make_request(self):
        request = self.factory.post("/admin/")
        request.user = self.staff_user
        return request

    def test_focus_admin_opt_in_lifecycle(self):
        focus_admin = FocusEntryAdmin(FocusEntry, self.site)
        request = self._make_request()

        # 1. Saving with feed_announcement="" creates no SiteUpdate
        entry = FocusEntry(
            title="Quiet Draft Note",
            slug="quiet-draft-note",
            summary="Not announced yet.",
            body="Full text.",
            category=self.category,
            is_published=True,
        )
        FormClass = focus_admin.get_form(request)
        form = FormClass(
            data={
                "title": entry.title,
                "slug": entry.slug,
                "summary": entry.summary,
                "body": entry.body,
                "category": self.category.pk,
                "tags": "",
                "published_at_0": "2026-12-25",
                "published_at_1": "12:00:00",
                "is_published": True,
                "feed_announcement": "",
            },
            instance=entry,
        )
        self.assertTrue(form.is_valid(), form.errors)
        focus_admin.save_model(request, form.instance, form, change=False)
        self.assertIsNone(SiteUpdate.for_source(form.instance))

        # 2. Publishing as major creates a linked SiteUpdate
        form_major = FormClass(
            data={
                "title": entry.title,
                "slug": entry.slug,
                "summary": entry.summary,
                "body": entry.body,
                "category": self.category.pk,
                "tags": "",
                "published_at_0": "2026-12-25",
                "published_at_1": "12:00:00",
                "is_published": True,
                "feed_announcement": SiteUpdate.Significance.MAJOR,
            },
            instance=form.instance,
        )
        self.assertTrue(form_major.is_valid(), form_major.errors)
        focus_admin.save_model(request, form_major.instance, form_major, change=True)

        linked = SiteUpdate.for_source(form_major.instance)
        self.assertIsNotNone(linked)
        self.assertEqual(linked.significance, SiteUpdate.Significance.MAJOR)
        self.assertEqual(linked.category, SiteUpdate.Category.BLOG)
        self.assertEqual(linked.url, form_major.instance.get_absolute_url())
        self.assertTrue(linked.is_published)

        # 3. Customizing feed summary is preserved on subsequent edits & rescheduling syncs published_at
        linked.summary = "Custom punchy feed summary!"
        linked.save()

        form_minor = FormClass(
            data={
                "title": entry.title,
                "slug": entry.slug,
                "summary": "Edited focus summary",
                "body": "Typo fixed.",
                "category": self.category.pk,
                "tags": "",
                "published_at_0": "2026-12-30",
                "published_at_1": "17:00:00",
                "is_published": True,
                "feed_announcement": SiteUpdate.Significance.MINOR,
            },
            instance=form_major.instance,
        )
        self.assertTrue(form_minor.is_valid(), form_minor.errors)
        focus_admin.save_model(request, form_minor.instance, form_minor, change=True)

        linked.refresh_from_db()
        self.assertEqual(SiteUpdate.objects.count(), 1)
        self.assertEqual(linked.significance, SiteUpdate.Significance.MINOR)
        self.assertEqual(linked.summary, "Custom punchy feed summary!")
        self.assertEqual(linked.published_at, form_minor.instance.published_at)

        # 4. Unchecking is_published on FocusEntry hides the linked SiteUpdate
        form_unpub = FormClass(
            data={
                "title": entry.title,
                "slug": entry.slug,
                "summary": "Edited focus summary",
                "body": "Typo fixed.",
                "category": self.category.pk,
                "tags": "",
                "published_at_0": "2026-12-30",
                "published_at_1": "17:00:00",
                "is_published": False,
                "feed_announcement": SiteUpdate.Significance.MINOR,
            },
            instance=form_minor.instance,
        )
        self.assertTrue(form_unpub.is_valid(), form_unpub.errors)
        focus_admin.save_model(request, form_unpub.instance, form_unpub, change=True)
        linked.refresh_from_db()
        self.assertFalse(linked.is_published)

    def test_project_and_project_update_admin_opt_in(self):
        project_admin = ProjectAdmin(Project, self.site)
        request = self._make_request()

        project = Project.objects.create(
            title="Photo Gallery Engine",
            slug="photo-gallery-engine",
            tagline="Lightweight gallery viewer.",
            goals="Display photo albums cleanly.",
            is_published=True,
        )

        # Test direct sync via ProjectAdmin
        FormClass = project_admin.get_form(request, obj=project)
        form = FormClass(
            data={
                "title": project.title,
                "slug": project.slug,
                "tagline": project.tagline,
                "status": project.status,
                "goals": project.goals,
                "architecture_notes": "",
                "learnings": "",
                "live_url": "",
                "repo_url": "",
                "is_featured": False,
                "is_published": True,
                "display_order": 0,
                "feed_announcement": SiteUpdate.Significance.MAJOR,
            },
            instance=project,
        )
        self.assertTrue(form.is_valid(), form.errors)
        project_admin.save_model(request, form.instance, form, change=True)

        project_feed = SiteUpdate.for_source(project)
        self.assertIsNotNone(project_feed)
        self.assertEqual(project_feed.category, SiteUpdate.Category.PROJECT)
        self.assertEqual(project_feed.significance, SiteUpdate.Significance.MAJOR)

        # Test ProjectUpdate inline formset opt-in and delete cleanup
        inline_instances = project_admin.get_inline_instances(request, obj=project)
        update_inline = next(i for i in inline_instances if i.model is ProjectUpdate)
        FormSet = update_inline.get_formset(request, obj=project)

        create_formset = FormSet(
            data={
                "updates-TOTAL_FORMS": "1",
                "updates-INITIAL_FORMS": "0",
                "updates-MIN_NUM_FORMS": "0",
                "updates-MAX_NUM_FORMS": "1000",
                "updates-0-date": "2026-12-20",
                "updates-0-version": "v0.2.0",
                "updates-0-title": "Added lightbox swipe",
                "updates-0-notes": "Mobile swipe gestures work.",
                "updates-0-feed_announcement": SiteUpdate.Significance.MINOR,
            },
            instance=project,
        )
        self.assertTrue(create_formset.is_valid(), create_formset.errors)
        project_admin.save_formset(request, form, create_formset, change=True)

        devlog = ProjectUpdate.objects.get(project=project, version="v0.2.0")
        devlog_feed = SiteUpdate.for_source(devlog)
        self.assertIsNotNone(devlog_feed)
        self.assertEqual(devlog_feed.significance, SiteUpdate.Significance.MINOR)
        self.assertIn("v0.2.0", devlog_feed.title)
        self.assertTrue(devlog_feed.is_published)

        # Deleting the ProjectUpdate inline should unpublish its linked SiteUpdate
        delete_formset = FormSet(
            data={
                "updates-TOTAL_FORMS": "1",
                "updates-INITIAL_FORMS": "1",
                "updates-MIN_NUM_FORMS": "0",
                "updates-MAX_NUM_FORMS": "1000",
                "updates-0-id": str(devlog.pk),
                "updates-0-project": str(project.pk),
                "updates-0-date": str(date(2026, 12, 20)),
                "updates-0-version": "v0.2.0",
                "updates-0-title": "Added lightbox swipe",
                "updates-0-notes": "Mobile swipe gestures work.",
                "updates-0-feed_announcement": SiteUpdate.Significance.MINOR,
                "updates-0-DELETE": "on",
            },
            instance=project,
        )
        self.assertTrue(delete_formset.is_valid(), delete_formset.errors)
        project_admin.save_formset(request, form, delete_formset, change=True)

        devlog_feed.refresh_from_db()
        self.assertFalse(devlog_feed.is_published)


class AboutContactFormTests(TestCase):
    """Verify #75 expanded /about/ page and spam-protected contact form."""

    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    def test_valid_contact_submission_persists_and_notifies(self):
        from django.core import mail
        from home.models import ContactSubmission

        resp = self.client.post(
            reverse("about"),
            data={
                "name": "Arcade Fan",
                "email": "fan@example.com",
                "topic": ContactSubmission.Topic.GAME_IDEA,
                "message": "Love Cipher Shift! Would be cool to see an endless mode.",
                "website": "",
            },
            REMOTE_ADDR="198.51.100.42",
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(ContactSubmission.objects.count(), 1)
        sub = ContactSubmission.objects.first()
        self.assertEqual(sub.name, "Arcade Fan")
        self.assertEqual(sub.topic, ContactSubmission.Topic.GAME_IDEA)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["contact@laszershow.com"])

    def test_honeypot_silently_drops_spam_without_saving(self):
        from home.models import ContactSubmission

        resp = self.client.post(
            reverse("about"),
            data={
                "name": "SpamBot",
                "email": "bot@spam.example",
                "topic": ContactSubmission.Topic.OTHER,
                "message": "Buy cheap crypto links now at spam dot example.",
                "website": "https://spam.example",
            },
            REMOTE_ADDR="198.51.100.43",
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(ContactSubmission.objects.count(), 0)

    def test_short_message_returns_400_and_rate_limit_returns_429(self):
        from home.models import ContactSubmission

        bad = self.client.post(
            reverse("about"),
            data={
                "name": "Shorty",
                "topic": ContactSubmission.Topic.FEEDBACK,
                "message": "too short",
            },
            REMOTE_ADDR="198.51.100.44",
        )
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(ContactSubmission.objects.count(), 0)

        for idx in range(3):
            ok = self.client.post(
                reverse("about"),
                data={
                    "name": f"User {idx}",
                    "topic": ContactSubmission.Topic.FEEDBACK,
                    "message": "Valid feedback message number " + str(idx),
                },
                REMOTE_ADDR="198.51.100.45",
            )
            self.assertEqual(ok.status_code, 302)

        throttled = self.client.post(
            reverse("about"),
            data={
                "name": "User 4",
                "topic": ContactSubmission.Topic.FEEDBACK,
                "message": "Fourth submission should be rate limited.",
            },
            REMOTE_ADDR="198.51.100.45",
        )
        self.assertEqual(throttled.status_code, 429)
