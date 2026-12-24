"""Tests for zero-PII daily analytics counters, middleware, event API, and summary polling."""
from datetime import date, timedelta
import json

from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from analytics.models import ActiveVisitorBucket, DailyMetric


class ZeroPIIAnalyticsTests(TestCase):
    def test_daily_metric_record_normalizes_and_aggregates(self):
        today = timezone.localdate()
        old_day = today - timedelta(days=45)

        DailyMetric.record(DailyMetric.EventType.PAGEVIEW, "/?utm_source=test#top", event_date=today)
        DailyMetric.record(DailyMetric.EventType.PAGEVIEW, "/", event_date=today)
        DailyMetric.record(DailyMetric.EventType.PAGEVIEW, "/", event_date=old_day, increment=5)
        DailyMetric.record(DailyMetric.EventType.GAME_START, "bug_zapper", event_date=today, increment=3)
        DailyMetric.record(DailyMetric.EventType.GAME_OVER, "bug_zapper", event_date=today, increment=2)
        DailyMetric.record(DailyMetric.EventType.FEED_LOAD_MORE, "home", event_date=today)
        DailyMetric.record(DailyMetric.EventType.OUTBOUND_CLICK, "github.com", event_date=today)

        summary = DailyMetric.get_public_summary(days=30)
        self.assertEqual(summary["total_pageviews"], 7)
        self.assertEqual(summary["recent_pageviews"], 2)
        self.assertEqual(summary["games_started"], 3)
        self.assertEqual(summary["games_completed"], 2)
        self.assertEqual(summary["feed_load_more"], 1)
        self.assertEqual(summary["outbound_clicks"], 1)
        self.assertEqual(summary["top_pages"], [{"path": "/", "views": 7}])
        self.assertEqual(summary["tracking_since"], old_day.isoformat())

    def test_pageview_middleware_counts_public_html_and_ignores_bots_and_internal_routes(self):
        # Public HTML pageview is recorded without setting cookies
        resp = self.client.get(reverse("home"), HTTP_USER_AGENT="Mozilla/5.0")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.cookies), 0)

        # Bot request is ignored
        self.client.get(reverse("home"), HTTP_USER_AGENT="Googlebot/2.1 (+http://www.google.com/bot.html)")
        # Health check, summary JSON, and 404s are ignored
        self.client.get(reverse("health_check"), HTTP_USER_AGENT="Mozilla/5.0")
        self.client.get(reverse("analytics_summary"), HTTP_USER_AGENT="Mozilla/5.0")
        self.client.get("/does-not-exist/", HTTP_USER_AGENT="Mozilla/5.0")

        metrics = list(DailyMetric.objects.filter(event_type=DailyMetric.EventType.PAGEVIEW))
        self.assertEqual(len(metrics), 1)
        self.assertEqual(metrics[0].target, "/")
        self.assertEqual(metrics[0].count, 1)

    def test_event_endpoint_validates_allowlist_origin_and_records(self):
        url = reverse("analytics_record_event")

        ok_resp = self.client.post(
            url,
            data=json.dumps({"event_type": "game_start", "target": "bug_zapper"}),
            content_type="application/json",
            HTTP_USER_AGENT="Mozilla/5.0",
        )
        self.assertEqual(ok_resp.status_code, 202)
        self.assertEqual(ok_resp.json(), {"recorded": True})

        # Disallowed event type (client cannot spoof pageviews or arbitrary types)
        bad_event = self.client.post(
            url,
            data=json.dumps({"event_type": "pageview", "target": "/"}),
            content_type="application/json",
        )
        self.assertEqual(bad_event.status_code, 400)

        # Invalid target containing spaces / PII-like characters
        bad_target = self.client.post(
            url,
            data=json.dumps({"event_type": "outbound_click", "target": "user@example.com"}),
            content_type="application/json",
        )
        self.assertEqual(bad_target.status_code, 400)

        # Cross-origin rejected
        cross_origin = self.client.post(
            url,
            data=json.dumps({"event_type": "game_start", "target": "bug_zapper"}),
            content_type="application/json",
            HTTP_ORIGIN="https://evil.example.com",
        )
        self.assertEqual(cross_origin.status_code, 403)

        self.assertEqual(
            DailyMetric.objects.get(event_type="game_start", target="bug_zapper").count,
            1,
        )

    def test_summary_endpoint_and_project_page_telemetry_card(self):
        DailyMetric.record(DailyMetric.EventType.GAME_START, "bug_zapper", increment=4)

        summary_resp = self.client.get(reverse("analytics_summary"))
        self.assertEqual(summary_resp.status_code, 200)
        self.assertIn("max-age=60", summary_resp.get("Cache-Control", ""))
        data = summary_resp.json()
        self.assertEqual(data["games_started"], 4)

        project_resp = self.client.get("/projects/laszershow-com/")
        self.assertEqual(project_resp.status_code, 200)
        self.assertContains(project_resp, "live site stats (zero-pii):")
        self.assertContains(project_resp, "arcade game runs")
        self.assertNotContains(project_resp, "bug zapper runs")
        self.assertContains(project_resp, 'href="/metrics/"')
        self.assertContains(project_resp, 'id="stats-refresh-btn"')
        self.assertContains(project_resp, 'id="stat-dau"')
        self.assertContains(project_resp, 'id="stat-mau"')
        self.assertContains(project_resp, 'id="stat-yau"')
        self.assertContains(project_resp, "/analytics/summary/")

    def test_metrics_page_renders_dau_mau_yau_and_all_game_breakdown(self):
        today = timezone.localdate()
        DailyMetric.record(DailyMetric.EventType.PAGEVIEW, "/", event_date=today, increment=5)
        DailyMetric.record(DailyMetric.EventType.GAME_START, "cipher_shift", event_date=today, increment=6)
        DailyMetric.record(DailyMetric.EventType.GAME_OVER, "cipher_shift", event_date=today, increment=3)
        DailyMetric.record(DailyMetric.EventType.GAME_START, "bug_zapper", event_date=today, increment=2)

        summary = DailyMetric.get_public_summary(days=30)
        self.assertEqual(summary["games_started"], 8)
        self.assertEqual(len(summary["daily_pageviews"]), 14)
        self.assertEqual(summary["games_breakdown"][0]["game"], "cipher_shift")
        self.assertEqual(summary["games_breakdown"][0]["completion_rate"], 50)
        self.assertEqual(summary["games_breakdown"][1]["game"], "bug_zapper")

        resp = self.client.get(reverse("metrics"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "daily active (dau)")
        self.assertContains(resp, "monthly active (mau)")
        self.assertContains(resp, "yearly active (yau)")
        self.assertContains(resp, "arcade game runs")
        self.assertContains(resp, "cipher shift")
        self.assertContains(resp, "bug zapper")
        self.assertContains(resp, "metrics.js")
        self.assertNotContains(resp, 'style="height:')
        self.assertNotContains(resp, 'style="width:')

    def test_active_visitor_buckets_track_dau_mau_yau_without_pii(self):
        factory = RequestFactory()
        day1 = date(2026, 12, 10)
        day2 = date(2026, 12, 24)
        month_prev = date(2026, 11, 15)

        req_alice = factory.get("/", REMOTE_ADDR="203.0.113.10", HTTP_USER_AGENT="AliceBrowser/1.0")
        req_bob = factory.get("/", REMOTE_ADDR="203.0.113.20", HTTP_USER_AGENT="BobBrowser/1.0")

        # Alice visits in Nov, on Dec 10, and twice on Dec 24; Bob visits on Dec 24
        ActiveVisitorBucket.record_visit(req_alice, event_date=month_prev)
        ActiveVisitorBucket.record_visit(req_alice, event_date=day1)
        ActiveVisitorBucket.record_visit(req_alice, event_date=day2)
        ActiveVisitorBucket.record_visit(req_alice, event_date=day2)
        ActiveVisitorBucket.record_visit(req_bob, event_date=day2)

        counts_day2 = ActiveVisitorBucket.get_active_counts(ref_date=day2)
        self.assertEqual(counts_day2, {"dau": 2, "mau": 2, "yau": 2})

        counts_day1 = ActiveVisitorBucket.get_active_counts(ref_date=day1)
        self.assertEqual(counts_day1, {"dau": 1, "mau": 2, "yau": 2})

        # Ensure raw IP and User-Agent are never persisted in stored hashes
        stored_hashes = list(ActiveVisitorBucket.objects.values_list("visitor_hash", flat=True))
        for h in stored_hashes:
            self.assertNotIn("203.0.113", h)
            self.assertNotIn("Alice", h)
            self.assertNotIn("Bob", h)
        # Daily/monthly/yearly hashes for the same visitor must differ
        day2_hashes = set(
            ActiveVisitorBucket.objects.filter(period_key__startswith="2026").values_list("visitor_hash", flat=True)
        )
        self.assertGreaterEqual(len(day2_hashes), 5)
