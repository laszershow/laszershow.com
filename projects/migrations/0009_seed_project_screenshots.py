"""Seed visual screenshots and diagrams for laszershow.com and laszercade (#61)."""
from django.db import migrations


SCREENSHOTS_BY_PROJECT = {
    "laszershow-com": [
        {
            "title": "Site architecture & modules overview",
            "image_url": "/static/laszershow/assets/projects/laszershow-overview.svg",
            "caption": "Neon glass interface unifying laszer//cade, laszer//focus, laszer//lab, and zero-PII metrics.",
            "display_order": 1,
        },
        {
            "title": "$7/mo AWS Lightsail + CloudFront stack",
            "image_url": "/static/laszershow/assets/focus/seven-dollar-stack.svg",
            "caption": "Production architecture running Django, PostgreSQL 16, Caddy HTTPS, and automated S3 backups.",
            "display_order": 2,
        },
    ],
    "laszercade": [
        {
            "title": "Cipher Shift cabinet preview",
            "image_url": "/static/laszershow/assets/arcade/cipher-shift.svg",
            "caption": "Daily word-value deduction puzzle with directional higher/lower tile hints and exact percentile ranking.",
            "display_order": 1,
        },
        {
            "title": "Cipher Score cabinet preview",
            "image_url": "/static/laszershow/assets/arcade/cipher-score.svg",
            "caption": "Word-value optimization puzzle built with color-blind friendly shape and contrast cues.",
            "display_order": 2,
        },
        {
            "title": "Bug Zapper cabinet preview",
            "image_url": "/static/laszershow/assets/arcade/bug-zapper.svg",
            "caption": "Zero-framework HTML5 canvas shooter featuring distinct silhouette targets and arcade scoring.",
            "display_order": 3,
        },
        {
            "title": "Signal Lock & Packet Rush cabinets",
            "image_url": "/static/laszershow/assets/arcade/signal-lock.svg",
            "caption": "Pattern memory and reflex cabinets sharing signed play-token leaderboard verification.",
            "display_order": 4,
        },
    ],
}


def seed_screenshots(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectScreenshot = apps.get_model("projects", "ProjectScreenshot")

    for slug, items in SCREENSHOTS_BY_PROJECT.items():
        project = Project.objects.filter(slug=slug).first()
        if not project:
            continue
        for item in items:
            ProjectScreenshot.objects.get_or_create(
                project=project,
                title=item["title"],
                defaults={
                    "image_url": item["image_url"],
                    "caption": item["caption"],
                    "display_order": item["display_order"],
                },
            )


def unseed_screenshots(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectScreenshot = apps.get_model("projects", "ProjectScreenshot")

    for slug, items in SCREENSHOTS_BY_PROJECT.items():
        project = Project.objects.filter(slug=slug).first()
        if not project:
            continue
        titles = [item["title"] for item in items]
        ProjectScreenshot.objects.filter(project=project, title__in=titles).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0008_alter_projectscreenshot_image_url"),
    ]

    operations = [
        migrations.RunPython(seed_screenshots, unseed_screenshots),
    ]
