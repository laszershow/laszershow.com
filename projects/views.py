"""Views for the laszer//lab showcase app (Django app: projects)."""
import logging
from django.shortcuts import get_object_or_404, render
from analytics.models import DailyMetric
from projects.models import Project, Technology

logger = logging.getLogger(__name__)


def projects(request):
    """Render the laszer//lab project list with optional technology tag filtering."""
    active_tech = request.GET.get("tech", "").strip()
    queryset = (
        Project.objects.filter(is_published=True)
        .prefetch_related("technologies", "screenshots", "updates")
    )

    if active_tech:
        queryset = queryset.filter(technologies__slug=active_tech).distinct()

    technologies = (
        Technology.objects.filter(projects__is_published=True)
        .distinct()
        .order_by("name")
    )

    logger.info("Projects page accessed (tech=%s)", active_tech or "all")
    return render(
        request,
        "projects/projects.html",
        {
            "projects": queryset,
            "technologies": technologies,
            "active_tech": active_tech,
        },
    )


def project_detail(request, slug):
    """Render a laszer//lab project's details, screenshots, learnings, and devlog."""
    project = get_object_or_404(
        Project.objects.prefetch_related(
            "technologies",
            "screenshots",
            "extra_links",
            "updates",
        ),
        slug=slug,
        is_published=True,
    )
    logger.info("Viewing project detail: %s", project.title)
    context = {"project": project}
    if project.slug == "laszershow-com":
        context["site_stats"] = DailyMetric.get_public_summary(days=30)
    return render(request, "projects/project_detail.html", context)
