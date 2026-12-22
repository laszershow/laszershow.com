"""Data migration seeding Bug Zapper as the initial laszer//cade cabinet."""
from django.db import migrations


def seed_bug_zapper(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    ArcadeGame.objects.get_or_create(
        slug="bug-zapper",
        defaults={
            "title": "bug zapper",
            "tagline": (
                "defend the prod line against incoming standard bugs, zig-zagging flaky bugs, "
                "and 2-hit p0 blockers before they ship."
            ),
            "description": (
                "tap or click anywhere on the grid to fire the turret laser and build your streak multiplier.\n"
                "designed with distinct enemy silhouettes (circles, diamonds, and hexagons) so the action "
                "stays readable for color-blind players on both desktop and mobile screens."
            ),
            "genre": "Laser Defense",
            "controls_hint": "Tap or click anywhere on the grid to fire",
            "status": "playable",
            "cabinet_template": "arcade/partials/bug_zapper.html",
            "script_path": "laszershow/bug_zapper.js",
            "is_featured": True,
            "is_published": True,
            "display_order": 1,
        },
    )


def unseed_bug_zapper(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    ArcadeGame.objects.filter(slug="bug-zapper").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("arcade", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_bug_zapper, unseed_bug_zapper),
    ]
