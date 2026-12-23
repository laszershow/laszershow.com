"""Data migration announcing Cipher Shift on the homepage updates feed."""
from datetime import datetime, timezone

from django.db import migrations

UPDATE_TITLE = "new laszer//cade cabinet: cipher shift!"
UPDATE_TIME = datetime(2026, 12, 22, 18, 0, tzinfo=timezone.utc)


def seed_cipher_shift_update(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    SiteUpdate.objects.get_or_create(
        title=UPDATE_TITLE,
        published_at=UPDATE_TIME,
        defaults={
            "summary": (
                "cabinet #05 is live in laszer//cade! cipher shift is a daily cipher score spin-off "
                "where each tile compares higher (▲), lower (▼), or equal (=) to the tile above it — "
                "and only your single highest-scoring peak word counts on the daily board."
            ),
            "category": "game",
            "significance": "major",
            "url": "/laszercade/cipher-shift/",
            "link_label": "play cipher shift",
            "is_published": True,
            "is_pinned": False,
        },
    )


def unseed_cipher_shift_update(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    SiteUpdate.objects.filter(title=UPDATE_TITLE).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("home", "0003_seed_laszercade_launch_update"),
    ]

    operations = [
        migrations.RunPython(seed_cipher_shift_update, unseed_cipher_shift_update),
    ]
