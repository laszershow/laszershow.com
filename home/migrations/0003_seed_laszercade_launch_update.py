"""Data migration adding the laszer//cade hub launch to the homepage updates feed."""
from datetime import datetime, timezone

from django.db import migrations

LAUNCH_TITLE = "opened laszer//cade — the new games hub"
LAUNCH_TIME = datetime(2026, 12, 21, 20, 0, tzinfo=timezone.utc)


def seed_laszercade_launch(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    SiteUpdate.objects.get_or_create(
        title=LAUNCH_TITLE,
        published_at=LAUNCH_TIME,
        defaults={
            "summary": (
                "laszer//cade now has its own retro-styled arcade floor and cabinet pages — "
                "kicking off with bug zapper and room to grow for new mini-games."
            ),
            "category": "game",
            "significance": "major",
            "url": "/laszercade/",
            "link_label": "enter laszer//cade",
            "is_published": True,
            "is_pinned": False,
        },
    )


def unseed_laszercade_launch(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    SiteUpdate.objects.filter(title=LAUNCH_TITLE).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("home", "0002_seed_initial_updates"),
    ]

    operations = [
        migrations.RunPython(seed_laszercade_launch, unseed_laszercade_launch),
    ]
