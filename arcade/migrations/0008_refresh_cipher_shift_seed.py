"""Bump Cipher Shift daily_seed_revision to immediately rotate today's letter values."""
from django.db import migrations


def refresh_cipher_shift_seed(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    ArcadeGame.objects.filter(slug="cipher-shift", daily_seed_revision=0).update(
        daily_seed_revision=1
    )


def revert_cipher_shift_seed(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    ArcadeGame.objects.filter(slug="cipher-shift", daily_seed_revision=1).update(
        daily_seed_revision=0
    )


class Migration(migrations.Migration):

    dependencies = [
        ("arcade", "0007_arcadegame_daily_seed_revision"),
    ]

    operations = [
        migrations.RunPython(refresh_cipher_shift_seed, revert_cipher_shift_seed),
    ]
