"""Data migration updating Cipher Shift cabinet copy to reflect hierarchy tracker on all difficulties."""
from django.db import migrations


def update_cipher_shift_hard_copy(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    ArcadeGame.objects.filter(slug="cipher-shift").update(
        description=(
            "Letters A–Z get fresh daily secret point values from 1 to 26 across 3 separate difficulty ciphers "
            "(Easy: 4 anchor hints, Normal: 2 anchor hints, Hard: 0 anchor hints — all with the live discovered hierarchy tracker).\n"
            "You get 5 unique 5-letter words: every row displays its word total, exact dictionary percentile rank, "
            "and column-wise shift clues (▲ higher, ▼ lower, = same vs. the tile directly above). "
            "Only your single highest-scoring peak word goes onto the daily leaderboard."
        )
    )


class Migration(migrations.Migration):
    dependencies = [
        ("arcade", "0008_refresh_cipher_shift_seed"),
    ]

    operations = [
        migrations.RunPython(update_cipher_shift_hard_copy, migrations.RunPython.noop),
    ]
