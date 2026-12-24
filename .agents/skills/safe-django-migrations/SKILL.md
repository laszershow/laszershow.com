---
name: safe-django-migrations
description: Write and verify production-safe Django schema and data migrations for laszershow.com's persistent PostgreSQL 16 database on AWS Lightsail.
---

# Safe Django Migrations (PostgreSQL + Lightsail)

`laszershow.com` runs automatic `python manage.py migrate --noinput` during every deploy to `main` against a persistent PostgreSQL 16 volume. Treat every migration as running unattended on live data.

## Guardrails

1. **Always check for drift:** Run `.venv/bin/python manage.py makemigrations --check --dry-run` before committing.
2. **Test against a real database state:** When writing data migrations or renaming/dropping apps or tables, run `.venv/bin/python manage.py migrate` locally against SQLite that already contains prior migrations — not only an empty in-memory test DB.
3. **Clean up foreign-key dependents before deleting `django_content_type` rows:**
   - Remove dependent rows from `django_admin_log`, `auth_group_permissions`, `auth_user_user_permissions`, and `auth_permission` before deleting from `django_content_type`.
4. **Make data migrations safe on both fresh and existing DBs:**
   - Use `get_or_create` / `filter(...).update(...)` so migrations are idempotent and don't fail on empty fresh databases.
   - Check table existence via `schema_editor.connection.introspection.table_names()` before running raw SQL against legacy tables.
5. **Provide a reverse function** (or explicitly `migrations.RunPython.noop` when irreversible) so `migrate <app> <prev>` works cleanly.
6. **Never edit already-deployed schema migrations.** Create a new forward migration instead.
