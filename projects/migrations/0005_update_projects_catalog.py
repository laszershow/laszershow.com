"""Data migration updating laszercade and laszershow.com project details and devlogs."""
from datetime import date
from django.db import migrations


def update_projects_catalog(apps, schema_editor):
    Technology = apps.get_model("projects", "Technology")
    Project = apps.get_model("projects", "Project")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")

    # 1. Refresh laszercade project with all 5 playable cabinets & leaderboards
    laszercade = Project.objects.filter(slug="laszercade").first()
    if laszercade:
        laszercade.tagline = (
            "an in-browser neon arcade housing 5 original playable cabinets — bug zapper, "
            "cipher score, cipher shift, signal lock, and packet rush — with daily & all-time leaderboards."
        )
        laszercade.goals = "\n".join(
            [
                "build a dedicated arcade hub on laszershow.com for bite-sized, original browser games and daily word puzzles",
                "experiment with diverse frontend & backend game loops — html5 canvas action, web audio memory synths, and server-verified daily ciphers",
                "design every cabinet for responsive desktop & mobile play with color-blind friendly shapes, arrows, and high-contrast outlines",
                "provide zero-pii daily and all-time high-score leaderboards using fun guest callsigns today and ready for user accounts tomorrow",
            ]
        )
        laszercade.architecture_notes = "\n".join(
            [
                "dedicated django arcade app backed by postgresql models (arcadegame & arcadescore) with a retro cabinet lobby and per-game detail pages",
                "client-side cabinets run zero-dependency vanilla javascript: bug zapper & packet rush on devicepixelratio-scaled html5 canvas 2d, and signal lock on the web audio api",
                "daily word puzzles (cipher score & cipher shift) run deterministic sha-256 seeded server-side engines across 3 separate difficulty ciphers per day so letter values stay secret until try #5",
                "high-score leaderboards issue zero-pii retro callsigns (e.g. neon-fox-42) stored in localstorage and automatically switch to registered usernames once accounts launch",
            ]
        )
        laszercade.learnings = "\n".join(
            [
                "requestanimationframe delta-time loops keep canvas action games smooth and consistent across 60hz and 120hz displays",
                "pairing distinct shapes, arrows (▲/▼/=), and border patterns with high-contrast neon outlines makes fast games and word puzzles fully readable without relying on color alone",
                "deterministic date+game+difficulty hashing lets multiple daily puzzles share a dictionary while keeping completely independent daily ciphers without cron jobs",
                "server-side scoring for daily word puzzles prevents client inspection leaks while keeping api payloads tiny and fast",
            ]
        )
        laszercade.save(
            update_fields=["tagline", "goals", "architecture_notes", "learnings"]
        )

        extra_techs = [
            ("Django 4.2", "django"),
            ("PostgreSQL 16", "postgresql"),
            ("Web Audio API", "web-audio-api"),
        ]
        for name, slug in extra_techs:
            tech, _ = Technology.objects.get_or_create(slug=slug, defaults={"name": name})
            laszercade.technologies.add(tech)

        ProjectUpdate.objects.get_or_create(
            project=laszercade,
            version="v0.3.0",
            defaults={
                "date": date(2026, 12, 22),
                "title": "shipped 5th cabinet (cipher shift) & expanded daily leaderboards",
                "notes": (
                    "added cipher shift — a peak-word cipher score spin-off where each tile from row 2 onward "
                    "compares column-wise against the tile above it (▲ higher, ▼ lower, = equal) and only your "
                    "single highest-scoring word counts on the daily board — bringing laszer//cade to 5 playable games."
                ),
            },
        )

    # 2. Bring laszershow.com project devlog up to date with recent site releases
    site_project = Project.objects.filter(slug="laszershow-com").first()
    if site_project:
        site_project.tagline = (
            "this very site — a django portfolio, laszer//focus blog, zero-pii analytics sandbox, and 5-cabinet neon arcade "
            "deployed with docker compose on aws lightsail and cloudfront."
        )
        site_project.save(update_fields=["tagline"])

        site_updates = [
            (
                "v1.7.0",
                date(2026, 12, 22),
                "added cipher shift as the 5th laszer//cade cabinet",
                (
                    "launched cipher shift with column-wise tile shift clues (▲/▼/=), peak-word-only daily scoring, "
                    "spoiler-free arrow share cards, and updated the projects showcase."
                ),
            ),
            (
                "v1.6.0",
                date(2026, 12, 21),
                "launched laszer//cade hub with 4 playable games & high-score leaderboards",
                (
                    "built the dedicated /laszercade/ arcade app with bug zapper, cipher score, signal lock, "
                    "packet rush, and zero-pii daily/all-time leaderboards."
                ),
            ),
            (
                "v1.5.0",
                date(2026, 12, 21),
                "added zero-pii daily analytics, legal pages & adsense groundwork",
                (
                    "shipped cookie-free aggregate daily counters (/analytics/summary/), privacy policy, "
                    "terms of use, and dormant google adsense configuration."
                ),
            ),
            (
                "v1.4.0",
                date(2026, 12, 21),
                "launched homepage \"what's new\" activity feed & laszer//focus engine",
                (
                    "added a unified major/minor homepage feed with ajax load-more pagination, admin auto-sync "
                    "for blog posts and projects, and the database-backed laszer//focus engine."
                ),
            ),
        ]
        for version, update_date, title, notes in site_updates:
            ProjectUpdate.objects.get_or_create(
                project=site_project,
                version=version,
                defaults={
                    "date": update_date,
                    "title": title,
                    "notes": notes,
                },
            )


def revert_projects_catalog(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")

    laszercade = Project.objects.filter(slug="laszercade").first()
    if laszercade:
        ProjectUpdate.objects.filter(project=laszercade, version="v0.3.0").delete()

    site_project = Project.objects.filter(slug="laszershow-com").first()
    if site_project:
        ProjectUpdate.objects.filter(
            project=site_project,
            version__in=["v1.4.0", "v1.5.0", "v1.6.0", "v1.7.0"],
        ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0004_update_laszercade_live_url"),
    ]

    operations = [
        migrations.RunPython(update_projects_catalog, revert_projects_catalog),
    ]
