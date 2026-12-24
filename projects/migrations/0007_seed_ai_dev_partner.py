"""Data migration seeding the ai dev partner project and homepage feed announcement."""
from datetime import date, datetime, timezone
from django.db import migrations


def seed_ai_dev_partner(apps, schema_editor):
    Technology = apps.get_model("projects", "Technology")
    Project = apps.get_model("projects", "Project")
    ProjectLink = apps.get_model("projects", "ProjectLink")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    ContentType = apps.get_model("contenttypes", "ContentType")

    tech_items = [
        ("AI Agents", "ai-agents"),
        ("GitHub Actions", "github-actions"),
        ("Django 4.2", "django"),
        ("Markdown", "markdown"),
    ]
    tech_objs = []
    for name, slug in tech_items:
        tech, _ = Technology.objects.get_or_create(slug=slug, defaults={"name": name})
        tech_objs.append(tech)

    project, created = Project.objects.get_or_create(
        slug="ai-dev-partner",
        defaults={
            "title": "ai dev partner",
            "tagline": (
                "A documented workflow for pairing with AI coding agents on a live production site — "
                "built around scoped GitHub issues, version-controlled skills, and strict truthfulness."
            ),
            "status": "active",
            "goals": "\n".join([
                "Plan work into detailed, implementation-ready GitHub issues upfront to reduce token and compute overhead later.",
                "Codify repeatable guardrails as small, focused skills under .agents/skills/ instead of repeating prompt instructions.",
                "Enforce strict truthfulness and zero-slop communication: separate verified facts from assumptions and unknowns.",
                "Keep every AI-assisted change verifiable with automated Django checks, migration tests, strict SVG XML checks, and PR reviews.",
            ]),
            "architecture_notes": "\n".join([
                "Design doc and working notes live in docs/ai-dev-partner.md directly inside the repository.",
                "Four version-controlled skills under .agents/skills/: no-slop-truth, laszershow-issue-to-pr, laszershow-ui-and-a11y, and safe-django-migrations.",
                "Issues in GitHub Project #1 carry Priority (P0/P1/P2) and Size (S/M/L) metadata so sessions can pick up work immediately.",
            ]),
            "learnings": "\n".join([
                "Testing app-rename migrations against an existing local DB caught a real auth_permission foreign-key constraint error before it reached production PostgreSQL.",
                "Standalone SVG assets are parsed as strict XML — an HTML named entity (&rarr;) broke image rendering until replaced with Unicode and guarded by an automated test.",
                "Short, single-purpose skill files are easier to maintain and load selectively than giant monolithic prompt templates.",
            ]),
            "live_url": "https://github.com/laszershow/laszershow.com/blob/main/docs/ai-dev-partner.md",
            "repo_url": "https://github.com/laszershow/laszershow.com/tree/main/.agents/skills",
            "is_featured": False,
            "is_published": True,
            "display_order": 3,
        },
    )
    project.technologies.add(*tech_objs)

    if created:
        ProjectLink.objects.bulk_create([
            ProjectLink(
                project=project,
                label="design doc",
                url="https://github.com/laszershow/laszershow.com/blob/main/docs/ai-dev-partner.md",
                display_order=1,
            ),
            ProjectLink(
                project=project,
                label="agent skills",
                url="https://github.com/laszershow/laszershow.com/tree/main/.agents/skills",
                display_order=2,
            ),
        ])

        ProjectUpdate.objects.create(
            project=project,
            date=date(2026, 12, 23),
            version="v0.1.0",
            title="published design doc and 4 initial agent skills",
            notes=(
                "Added docs/ai-dev-partner.md and four focused skills under .agents/skills/: "
                "no-slop-truth, laszershow-issue-to-pr, laszershow-ui-and-a11y, and safe-django-migrations."
            ),
        )

    project_ct = ContentType.objects.get_for_model(Project)
    SiteUpdate.objects.get_or_create(
        content_type_id=project_ct.pk,
        object_id=project.pk,
        defaults={
            "title": "new project: ai dev partner",
            "summary": (
                "Started documenting how laszershow.com is built with AI as a development partner — "
                "including a design doc and 4 version-controlled skills for zero-slop truthfulness, "
                "issue-to-PR workflows, UI/accessibility rules, and safe Django migrations."
            ),
            "category": "project",
            "significance": "major",
            "url": "/projects/ai-dev-partner/",
            "link_label": "view project",
            "is_published": True,
            "is_pinned": False,
            "published_at": datetime(2026, 12, 23, 23, 30, tzinfo=timezone.utc),
        },
    )


def unseed_ai_dev_partner(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    SiteUpdate = apps.get_model("home", "SiteUpdate")
    SiteUpdate.objects.filter(url="/projects/ai-dev-partner/").delete()
    Project.objects.filter(slug="ai-dev-partner").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0006_rename_blog_copy_to_focus"),
        ("home", "0005_rename_blog_copy_to_focus"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(seed_ai_dev_partner, unseed_ai_dev_partner),
    ]
