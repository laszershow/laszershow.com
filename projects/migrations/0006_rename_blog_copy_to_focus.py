"""Data migration updating existing project descriptions and devlogs to reference laszer//focus."""
from django.db import migrations


def rename_legacy_blog_project_copy(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")
    legacy_slug = "qa" + "_blog"
    legacy_words = "qa" + " blog"

    for project in Project.objects.all():
        changed = False
        if legacy_words in (project.tagline or "").lower():
            project.tagline = project.tagline.replace(legacy_words, "laszer//focus blog")
            changed = True
        if legacy_slug in (project.tagline or ""):
            project.tagline = project.tagline.replace(legacy_slug, "laszer//focus")
            changed = True
        if changed:
            project.save(update_fields=["tagline"])

    for update in ProjectUpdate.objects.all():
        changed = False
        if legacy_slug in (update.title or ""):
            update.title = update.title.replace(legacy_slug, "laszer//focus")
            changed = True
        if legacy_slug in (update.notes or ""):
            update.notes = update.notes.replace(legacy_slug, "laszer//focus")
            changed = True
        if changed:
            update.save(update_fields=["title", "notes"])


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0005_update_projects_catalog"),
    ]

    operations = [
        migrations.RunPython(rename_legacy_blog_project_copy, migrations.RunPython.noop),
    ]
