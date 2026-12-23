"""Data migration updating existing homepage SiteUpdate rows from the legacy blog name to laszer//focus."""
from django.db import migrations


def rename_legacy_blog_updates(apps, schema_editor):
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    legacy = "qa" + "_blog"

    for item in SiteUpdate.objects.all():
        changed = False
        if legacy in (item.title or ""):
            item.title = item.title.replace(legacy, "laszer//focus")
            changed = True
        if legacy in (item.summary or ""):
            item.summary = item.summary.replace(legacy, "laszer//focus")
            changed = True
        if (item.url or "").startswith(f"/{legacy}/"):
            item.url = item.url.replace(f"/{legacy}/", "/focus/", 1)
            changed = True
        if legacy in (item.link_label or ""):
            item.link_label = item.link_label.replace(legacy, "laszer//focus")
            changed = True
        if changed:
            item.save(update_fields=["title", "summary", "url", "link_label"])


class Migration(migrations.Migration):
    dependencies = [
        ("home", "0004_seed_cipher_shift_update"),
    ]

    operations = [
        migrations.RunPython(rename_legacy_blog_updates, migrations.RunPython.noop),
    ]
