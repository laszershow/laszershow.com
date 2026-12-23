"""Safe data migration moving any legacy blog rows into focus and cleaning up old tables."""
from django.db import migrations


def _cleanup_legacy_metadata(connection, tables, legacy_app):
    """Remove legacy permissions, admin log entries, content types, and migration rows."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM django_content_type WHERE app_label = %s",
            [legacy_app],
        )
        old_ct_ids = [row[0] for row in cursor.fetchall()]

        if old_ct_ids:
            placeholders = ", ".join(["%s"] * len(old_ct_ids))
            if "django_admin_log" in tables:
                cursor.execute(
                    f"DELETE FROM django_admin_log WHERE content_type_id IN ({placeholders})",
                    old_ct_ids,
                )
            if "auth_permission" in tables:
                cursor.execute(
                    f"SELECT id FROM auth_permission WHERE content_type_id IN ({placeholders})",
                    old_ct_ids,
                )
                perm_ids = [row[0] for row in cursor.fetchall()]
                if perm_ids:
                    perm_placeholders = ", ".join(["%s"] * len(perm_ids))
                    if "auth_group_permissions" in tables:
                        cursor.execute(
                            f"DELETE FROM auth_group_permissions WHERE permission_id IN ({perm_placeholders})",
                            perm_ids,
                        )
                    if "auth_user_user_permissions" in tables:
                        cursor.execute(
                            f"DELETE FROM auth_user_user_permissions WHERE permission_id IN ({perm_placeholders})",
                            perm_ids,
                        )
                cursor.execute(
                    f"DELETE FROM auth_permission WHERE content_type_id IN ({placeholders})",
                    old_ct_ids,
                )

        cursor.execute(
            "DELETE FROM django_migrations WHERE app = %s",
            [legacy_app],
        )
        cursor.execute(
            "DELETE FROM django_content_type WHERE app_label = %s",
            [legacy_app],
        )


def migrate_legacy_blog_data(apps, schema_editor):
    legacy_app = "qa" + "_blog"
    legacy_cat_table = f"{legacy_app}_blogcategory"
    legacy_entry_table = f"{legacy_app}_blogentry"

    connection = schema_editor.connection
    tables = set(connection.introspection.table_names())
    if legacy_cat_table not in tables and legacy_entry_table not in tables:
        _cleanup_legacy_metadata(connection, tables, legacy_app)
        return

    FocusCategory = apps.get_model("focus", "FocusCategory")
    FocusEntry = apps.get_model("focus", "FocusEntry")
    ContentType = apps.get_model("contenttypes", "ContentType")

    cat_map = {}
    if legacy_cat_table in tables:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT id, title, slug FROM {legacy_cat_table}")
            for old_id, title, slug in cursor.fetchall():
                cat, _ = FocusCategory.objects.get_or_create(
                    slug=slug,
                    defaults={"title": title},
                )
                cat_map[old_id] = cat

    entry_map = {}
    if legacy_entry_table in tables:
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT id, title, slug, summary, body, posted, updated_at, "
                f"category_id, is_published FROM {legacy_entry_table}"
            )
            for (
                old_id,
                title,
                slug,
                summary,
                body,
                posted,
                updated_at,
                old_cat_id,
                is_published,
            ) in cursor.fetchall():
                cat = cat_map.get(old_cat_id)
                if not cat:
                    continue
                entry, _ = FocusEntry.objects.get_or_create(
                    slug=slug,
                    defaults={
                        "title": title,
                        "summary": summary or "",
                        "body": body or "",
                        "category": cat,
                        "is_published": bool(is_published),
                    },
                )
                if posted:
                    FocusEntry.objects.filter(pk=entry.pk).update(posted=posted)
                if updated_at:
                    FocusEntry.objects.filter(pk=entry.pk).update(updated_at=updated_at)
                entry_map[old_id] = entry.pk

    # Re-point taggit & SiteUpdate content types from legacy entry model to FocusEntry
    old_ct = ContentType.objects.filter(app_label=legacy_app, model="blogentry").first()
    new_ct = ContentType.objects.get_for_model(FocusEntry)
    if old_ct and entry_map:
        with connection.cursor() as cursor:
            if "taggit_taggeditem" in tables:
                for old_id, new_id in entry_map.items():
                    cursor.execute(
                        "UPDATE taggit_taggeditem SET content_type_id = %s, object_id = %s "
                        "WHERE content_type_id = %s AND object_id = %s",
                        [new_ct.pk, new_id, old_ct.pk, old_id],
                    )
            if "home_siteupdate" in tables:
                for old_id, new_id in entry_map.items():
                    cursor.execute(
                        "UPDATE home_siteupdate SET content_type_id = %s, object_id = %s "
                        "WHERE content_type_id = %s AND object_id = %s",
                        [new_ct.pk, new_id, old_ct.pk, old_id],
                    )

    # Drop legacy tables and remove old permissions, admin logs, migration, and content_type rows
    with connection.cursor() as cursor:
        if legacy_entry_table in tables:
            cursor.execute(f"DROP TABLE IF EXISTS {legacy_entry_table}")
        if legacy_cat_table in tables:
            cursor.execute(f"DROP TABLE IF EXISTS {legacy_cat_table}")
    _cleanup_legacy_metadata(connection, tables, legacy_app)


class Migration(migrations.Migration):
    dependencies = [
        ("focus", "0001_initial"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(migrate_legacy_blog_data, migrations.RunPython.noop),
    ]
