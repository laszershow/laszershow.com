"""Data migration seeding Cipher Score, Signal Lock, and Packet Rush into laszer//cade."""
from django.db import migrations


ADDITIONAL_GAMES = [
    {
        "slug": "cipher-score",
        "title": "cipher score",
        "tagline": (
            "every day, letters a–z get secret point values across 3 separate difficulty ciphers. "
            "submit 5 unique 5-letter words to maximize your combined score — only word totals are shown until try #5."
        ),
        "description": (
            "choose easy (1–26 with 2 anchor hints), normal (1–26 pure deduction), or hard "
            "(-10 to +25 with hidden negative trap letters). each difficulty generates its own separate daily cipher.\n"
            "repeat words are disabled, while repeated letters inside a word are fair game — deduce the jackpot "
            "letters across your 5 tries, then unlock the full a–z point table, share your card, and claim the daily leaderboard."
        ),
        "genre": "Daily Word",
        "controls_hint": "Type 5 unique 5-letter English words + Enter (3 separate ciphers/day)",
        "status": "playable",
        "cabinet_template": "arcade/partials/cipher_score.html",
        "script_path": "laszershow/cipher_score.js",
        "is_featured": True,
        "is_published": True,
        "display_order": 2,
    },
    {
        "slug": "signal-lock",
        "title": "signal lock",
        "tagline": (
            "watch and repeat escalating geometric synth sequences across 4 distinct shapes "
            "and optional web audio tones — in endless or daily signal mode."
        ),
        "description": (
            "each pad combines a unique shape (circle, triangle, square, diamond), key number (1–4), "
            "and synth pitch so play stays crisp with or without sound or color.\n"
            "tempo ramps up every 3 rounds in endless mode, or test yourself on the shared daily signal."
        ),
        "genre": "Memory Synth",
        "controls_hint": "Tap pads or press keys 1–4 (toggle sound anytime)",
        "status": "playable",
        "cabinet_template": "arcade/partials/signal_lock.html",
        "script_path": "laszershow/signal_lock.js",
        "is_featured": False,
        "is_published": True,
        "display_order": 3,
    },
    {
        "slug": "packet-rush",
        "title": "packet rush",
        "tagline": (
            "steer a neon data packet across 3 high-speed lanes, dodging firewall x-blocks "
            "and scooping up bonus data bits as clock speed climbs."
        ),
        "description": (
            "stay alive as long as possible while grabbing yellow diamond bits (+25 pts each). "
            "every firewall wave leaves at least one open lane — react fast as the clock climbs toward 2.7x."
        ),
        "genre": "Lane Dodger",
        "controls_hint": "Arrow keys, A/D, tap any lane, or swipe left/right",
        "status": "playable",
        "cabinet_template": "arcade/partials/packet_rush.html",
        "script_path": "laszershow/packet_rush.js",
        "is_featured": False,
        "is_published": True,
        "display_order": 4,
    },
]


def seed_additional_games(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    # Feature Cipher Score on the home page by default (easy to rotate via is_featured in admin)
    ArcadeGame.objects.filter(slug="bug-zapper").update(is_featured=False)
    for item in ADDITIONAL_GAMES:
        slug = item["slug"]
        defaults = {k: v for k, v in item.items() if k != "slug"}
        ArcadeGame.objects.get_or_create(slug=slug, defaults=defaults)


def unseed_additional_games(apps, schema_editor):
    ArcadeGame = apps.get_model("arcade", "ArcadeGame")
    slugs = [item["slug"] for item in ADDITIONAL_GAMES]
    ArcadeGame.objects.filter(slug__in=slugs).delete()
    ArcadeGame.objects.filter(slug="bug-zapper").update(is_featured=True)


class Migration(migrations.Migration):
    dependencies = [
        ("arcade", "0002_seed_bug_zapper"),
    ]

    operations = [
        migrations.RunPython(seed_additional_games, unseed_additional_games),
    ]
