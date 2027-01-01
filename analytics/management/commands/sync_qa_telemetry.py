"""Sync recent public QA test telemetry from production (or offline sample seed) into local dev."""
from datetime import timedelta
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from analytics.models import TestCaseFailure, TestRun

DEFAULT_BASE_URL = "https://laszershow.com"


def build_offline_seed_runs(now=None) -> list[dict]:
    """Generate deterministic local sample QA telemetry runs for offline development."""
    anchor = (now or timezone.now()).replace(minute=0, second=0, microsecond=0)
    runs: list[dict] = []
    for day_offset in range(6, -1, -1):
        day_ts = anchor - timedelta(days=day_offset)
        sha = f"seed{day_offset:02d}a1b2c3"
        # Daily unit & coverage run
        runs.append(
            {
                "suite": TestRun.Suite.UNIT,
                "status": TestRun.Status.PASSED,
                "commit_sha": sha,
                "branch": "main",
                "pr_number": 160 + (6 - day_offset),
                "passed": 155 + (6 - day_offset),
                "failed": 0,
                "skipped": 20,
                "total": 175 + (6 - day_offset),
                "duration_seconds": round(7.8 + (day_offset * 0.15), 2),
                "coverage_pct": round(89.6 + ((6 - day_offset) * 0.12), 2),
                "workflow_url": "",
                "ran_at": (day_ts + timedelta(hours=1)).isoformat(),
                "failures": [],
            }
        )
        # Playwright E2E run (include 1 realistic historical failure on day_offset == 3)
        is_flaky = day_offset == 3
        runs.append(
            {
                "suite": TestRun.Suite.PLAYWRIGHT_E2E,
                "status": TestRun.Status.FAILED if is_flaky else TestRun.Status.PASSED,
                "commit_sha": sha,
                "branch": "main",
                "pr_number": 160 + (6 - day_offset),
                "passed": 5 if is_flaky else 6,
                "failed": 1 if is_flaky else 0,
                "skipped": 0,
                "total": 6,
                "duration_seconds": 19.4 if is_flaky else 17.2,
                "coverage_pct": None,
                "workflow_url": "",
                "ran_at": (day_ts + timedelta(hours=1, minutes=5)).isoformat(),
                "failures": [
                    {
                        "test_name": "tests/e2e/test_smoke.py::test_mobile_navbar_toggle_opens_and_closes",
                        "duration_seconds": 4.2,
                        "category": "TimeoutError",
                    }
                ]
                if is_flaky
                else [],
            }
        )
        # Nightly prod smoke
        runs.append(
            {
                "suite": TestRun.Suite.PROD_SMOKE,
                "status": TestRun.Status.PASSED,
                "commit_sha": sha,
                "branch": "main",
                "pr_number": None,
                "passed": 6,
                "failed": 0,
                "skipped": 0,
                "total": 6,
                "duration_seconds": 14.5,
                "coverage_pct": None,
                "workflow_url": "",
                "ran_at": (day_ts + timedelta(hours=6)).isoformat(),
                "failures": [],
            }
        )
    return runs


def import_runs_payload(runs: list[dict]) -> tuple[int, int]:
    """Idempotently import TestRun dicts into the local DB. Returns (created, skipped)."""
    valid_suites = {choice for choice, _ in TestRun.Suite.choices}
    valid_statuses = {choice for choice, _ in TestRun.Status.choices}
    created_count = 0
    skipped_count = 0

    for item in runs:
        if not isinstance(item, dict):
            continue
        suite = str(item.get("suite", "")).strip().lower()
        status = str(item.get("status", "")).strip().lower()
        if suite not in valid_suites or status not in valid_statuses:
            continue

        ran_at = parse_datetime(str(item.get("ran_at", "")))
        if ran_at is None:
            continue
        if timezone.is_naive(ran_at):
            ran_at = timezone.make_aware(ran_at, timezone.utc)

        commit_sha = str(item.get("commit_sha", "")).strip()[:40]

        exists = TestRun.objects.filter(
            suite=suite,
            commit_sha=commit_sha,
            ran_at=ran_at,
        ).exists()
        if exists:
            skipped_count += 1
            continue

        run = TestRun.objects.create(
            suite=suite,
            status=status,
            commit_sha=commit_sha,
            branch=str(item.get("branch", "")).strip()[:120],
            pr_number=item.get("pr_number") or None,
            passed=max(0, int(item.get("passed") or 0)),
            failed=max(0, int(item.get("failed") or 0)),
            skipped=max(0, int(item.get("skipped") or 0)),
            total=max(0, int(item.get("total") or 0)),
            duration_seconds=max(0.0, float(item.get("duration_seconds") or 0.0)),
            coverage_pct=(
                round(float(item["coverage_pct"]), 2)
                if item.get("coverage_pct") is not None
                else None
            ),
            workflow_url=str(item.get("workflow_url", "")).strip()[:200],
            ran_at=ran_at,
        )

        raw_failures = item.get("failures") or []
        failure_rows = [
            TestCaseFailure(
                run=run,
                test_name=str(f.get("test_name", "")).strip()[:240],
                duration_seconds=max(0.0, float(f.get("duration_seconds") or 0.0)),
                category=str(f.get("category", "")).strip()[:80],
            )
            for f in raw_failures
            if isinstance(f, dict) and str(f.get("test_name", "")).strip()
        ]
        if failure_rows:
            TestCaseFailure.objects.bulk_create(failure_rows)

        created_count += 1

    return created_count, skipped_count


class Command(BaseCommand):
    help = "Sync recent public QA TestRun telemetry from production (or offline --seed) into local dev."

    def add_arguments(self, parser):
        parser.add_argument(
            "--base-url",
            default=DEFAULT_BASE_URL,
            help=f"Remote base URL to fetch /metrics/qa/export/ from (default: {DEFAULT_BASE_URL}).",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=30,
            help="Maximum number of recent runs to fetch (1-50, default: 30).",
        )
        parser.add_argument(
            "--seed",
            action="store_true",
            help="Populate deterministic local sample runs offline without contacting production.",
        )

    def handle(self, *args, **options):
        if options["seed"]:
            runs = build_offline_seed_runs()
            created, skipped = import_runs_payload(runs)
            self.stdout.write(
                self.style.SUCCESS(
                    f"Seeded {created} offline QA run(s) ({skipped} already present)."
                )
            )
            return

        base_url = options["base_url"].rstrip("/")
        limit = max(1, min(50, int(options["limit"])))
        url = f"{base_url}/metrics/qa/export/?limit={limit}"

        req = Request(url, headers={"User-Agent": "laszershow-monitoring-sync/1.0"})
        try:
            with urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise CommandError(
                f"Failed to fetch QA telemetry from {url}: {exc}\n"
                "Tip: pass --seed for offline sample data."
            ) from exc

        runs = data.get("runs") if isinstance(data, dict) else None
        if not isinstance(runs, list):
            raise CommandError(f"Unexpected payload from {url}: expected JSON object with 'runs' list.")

        created, skipped = import_runs_payload(runs)
        self.stdout.write(
            self.style.SUCCESS(
                f"Synced {created} QA run(s) from {base_url} ({skipped} already present)."
            )
        )
