"""Data migration seeding laszershow.com as the initial portfolio project."""
from datetime import date
from django.db import migrations


def seed_laszershow_project(apps, schema_editor):
    Technology = apps.get_model("projects", "Technology")
    Project = apps.get_model("projects", "Project")
    ProjectLink = apps.get_model("projects", "ProjectLink")
    ProjectUpdate = apps.get_model("projects", "ProjectUpdate")

    tech_items = [
        ("Python 3.11", "python"),
        ("Django 4.2", "django"),
        ("PostgreSQL 16", "postgresql"),
        ("Gunicorn", "gunicorn"),
        ("Docker Compose", "docker-compose"),
        ("Caddy 2", "caddy"),
        ("AWS Lightsail", "aws-lightsail"),
        ("AWS S3 + CloudFront", "aws-s3-cloudfront"),
        ("GitHub Actions", "github-actions"),
        ("GHCR", "ghcr"),
        ("HTML5 Canvas", "html5-canvas"),
        ("pytest", "pytest"),
    ]
    tech_objs = []
    for name, slug in tech_items:
        tech, _ = Technology.objects.get_or_create(slug=slug, defaults={"name": name})
        tech_objs.append(tech)

    project, created = Project.objects.get_or_create(
        slug="laszershow-com",
        defaults={
            "title": "laszershow.com",
            "tagline": (
                "this very site — a django portfolio, qa sandbox, and neon arcade "
                "deployed with docker compose on aws lightsail and cloudfront."
            ),
            "status": "active",
            "goals": "\n".join(
                [
                    "build a working portfolio and engineering sandbox from scratch using open-source tools",
                    "run a lean, low-cost 24/7 aws architecture without unnecessary managed-service overhead",
                    "maintain a persistent postgresql database that survives every docker redeploy (ready for projects, blog posts, user accounts, and comments)",
                    "automate testing, container builds, static cdn syncing, deployments, and semantic versioning end-to-end",
                ]
            ),
            "architecture_notes": "\n".join(
                [
                    "ubuntu aws lightsail instance running docker compose: multi-stage python 3.11 django + gunicorn app, postgresql 16 backed by a persistent named volume, and caddy 2 for automatic let's encrypt https",
                    "static assets synced to aws s3 and distributed globally via cloudfront cdn with django-storages and aws shield standard",
                    "ci/cd powered by github actions, github container registry (ghcr.io), and github secrets with ssh-based rolling restarts and automated django migrations",
                    "conventional commit pr titles validated in ci and used to automatically tag semantic versions and publish github releases after successful deploys",
                ]
            ),
            "learnings": "\n".join(
                [
                    "docker & docker compose: writing lean multi-stage python images with non-root users, container healthchecks, and named volumes so postgresql and uploaded media persist cleanly across redeploys",
                    "caddy 2 & django security: configuring zero-maintenance automatic https reverse proxying alongside django's proxy ssl headers, hsts, and csrf trusted origins",
                    "aws lightsail, s3 & cloudfront: pairing a single lightsail linux instance and dns zone with s3 + cloudfront static asset delivery and tuning cache-control (s-maxage + must-revalidate) for instant updates",
                    "github actions & release automation: building end-to-end pipelines for pytest/django checks, ghcr image publishing, s3 sync + cloudfront invalidation, ssh deploys, and conventional-commit semver releases",
                    "frontend & accessible canvas ui: crafting a responsive, touch-friendly html5 canvas mini-game with devicepixelratio scaling and color-blind friendly shape and contrast patterns",
                ]
            ),
            "live_url": "https://laszershow.com",
            "repo_url": "https://github.com/laszershow/laszershow.com",
            "is_featured": True,
            "is_published": True,
            "display_order": 1,
        },
    )

    project.technologies.add(*tech_objs)

    if created:
        ProjectLink.objects.bulk_create(
            [
                ProjectLink(
                    project=project,
                    label="contributing guide",
                    url="https://github.com/laszershow/laszershow.com/blob/main/CONTRIBUTING.md",
                    display_order=1,
                ),
                ProjectLink(
                    project=project,
                    label="releases & changelog",
                    url="https://github.com/laszershow/laszershow.com/releases",
                    display_order=2,
                ),
            ]
        )

        ProjectUpdate.objects.bulk_create(
            [
                ProjectUpdate(
                    project=project,
                    date=date(2026, 12, 19),
                    version="v1.1.1",
                    title="tuned cdn cache headers & desktop alignment",
                    notes=(
                        "configured s3 static uploads with public, max-age=0, s-maxage=86400, must-revalidate "
                        "for instant browser updates with cloudfront edge caching, and aligned desktop hero/content grids."
                    ),
                ),
                ProjectUpdate(
                    project=project,
                    date=date(2026, 12, 19),
                    version="v1.1.0",
                    title="launched dedicated about page, bug zapper mini-game & auto-releases",
                    notes=(
                        "pulled site/creator notes into /about/, built a mobile-friendly html5 canvas "
                        "laser mini-game for the home page, and wired up conventional-commit semver releases."
                    ),
                ),
                ProjectUpdate(
                    project=project,
                    date=date(2026, 12, 18),
                    version="v1.0.0",
                    title="rebuilt infrastructure on docker compose, lightsail & cloudfront",
                    notes=(
                        "consolidated onto a single aws lightsail linux instance running docker compose "
                        "(django 4.2, persistent postgresql 16, caddy 2 auto-https) with s3 + cloudfront and ghcr."
                    ),
                ),
            ]
        )


def unseed_laszershow_project(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    Project.objects.filter(slug="laszershow-com").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("projects", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_laszershow_project, unseed_laszershow_project),
    ]
