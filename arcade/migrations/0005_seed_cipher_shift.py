"""Data migration seeding Cipher Shift, featuring it on home, and ordering cabinets newest-first."""
from django.db import migrations


CIPHER_SHIFT_DEFAULTS = {
    "title": "cipher shift",
    "tagline": (
        "a cipher score spin-off where only your single highest-scoring word counts — "
        "every tile from row 2 onward reveals if it scored higher (▲), lower (▼), or equal (=) to the tile above it."
    ),
    "description": (
        "like cipher score, letters a–z get fresh daily secret point values across 3 separate difficulty ciphers "
        "(easy 1–26 with 2 anchor hints, normal 1–26 pure deduction, and hard -10 to +25 with hidden trap letters).\n"
        "you get 5 unique 5-letter words: every row displays its word total, and from try #2 onward each tile compares "
        "column-wise against the tile directly above it (▲ higher, ▼ lower, = same). instead of summing all 5 words, "
        "only your single highest-scoring peak word goes onto the daily leaderboard."
    ),
    "genre": "Daily Word",
    "controls_hint": "Type 5 unique 5-letter English words + Enter (▲/▼/= clues vs. tile above; highest word counts)",
    "status": "playable",
    "cabinet_template": "arcade/partials/cipher_shift.html",
    "script_path": "laszershow/cipher_shift.js",
    "is_featured": True,
    "is_published": True,
    "display_order": 1,
}

NEWEST_FIRST_ORDER = {
    "cipher-shift": 1,
    "packet-rush": 2,
    "signal-lock": 3,
    "cipher-score": 4,
    "bug-zapper": 5,
}

PREVIOUS_ORDER = {
    "bug-zapper": 1,
    "cipher-score": 2,
    "signal-lock": 3,
    "packet-rush": 4,
}


def seed_cipher_shift(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")

    # Feature Cipher Shift on the home page by default
    ArcadeGame.objects.filter(is_featured=True).exclude(slug="cipher-shift").update(is_featured=False)
    game, created = ArcadeGame.objects.get_or_create(
        slug="cipher-shift",
        defaults=CIPHER_SHIFT_DEFAULTS,
    )
    if not created and not game.is_featured:
        game.is_featured = True
        game.save(update_fields=["is_featured"])

    # Order arcade floor from newest to oldest
    for slug, order in NEWEST_FIRST_ORDER.items():
        ArcadeGame.objects.filter(slug=slug).update(display_order=order)


def unseed_cipher_shift(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    ArcadeGame.objects.filter(slug="cipher-shift").delete()
    for slug, order in PREVIOUS_ORDER.items():
        ArcadeGame.objects.filter(slug=slug).update(display_order=order)
    ArcadeGame.objects.filter(slug="cipher-score").update(is_featured=True)


class Migration(migrations.Migration):
    dependencies = [
        ("arcade", "0004_arcadescore"),
    ]

    operations = [
        migrations.RunPython(seed_cipher_shift, unseed_cipher_shift),
    ]
