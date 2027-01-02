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


class FocusCommentTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from django.core.cache import cache

        cache.clear()
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice_qa", password="Str0ngPass!99")
        self.bob = User.objects.create_user(username="bob_dev", password="Str0ngPass!99")
        self.entry = FocusEntry.objects.get(slug="the-currency-of-qa")

    def test_guest_sees_login_cta_and_cannot_post(self):
        resp = self.client.get(self.entry.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "log in to comment")

        post_resp = self.client.post(
            reverse("focus_create_comment", kwargs={"slug": self.entry.slug}),
            data={"body": "Guest attempt"},
        )
        self.assertEqual(post_resp.status_code, 302)
        self.assertIn("/accounts/login/", post_resp["Location"])

    def test_authenticated_comment_reply_escaping_moderation_and_delete(self):
        from focus.models import BlogComment

        self.client.force_login(self.alice)
        create_url = reverse("focus_create_comment", kwargs={"slug": self.entry.slug})

        # Post comment containing HTML to verify strict escaping
        r1 = self.client.post(create_url, data={"body": "Great post <script>alert(1)</script>!"})
        self.assertEqual(r1.status_code, 302)
        root_comment = BlogComment.objects.get(author=self.alice)

        # Bob replies to Alice
        self.client.force_login(self.bob)
        r2 = self.client.post(create_url, data={"body": "Totally agree.", "parent_id": str(root_comment.pk)})
        self.assertEqual(r2.status_code, 302)
        reply = BlogComment.objects.get(author=self.bob)
        self.assertEqual(reply.parent, root_comment)

        # Page renders escaped HTML and both comments
        page = self.client.get(self.entry.get_absolute_url())
        self.assertContains(page, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(page, "<script>alert(1)</script>")
        self.assertContains(page, "Totally agree.")

        # Bob cannot delete Alice's comment -> 403
        forbid = self.client.post(reverse("focus_delete_comment", kwargs={"comment_id": root_comment.pk}))
        self.assertEqual(forbid.status_code, 403)

        # Unapproved comment is hidden
        root_comment.is_approved = False
        root_comment.save(update_fields=["is_approved"])
        hidden_page = self.client.get(self.entry.get_absolute_url())
        self.assertNotContains(hidden_page, "Great post")

        # Bob deletes his own reply
        ok_del = self.client.post(reverse("focus_delete_comment", kwargs={"comment_id": reply.pk}))
        self.assertEqual(ok_del.status_code, 302)
        reply.refresh_from_db()
        self.assertTrue(reply.is_deleted)

    def test_comment_rate_limit_returns_429(self):
        self.client.force_login(self.alice)
        create_url = reverse("focus_create_comment", kwargs={"slug": self.entry.slug})
        for i in range(5):
            r = self.client.post(create_url, data={"body": f"Comment number {i}"})
            self.assertEqual(r.status_code, 302)

        throttled = self.client.post(create_url, data={"body": "One too many"})
        self.assertEqual(throttled.status_code, 429)


class FocusScheduledPublishingTests(TestCase):
    def setUp(self):
        from datetime import timedelta
        from django.contrib.auth import get_user_model
        from django.utils import timezone

        User = get_user_model()
        self.staff = User.objects.create_superuser(
            username="sched_admin",
            email="sched@example.com",
            password="Str0ngPassword!123",
        )
        self.future_cat = FocusCategory.objects.create(title="Future Drops", slug="future-drops")
        self.future_at = timezone.now() + timedelta(days=5)
        self.scheduled = FocusEntry.objects.create(
            title="Next Wednesday Deep Dive",
            slug="next-wednesday-deep-dive",
            summary="Queued for Wednesday.",
            body="Scheduled body text.",
            category=self.future_cat,
            is_published=True,
            published_at=self.future_at,
        )
        self.scheduled.tags.add("wednesday")

    def test_scheduled_post_hidden_from_public_and_sitemap_but_visible_to_staff(self):
        self.assertEqual(self.scheduled.status_label, "Scheduled")

        # Hidden from index, category/tag filters, and sitemap
        idx = self.client.get(reverse("focus"))
        self.assertNotContains(idx, "Next Wednesday Deep Dive")
        self.assertNotContains(idx, "Future Drops")

        tag_resp = self.client.get(reverse("focus") + "?tag=wednesday")
        self.assertNotContains(tag_resp, "Next Wednesday Deep Dive")

        sitemap_resp = self.client.get("/sitemap.xml")
        self.assertNotContains(sitemap_resp, "next-wednesday-deep-dive")

        # Anonymous visitor gets 404 on detail URL
        anon_detail = self.client.get(self.scheduled.get_absolute_url())
        self.assertEqual(anon_detail.status_code, 404)

        # Staff user can preview scheduled post before release
        self.client.force_login(self.staff)
        staff_detail = self.client.get(self.scheduled.get_absolute_url())
        self.assertEqual(staff_detail.status_code, 200)
        self.assertContains(staff_detail, "Next Wednesday Deep Dive")
        self.assertContains(staff_detail, "staff preview (scheduled)")

    def test_next_wednesday_release_helper_and_admin_action_syncs_feed(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from django.contrib.admin.sites import AdminSite
        from django.contrib.messages.storage.fallback import FallbackStorage
        from django.test import RequestFactory
        from focus.admin import FocusEntryAdmin
        from focus.models import PACIFIC_TZ, next_wednesday_release
        from home.models import SiteUpdate

        # On a Wednesday AFTER 9:00 AM PT, next_wednesday_release must jump 7 days ahead
        wed_afternoon = datetime(2026, 12, 30, 10, 30, tzinfo=PACIFIC_TZ)  # Dec 30 2026 is Wednesday
        target = next_wednesday_release(reference=wed_afternoon)
        target_pt = target.astimezone(PACIFIC_TZ)
        self.assertEqual(target_pt.weekday(), 2)
        self.assertEqual((target_pt.hour, target_pt.minute), (9, 0))
        self.assertEqual(target_pt.date().isoformat(), "2027-01-06")

        # On a Tuesday, next_wednesday_release picks tomorrow at 9:00 AM PT
        tue_evening = datetime(2026, 12, 29, 18, 0, tzinfo=PACIFIC_TZ)
        next_day = next_wednesday_release(reference=tue_evening).astimezone(PACIFIC_TZ)
        self.assertEqual(next_day.date().isoformat(), "2026-12-30")
        self.assertEqual(next_day.tzinfo, PACIFIC_TZ)

        # Admin action schedules post and syncs linked SiteUpdate.published_at
        linked = SiteUpdate.sync_from_source(
            self.scheduled,
            SiteUpdate.Significance.MAJOR,
            category=SiteUpdate.Category.BLOG,
            title=self.scheduled.title,
            summary=self.scheduled.summary,
            url=self.scheduled.get_absolute_url(),
            is_published=True,
            published_at=self.scheduled.published_at,
        )
        req = RequestFactory().post("/admin/")
        req.user = self.staff
        req.session = {}
        req._messages = FallbackStorage(req)

        admin_inst = FocusEntryAdmin(FocusEntry, AdminSite())
        admin_inst.schedule_next_wednesday(req, FocusEntry.objects.filter(pk=self.scheduled.pk))

        self.scheduled.refresh_from_db()
        linked.refresh_from_db()
        self.assertEqual(self.scheduled.published_at, linked.published_at)
        self.assertEqual(self.scheduled.published_at.astimezone(ZoneInfo("America/Los_Angeles")).weekday(), 2)


class FocusMarkdownAndReadingTimeTests(TestCase):
    def setUp(self):
        self.category = FocusCategory.objects.create(title="Engineering", slug="engineering")

    def test_markdown_renders_code_highlighting_tables_and_strips_xss(self):
        md = (
            "## Heading Two\n\n"
            "Paragraph with [safe link](https://laszershow.com) and "
            "[bad link](javascript:alert(1)).\n\n"
            "<script>alert('xss')</script>\n"
            '<img src="https://example.com/a.png" onerror="alert(1)" alt="ok">\n\n'
            "```python\ndef hello(name):\n    return f'hi {name}'\n```\n\n"
            "| Col A | Col B |\n| --- | --- |\n| 1 | 2 |\n"
        )
        entry = FocusEntry.objects.create(
            title="Markdown Deep Dive",
            slug="markdown-deep-dive",
            body=md,
            category=self.category,
            is_published=True,
        )

        html = entry.body_html
        self.assertIn("<h2>Heading Two</h2>", html)
        self.assertIn("codehilite", html)
        self.assertIn("<table>", html)
        self.assertIn('href="https://laszershow.com"', html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("onerror=", html)
        self.assertNotIn("javascript:", html)

        detail = self.client.get(entry.get_absolute_url())
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "<h2>Heading Two</h2>")
        self.assertContains(detail, "1 min read")
        self.assertNotContains(detail, "<script>alert")

    def test_reading_time_scales_with_word_count(self):
        long_entry = FocusEntry.objects.create(
            title="Long Read",
            slug="long-read",
            body=" ".join(["testing"] * 450),
            category=self.category,
            is_published=True,
        )
        self.assertEqual(long_entry.reading_time_minutes, 3)


class FocusSearchPaginationNavAndRssTests(TestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone

        self.cat = FocusCategory.objects.create(title="QA Notes", slug="qa-notes")
        now = timezone.now()
        self.entries = []
        for idx in range(10):
            entry = FocusEntry.objects.create(
                title=f"QA Dispatch #{idx + 1}",
                slug=f"qa-dispatch-{idx + 1}",
                summary=f"Summary about selenium-free testing #{idx + 1}",
                body=f"Detailed notes for dispatch #{idx + 1}.",
                category=self.cat,
                is_published=True,
                published_at=now - timedelta(hours=10 - idx),
            )
            self.entries.append(entry)

        self.draft = FocusEntry.objects.create(
            title="Secret Draft Post",
            slug="secret-draft-post",
            body="Do not leak.",
            category=self.cat,
            is_published=False,
        )
        self.future = FocusEntry.objects.create(
            title="Future Wednesday Post",
            slug="future-wednesday-post",
            body="Not live yet.",
            category=self.cat,
            is_published=True,
            published_at=now + timedelta(days=4),
        )

    def test_search_and_pagination_preserve_query_params(self):
        page1 = self.client.get(reverse("focus") + "?category=qa-notes&q=Dispatch")
        self.assertEqual(page1.status_code, 200)
        self.assertContains(page1, "QA Dispatch #10")
        self.assertContains(page1, "page 1 of 2")
        self.assertContains(page1, "category=qa-notes")
        self.assertContains(page1, "q=Dispatch")
        self.assertContains(page1, "page=2")
        self.assertNotContains(page1, "Secret Draft Post")
        self.assertNotContains(page1, "Future Wednesday Post")

        page2 = self.client.get(reverse("focus") + "?category=qa-notes&q=Dispatch&page=2")
        self.assertEqual(page2.status_code, 200)
        self.assertContains(page2, "QA Dispatch #1")
        self.assertContains(page2, "page 2 of 2")

    def test_next_and_previous_post_navigation_on_detail_page(self):
        middle = self.entries[5]  # QA Dispatch #6
        resp = self.client.get(middle.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "previous post")
        self.assertContains(resp, "QA Dispatch #5")
        self.assertContains(resp, "next post")
        self.assertContains(resp, "QA Dispatch #7")
        self.assertNotContains(resp, "Future Wednesday Post")

    def test_rss_feeds_are_valid_xml_and_exclude_drafts_and_scheduled(self):
        import xml.etree.ElementTree as ET

        focus_feed = self.client.get(reverse("focus_feed"))
        self.assertEqual(focus_feed.status_code, 200)
        focus_xml = focus_feed.content.decode("utf-8")
        root = ET.fromstring(focus_xml)
        self.assertEqual(root.tag, "rss")
        self.assertIn("QA Dispatch #10", focus_xml)
        self.assertNotIn("Secret Draft Post", focus_xml)
        self.assertNotIn("Future Wednesday Post", focus_xml)

        site_feed = self.client.get(reverse("site_feed"))
        self.assertEqual(site_feed.status_code, 200)
        site_root = ET.fromstring(site_feed.content.decode("utf-8"))
        self.assertEqual(site_root.tag, "rss")

        home_resp = self.client.get(reverse("home"))
        self.assertContains(home_resp, 'type="application/rss+xml"')
        self.assertContains(home_resp, reverse("focus_feed"))
        self.assertContains(home_resp, reverse("site_feed"))


class FocusAdminStudioTests(TestCase):
    """Verify #167: staff Markdown preview, hero_src fallback, and open-Wednesday scheduling."""

    def setUp(self):
        from django.contrib.auth import get_user_model

        UserModel = get_user_model()
        self.category = FocusCategory.objects.create(title="Studio", slug="studio")
        self.user = UserModel.objects.create_user(username="reader1", password="Password123!")
        self.staff = UserModel.objects.create_user(
            username="editor1",
            password="Password123!",
            is_staff=True,
            is_superuser=True,
        )

    def test_markdown_preview_requires_staff_and_renders_markdown(self):
        url = reverse("focus_markdown_preview")

        # Anonymous -> 403
        resp_anon = self.client.post(url, {"body": "## Hello **world**"})
        self.assertEqual(resp_anon.status_code, 403)

        # Non-staff user -> 403
        self.client.force_login(self.user)
        resp_user = self.client.post(url, {"body": "## Hello **world**"})
        self.assertEqual(resp_user.status_code, 403)

        # Staff user -> 200 with sanitized HTML + word count + reading time
        self.client.force_login(self.staff)
        resp_staff = self.client.post(
            url,
            data='{"body": "## Hello **world**\\n\\n<script>alert(1)</script>"}',
            content_type="application/json",
        )
        self.assertEqual(resp_staff.status_code, 200)
        data = resp_staff.json()
        self.assertIn("<h2>Hello <strong>world</strong></h2>", data["html"])
        self.assertNotIn("<script>", data["html"])
        self.assertGreaterEqual(data["word_count"], 3)
        self.assertEqual(data["reading_time_minutes"], 1)

    def test_next_open_wednesday_skips_booked_wednesdays(self):
        from datetime import datetime, timezone as dt_tz
        from focus.models import next_open_wednesday_release, next_wednesday_release

        # Reference: Tuesday 2027-02-02 10:00 PT -> first Wednesday is 2027-02-03 17:00 UTC
        ref = datetime(2027, 2, 2, 18, 0, tzinfo=dt_tz.utc)
        first_wed = next_wednesday_release(reference=ref)
        FocusEntry.objects.create(
            title="Booked Wed 1",
            slug="booked-wed-1",
            body="Booked slot.",
            category=self.category,
            is_published=True,
            published_at=first_wed,
        )

        open_wed = next_open_wednesday_release(reference=ref)
        self.assertEqual((open_wed - first_wed).days, 7)

    def test_hero_src_fallback_and_asset_markdown_snippet(self):
        from focus.models import FocusAsset

        static_entry = FocusEntry.objects.create(
            title="Static Hero Post",
            slug="static-hero-post",
            body="Body text.",
            category=self.category,
            hero_image="laszershow/assets/focus/currency-of-qa.svg",
        )
        self.assertIn("currency-of-qa.svg", static_entry.hero_src)

        empty_entry = FocusEntry.objects.create(
            title="No Hero Post",
            slug="no-hero-post",
            body="Body text.",
            category=self.category,
        )
        self.assertEqual(empty_entry.hero_src, "")

        asset = FocusAsset(title="Diagram", alt_text="My diagram")
        self.assertEqual(asset.markdown_snippet, "")

    def test_admin_subdomain_focus_change_page_preview_and_favicon(self):
        from django.test import override_settings

        entry = FocusEntry.objects.create(
            title="Admin Subdomain Entry",
            slug="admin-subdomain-entry",
            body="## Testing admin subdomain",
            category=self.category,
            is_published=True,
        )
        self.client.force_login(self.staff)
        with override_settings(
            ADMIN_SUBDOMAIN_HOST="admin.laszershow.com",
            ALLOWED_HOSTS=["admin.laszershow.com", "testserver"],
        ):
            change_resp = self.client.get(
                f"/focus/focusentry/{entry.pk}/change/",
                HTTP_HOST="admin.laszershow.com",
            )
            self.assertEqual(change_resp.status_code, 200)
            self.assertContains(change_resp, "/focus/admin-preview/")
            self.assertContains(change_resp, "https://laszershow.com/focus/admin-subdomain-entry/")

            preview_resp = self.client.post(
                "/focus/admin-preview/",
                data='{"body": "**Live on subdomain**"}',
                content_type="application/json",
                HTTP_HOST="admin.laszershow.com",
            )
            self.assertEqual(preview_resp.status_code, 200)
            self.assertIn("<strong>Live on subdomain</strong>", preview_resp.json()["html"])

            fav_resp = self.client.get("/favicon.ico", HTTP_HOST="admin.laszershow.com")
            self.assertEqual(fav_resp.status_code, 302)
            self.assertIn("favicon.svg", fav_resp["Location"])
