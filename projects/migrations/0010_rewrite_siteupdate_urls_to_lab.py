"""Rewrite existing SiteUpdate links from /projects/ to /lab/."""
from django.db import migrations


def rewrite_to_lab(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    for update in SiteUpdate.objects.filter(url__startswith="/projects/"):
        update.url = "/lab/" + update.url[len("/projects/"):]
        update.save(update_fields=["url"])


def rewrite_to_projects(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    for update in SiteUpdate.objects.filter(url__startswith="/lab/"):
        update.url = "/projects/" + update.url[len("/lab/"):]
        update.save(update_fields=["url"])


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0009_seed_project_screenshots"),
        ("home", "0002_seed_initial_updates"),
    ]

    operations = [
        migrations.RunPython(rewrite_to_lab, rewrite_to_projects),
    ]
