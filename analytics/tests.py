"""Tests for zero-PII daily analytics counters, middleware, event API, summary, and QA telemetry."""
from datetime import date, timedelta
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from analytics.models import ActiveVisitorBucket, DailyMetric, TestCaseFailure, TestRun
from scripts import report_test_run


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

        project_resp = self.client.get("/lab/laszershow-com/")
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


class QaTelemetryTests(TestCase):
    @override_settings(TEST_TELEMETRY_TOKEN="")
    def test_ingest_returns_503_when_token_unconfigured(self):
        resp = self.client.post(
            reverse("api_record_test_run"),
            data=json.dumps({"suite": "unit", "status": "passed"}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 503)

    @override_settings(TEST_TELEMETRY_TOKEN="secret-telemetry-token")
    def test_ingest_auth_validation_pruning_and_dashboard(self):
        url = reverse("api_record_test_run")

        # Missing token -> 401
        resp_missing = self.client.post(
            url,
            data=json.dumps({"suite": "unit", "status": "passed"}),
            content_type="application/json",
        )
        self.assertEqual(resp_missing.status_code, 401)

        # Wrong token -> 403
        resp_bad = self.client.post(
            url,
            data=json.dumps({"suite": "unit", "status": "passed"}),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer wrong-token",
        )
        self.assertEqual(resp_bad.status_code, 403)

        # Invalid suite -> 400
        resp_invalid = self.client.post(
            url,
            data=json.dumps({"suite": "bogus", "status": "passed"}),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer secret-telemetry-token",
        )
        self.assertEqual(resp_invalid.status_code, 400)

        # Seed an old failure (>90 days) to verify automatic pruning on ingest
        old_run = TestRun.objects.create(
            suite=TestRun.Suite.UNIT,
            status=TestRun.Status.FAILED,
            passed=99,
            failed=1,
            total=100,
            ran_at=timezone.now() - timedelta(days=120),
        )
        TestCaseFailure.objects.create(
            run=old_run,
            test_name="legacy::test_old",
            category="AssertionError",
        )

        # Valid failing Playwright run
        resp_fail = self.client.post(
            url,
            data=json.dumps({
                "suite": "playwright-e2e",
                "status": "failed",
                "commit_sha": "abc1234567890",
                "branch": "feat/test",
                "pr_number": 105,
                "passed": 5,
                "failed": 1,
                "skipped": 0,
                "total": 6,
                "duration_seconds": 14.2,
                "workflow_url": "https://github.com/laszershow/laszershow.com/actions/runs/1",
                "failures": [
                    {
                        "test_name": "tests/e2e/test_smoke.py::test_navbar",
                        "duration_seconds": 5.1,
                        "category": "TimeoutError",
                    }
                ],
            }),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer secret-telemetry-token",
        )
        self.assertEqual(resp_fail.status_code, 201)
        # Old >90d failure row pruned, recent failure retained
        self.assertFalse(TestCaseFailure.objects.filter(test_name="legacy::test_old").exists())
        self.assertTrue(TestCaseFailure.objects.filter(test_name="tests/e2e/test_smoke.py::test_navbar").exists())

        # Valid passing unit + nightly smoke runs
        for payload in (
            {
                "suite": "unit",
                "status": "passed",
                "commit_sha": "def5678",
                "passed": 115,
                "failed": 0,
                "skipped": 4,
                "total": 119,
                "duration_seconds": 1.4,
                "coverage_pct": 91.2,
            },
            {
                "suite": "prod-smoke",
                "status": "passed",
                "commit_sha": "def5678",
                "passed": 6,
                "failed": 0,
                "total": 6,
                "duration_seconds": 12.8,
            },
        ):
            r = self.client.post(
                url,
                data=json.dumps(payload),
                content_type="application/json",
                HTTP_AUTHORIZATION="Bearer secret-telemetry-token",
            )
            self.assertEqual(r.status_code, 201)

        summary = TestRun.get_public_dashboard_summary()
        self.assertEqual(summary["total_runs"], 4)
        self.assertEqual(summary["green_streak"], 2)
        self.assertEqual(summary["latest_coverage_pct"], 91.2)
        self.assertEqual(summary["latest_nightly"].status, TestRun.Status.PASSED)
        self.assertEqual(summary["top_failures"][0]["test_name"], "tests/e2e/test_smoke.py::test_navbar")
        self.assertEqual(len(summary["coverage_daily"]), 7)
        self.assertEqual(summary["coverage_daily"][-1]["value"], 91.2)
        self.assertLessEqual(len(summary["recent_runs"]), 15)

        dash_resp = self.client.get(reverse("qa_metrics"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "laszer//pulse")
        self.assertContains(dash_resp, "91.2%")
        self.assertContains(dash_resp, "tests/e2e/test_smoke.py::test_navbar")
        self.assertNotContains(dash_resp, 'style="height:')

    def test_reporter_script_parses_junit_coverage_and_dry_runs(self):
        junit_xml = """<?xml version="1.0" encoding="utf-8"?>
<testsuites>
  <testsuite name="pytest" tests="3" errors="0" failures="1" skipped="1" time="4.25">
    <testcase classname="tests.e2e.test_smoke" name="test_ok" time="1.1"/>
    <testcase classname="tests.e2e.test_smoke" name="test_skip" time="0.0"><skipped/></testcase>
    <testcase classname="tests.e2e.test_smoke" name="test_boom" time="3.15">
      <failure type="playwright.TimeoutError" message="timed out">stack trace omitted</failure>
    </testcase>
  </testsuite>
</testsuites>
"""
        cov_json = json.dumps({"totals": {"percent_covered": 91.456}})

        with tempfile.TemporaryDirectory() as tmpdir:
            xml_path = Path(tmpdir) / "junit.xml"
            cov_path = Path(tmpdir) / "coverage.json"
            xml_path.write_text(junit_xml, encoding="utf-8")
            cov_path.write_text(cov_json, encoding="utf-8")

            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                rc = report_test_run.main([
                    "--suite", "unit",
                    "--junitxml", str(xml_path),
                    "--coverage-json", str(cov_path),
                    "--commit-sha", "abc1234",
                    "--branch", "main",
                    "--dry-run",
                ])
            self.assertEqual(rc, 0)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["suite"], "unit")
            self.assertEqual(payload["status"], "failed")
            self.assertEqual(payload["total"], 3)
            self.assertEqual(payload["passed"], 1)
            self.assertEqual(payload["failed"], 1)
            self.assertEqual(payload["skipped"], 1)
            self.assertEqual(payload["coverage_pct"], 91.46)
            self.assertEqual(payload["failures"][0]["category"], "TimeoutError")
            self.assertNotIn("stack trace", json.dumps(payload))


class BufferedPageViewTests(TestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        DailyMetric.objects.all().delete()
        ActiveVisitorBucket.objects.all().delete()

    @override_settings(ANALYTICS_BUFFER_ENABLED=True, ANALYTICS_FLUSH_INTERVAL_SECONDS=0)
    def test_buffered_pageviews_avoid_sync_db_writes_and_flush_accurately(self):
        from django.core.management import call_command

        # Two requests from visitor A, one from visitor B -> zero DB writes yet
        for ip in ("198.51.100.1", "198.51.100.1", "198.51.100.2"):
            resp = self.client.get(
                reverse("about"),
                REMOTE_ADDR=ip,
                HTTP_USER_AGENT="Mozilla/5.0",
            )
            self.assertEqual(resp.status_code, 200)

        self.assertEqual(DailyMetric.objects.count(), 0)
        self.assertEqual(ActiveVisitorBucket.objects.count(), 0)

        # Management command flushes buffered counters and deduplicated visitor hashes
        out = io.StringIO()
        call_command("flush_analytics", stdout=out)
        self.assertIn("Flushed 3 pageview(s)", out.getvalue())

        metric = DailyMetric.objects.get(event_type=DailyMetric.EventType.PAGEVIEW, target="/about/")
        self.assertEqual(metric.count, 3)

        counts = ActiveVisitorBucket.get_active_counts()
        self.assertEqual(counts["dau"], 2)
        self.assertEqual(counts["mau"], 2)
        self.assertEqual(counts["yau"], 2)


class QaTelemetrySyncTests(TestCase):
    """Verify public /metrics/qa/export/ endpoint and idempotent sync_qa_telemetry command."""

    def test_qa_metrics_export_returns_recent_runs_and_failures(self):
        run = TestRun.objects.create(
            suite=TestRun.Suite.PLAYWRIGHT_E2E,
            status=TestRun.Status.FAILED,
            commit_sha="deadbeef1234",
            branch="main",
            pr_number=170,
            passed=5,
            failed=1,
            skipped=0,
            total=6,
            duration_seconds=18.5,
        )
        TestCaseFailure.objects.create(
            run=run,
            test_name="tests/e2e/test_smoke.py::test_navbar",
            duration_seconds=3.4,
            category="TimeoutError",
        )

        resp = self.client.get(reverse("qa_metrics_export") + "?limit=10")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["runs"][0]["commit_sha"], "deadbeef1234")
        self.assertEqual(len(data["runs"][0]["failures"]), 1)
        self.assertEqual(data["runs"][0]["failures"][0]["category"], "TimeoutError")

    def test_sync_qa_telemetry_seed_is_idempotent(self):
        from django.core.management import call_command

        out1 = io.StringIO()
        call_command("sync_qa_telemetry", "--seed", stdout=out1)
        first_count = TestRun.objects.count()
        self.assertGreaterEqual(first_count, 15)
        self.assertIn("Seeded", out1.getvalue())

        out2 = io.StringIO()
        call_command("sync_qa_telemetry", "--seed", stdout=out2)
        self.assertEqual(TestRun.objects.count(), first_count)
        self.assertIn("Seeded 0 offline QA run(s)", out2.getvalue())
