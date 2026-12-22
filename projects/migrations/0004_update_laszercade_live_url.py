"""Data migration pointing the laszercade project at the new /laszercade/ hub."""
from datetime import date
from django.db import migrations


def update_laszercade_project(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")

    project = Project.objects.filter(slug="laszercade").first()
    if not project:
        return

    project.live_url = "https://laszershow.com/laszercade/"
    project.save(update_fields=["live_url"])

    ProjectUpdate.objects.get_or_create(
        project=project,
        version="v0.2.0",
        defaults={
            "date": date(2026, 12, 21),
            "title": "launched laszer//cade at /laszercade/ with 4 playable cabinets",
            "notes": (
                "built a dedicated django app and retro cabinet floor for laszer//cade with bug zapper, "
                "cipher score (daily server-scored 5-letter word puzzle with easy/normal/hard modes), "
                "signal lock (web audio memory synth), and packet rush (3-lane canvas dodger)."
            ),
        },
    )


def revert_laszercade_project(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")

    project = Project.objects.filter(slug="laszercade").first()
    if not project:
        return

    project.live_url = "https://laszershow.com/#bug-zapper-canvas"
    project.save(update_fields=["live_url"])
    ProjectUpdate.objects.filter(project=project, version="v0.2.0").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0003_seed_laszercade_project"),
    ]

    operations = [
        migrations.RunPython(update_laszercade_project, revert_laszercade_project),
    ]
