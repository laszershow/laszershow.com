"""Data migration seeding retroactive launch and milestone updates for laszershow.com."""
from datetime import datetime, timezone

from django.db import migrations


SEEDED_UPDATES = [
    {
        "title": "added the \"what's new\" site updates feed",
        "summary": (
            "launched a unified home-page activity feed for new blog posts, projects, "
            "games, site updates, and future photo galleries — with major cards, compact "
            "minor changelog rows, and load-more pagination."
        ),
        "category": "site",
        "significance": "major",
        "url": "",
        "link_label": "",
        "published_at": datetime(2026, 12, 21, 5, 30, tzinfo=timezone.utc),
    },
    {
        "title": "laszer//focus engine is live & repo went public (v1.3.0)",
        "summary": (
            "wired up the database-backed laszer//focus blog with category & tag filtering and draft support, "
            "refreshed the tinted glass panes, and opened up the repository with contributing & security docs."
        ),
        "category": "blog",
        "significance": "major",
        "url": "/focus/",
        "link_label": "visit laszer//focus",
        "published_at": datetime(2026, 12, 21, 1, 11, tzinfo=timezone.utc),
    },
    {
        "title": "mobile backdrop lock & rainbow chevron menu (v1.2.1)",
        "summary": (
            "locked the laser backdrop to 100lvh to stop mobile address-bar jumps, boosted "
            "project title contrast, and added the rainbow chevron nav icon."
        ),
        "category": "site",
        "significance": "minor",
        "url": "/projects/laszershow-com/",
        "link_label": "",
        "published_at": datetime(2026, 12, 20, 23, 35, tzinfo=timezone.utc),
    },
    {
        "title": "launched database-backed projects showcase (v1.2.0)",
        "summary": (
            "added a full projects showcase with technology stack filters, screenshot lightboxes, "
            "goals, architecture notes, learnings, and per-project devlogs — kicking off with laszershow.com."
        ),
        "category": "project",
        "significance": "major",
        "url": "/projects/",
        "link_label": "browse projects",
        "published_at": datetime(2026, 12, 20, 2, 30, tzinfo=timezone.utc),
    },
    {
        "title": "tuned cdn cache headers & desktop alignment (v1.1.1)",
        "summary": (
            "configured s3 + cloudfront cache headers for instant browser refreshes and aligned "
            "desktop hero and content grids."
        ),
        "category": "site",
        "significance": "minor",
        "url": "/projects/laszershow-com/",
        "link_label": "",
        "published_at": datetime(2026, 12, 19, 18, 46, tzinfo=timezone.utc),
    },
    {
        "title": "first mini-game: bug zapper! (v1.1.0)",
        "summary": (
            "built a touch-friendly html5 canvas laser arcade game right on the home page with "
            "color-blind friendly enemy shapes: standard bugs, zig-zagging flaky bugs, and 2-hit p0 blockers."
        ),
        "category": "game",
        "significance": "major",
        "url": "/#bug-zapper-canvas",
        "link_label": "play bug zapper",
        "published_at": datetime(2026, 12, 19, 18, 35, tzinfo=timezone.utc),
    },
    {
        "title": "launched dedicated /about/ page (v1.1.0)",
        "summary": (
            "moved site background and creator notes off the landing page onto their own dedicated page."
        ),
        "category": "site",
        "significance": "minor",
        "url": "/about/",
        "link_label": "",
        "published_at": datetime(2026, 12, 19, 18, 30, tzinfo=timezone.utc),
    },
    {
        "title": "laszershow.com v1.0.0 relaunch",
        "summary": (
            "rebuilt the site from scratch on django 4.2, docker compose, persistent postgresql 16, "
            "caddy 2 auto-https, aws lightsail, and s3 + cloudfront cdn — backed by automated ci/cd deploys."
        ),
        "category": "site",
        "significance": "major",
        "url": "/projects/laszershow-com/",
        "link_label": "see the build",
        "published_at": datetime(2026, 12, 19, 17, 56, tzinfo=timezone.utc),
    },
]


def seed_initial_updates(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    for item in SEEDED_UPDATES:
        SiteUpdate.objects.get_or_create(
            title=item["title"],
            published_at=item["published_at"],
            defaults={
                "summary": item["summary"],
                "category": item["category"],
                "significance": item["significance"],
                "url": item["url"],
                "link_label": item["link_label"],
                "is_published": True,
                "is_pinned": False,
            },
        )


def unseed_initial_updates(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    titles = [item["title"] for item in SEEDED_UPDATES]
    SiteUpdate.objects.filter(title__in=titles).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("home", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_initial_updates, unseed_initial_updates),
    ]
