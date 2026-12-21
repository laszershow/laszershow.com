"""Data migration seeding laszercade as an in-progress arcade project."""
from datetime import date
from django.db import migrations


def seed_laszercade_project(apps, schema_editor):
    Technology = apps.get_model("projects", "Technology")
    Project = apps.get_model("projects", "Project")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")

    tech_items = [
        ("HTML5 Canvas", "html5-canvas"),
        ("JavaScript", "javascript"),
        ("CSS3", "css3"),
    ]
    tech_objs = []
    for name, slug in tech_items:
        tech, _ = Technology.objects.get_or_create(slug=slug, defaults={"name": name})
        tech_objs.append(tech)

    project, created = Project.objects.get_or_create(
        slug="laszercade",
        defaults={
            "title": "laszercade",
            "tagline": (
                "an in-browser neon arcade housing original mini-games and interactive "
                "experiments — starting with bug zapper."
            ),
            "status": "in_progress",
            "goals": "\n".join(
                [
                    "build a dedicated arcade hub on laszershow.com for small, self-contained browser games and interactive applets",
                    "experiment with frontend game loops, input handling, physics, and different web game toolsets beyond django templates",
                    "design every game to be responsive on desktop & mobile touchscreens and readable for color-blind players using distinct shapes and contrast",
                    "eventually support persistent leaderboards, user profiles, and a growing cabinet of playable mini-games",
                ]
            ),
            "architecture_notes": "\n".join(
                [
                    "zero-dependency vanilla javascript and html5 canvas 2d for the first cabinet (bug zapper) with devicepixelratio scaling and localstorage high-score tracking",
                    "structured as its own project/collection so future games can experiment with different toolsets (canvas, webgl, phaser, or wasm) without coupling to the core site backend",
                    "currently previewing bug zapper on the home page while its dedicated arcade space is being designed",
                ]
            ),
            "learnings": "\n".join(
                [
                    "requestanimationframe delta-time loops keep bug speed, lasers, and difficulty curves consistent across 60hz and 120hz screens",
                    "pairing distinct silhouettes (circles, diamonds, hexagons) with high-contrast neon outlines keeps fast gameplay readable without relying on color alone",
                    "translating pointer and touch events accurately across responsive canvas sizes is essential for crisp mobile play",
                ]
            ),
            "live_url": "https://laszershow.com/#bug-zapper-canvas",
            "repo_url": "https://github.com/laszershow/laszershow.com",
            "is_featured": False,
            "is_published": True,
            "display_order": 2,
        },
    )

    project.technologies.add(*tech_objs)

    if created:
        ProjectUpdate.objects.create(
            project=project,
            date=date(2026, 12, 19),
            version="v0.1.0",
            title="shipped first playable cabinet: bug zapper",
            notes=(
                "launched the initial html5 canvas laser arcade game on the home page "
                "while planning the dedicated laszercade hub."
            ),
        )


def unseed_laszercade_project(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    Project.objects.filter(slug="laszercade").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0002_seed_laszershow_project"),
    ]

    operations = [
        migrations.RunPython(seed_laszercade_project, unseed_laszercade_project),
    ]
