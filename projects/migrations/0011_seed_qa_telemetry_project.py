"""Seed the laszer//pulse QA test telemetry project in laszer//lab (#106)."""
from datetime import date, datetime, timezone
from django.db import migrations


def seed_laszer_pulse(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    Technology = apps.get_model("projects", "Technology")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")
    SiteUpdate = apps.get_model("home", "SiteUpdate")

    project, _ = Project.objects.get_or_create(
        slug="laszer-pulse",
        defaults={
            "title": "laszer//pulse",
            "tagline": "Historical CI unit, coverage, and nightly Playwright E2E smoke telemetry running live on laszershow.com.",
            "status": "active",
            "goals": "\n".join([
                "Persist automated test runs across Django unit tests, CI Playwright E2E checks, and nightly production smoke runs.",
                "Surface pass rates, coverage floor trends, E2E run durations, and recurring failure hotspots publicly on the site.",
                "Run zero-touch nightly smoke checks against production while supporting local IDE dry-runs via Invoke.",
            ]),
            "architecture_notes": "\n".join([
                "Backed by PostgreSQL TestRun and TestCaseFailure models with automatic 90-day pruning of per-case failure rows.",
                "Ingests JUnit XML and coverage.json via a stdlib Python reporter authenticated with a constant-time Bearer token.",
                "Never stores or exposes raw stack traces or environment variables; public dashboard renders CSP-safe neon-glass charts.",
            ]),
            "learnings": "\n".join([
                "Keeping Playwright in a dedicated requirements-dev.txt keeps the production Docker image lean while gating every PR in CI.",
                "Dry-run reporter tooling lets you validate JUnit parsing and payload shape locally in your IDE before touching production.",
            ]),
            "live_url": "https://laszershow.com/metrics/qa/",
            "repo_url": "https://github.com/laszershow/laszershow.com",
            "is_featured": False,
            "is_published": True,
            "display_order": 4,
        },
    )

    tech_specs = [
        ("Playwright", "playwright"),
        ("Pytest", "pytest"),
        ("Django", "django"),
        ("PostgreSQL", "postgresql"),
        ("GitHub Actions", "github-actions"),
    ]
    tech_objs = []
    for name, slug in tech_specs:
        tech, _ = Technology.objects.get_or_create(slug=slug, defaults={"name": name})
        tech_objs.append(tech)
    project.technologies.add(*tech_objs)

    ProjectUpdate.objects.get_or_create(
        project=project,
        version="v0.1.0",
        defaults={
            "date": date(2026, 12, 24),
            "title": "Initial QA telemetry pipeline & nightly prod smoke workflow",
            "notes": (
                "Launched TestRun ingestion API, /metrics/qa/ public dashboard, "
                "nightly production Playwright smoke workflow, and inv local.smoke-dry-run."
            ),
        },
    )

    SiteUpdate.objects.get_or_create(
        url="/metrics/qa/",
        defaults={
            "title": "laszer//pulse — live QA test telemetry dashboard",
            "summary": (
                "Added historical CI unit, coverage, and nightly Playwright E2E smoke test tracking "
                "with a public neon-glass dashboard and local IDE dry-run tooling."
            ),
            "category": "project",
            "significance": "major",
            "published_at": datetime(2026, 12, 24, 21, 0, tzinfo=timezone.utc),
            "is_published": True,
        },
    )


def unseed_laszer_pulse(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    Project.objects.filter(slug="laszer-pulse").delete()
    SiteUpdate.objects.filter(url="/metrics/qa/").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0010_rewrite_siteupdate_urls_to_lab"),
        ("home", "0002_seed_initial_updates"),
    ]

    operations = [
        migrations.RunPython(seed_laszer_pulse, unseed_laszer_pulse),
    ]
