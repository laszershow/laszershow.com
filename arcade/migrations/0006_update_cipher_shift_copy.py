"""Data migration updating Cipher Shift cabinet copy for 1-26 values and rebalanced hints."""
from django.db import migrations


def update_cipher_shift_copy(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    ArcadeGame.objects.filter(slug="cipher-shift").update(
        description=(
            "Letters A–Z get fresh daily secret point values from 1 to 26 across 3 separate difficulty ciphers "
            "(Easy: 4 anchor hints + hierarchy tracker, Normal: 2 anchor hints + hierarchy tracker, Hard: 0 hints).\n"
            "You get 5 unique 5-letter words: every row displays its word total, exact dictionary percentile rank, "
            "and column-wise shift clues (▲ higher, ▼ lower, = same vs. the tile directly above). "
            "Only your single highest-scoring peak word goes onto the daily leaderboard."
        )
    )


class Migration(migrations.Migration):
    dependencies = [
        ("arcade", "0005_seed_cipher_shift"),
    ]

    operations = [
        migrations.RunPython(update_cipher_shift_copy, migrations.RunPython.noop),
    ]
