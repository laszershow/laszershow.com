"""Automated WCAG 2.1 AA accessibility checks via axe-core in Playwright."""
import pytest
from axe_playwright_python.sync_playwright import Axe

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.django_db(transaction=True, serialized_rollback=True),
]

DESKTOP_VIEWPORT = {"width": 1440, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}

A11Y_ROUTES = [
    "/",
    "/about/",
    "/laszercade/",
    "/laszercade/cipher-shift/",
    "/focus/",
    "/lab/",
    "/metrics/",
    "/metrics/qa/",
]

AXE_OPTIONS = {
    "runOnly": {
        "type": "tag",
        "values": ["wcag2a", "wcag2aa", "wcag21aa"],
    },
    "resultTypes": ["violations"],
}

FAILING_IMPACTS = {"critical", "serious"}


def _format_violations(route: str, viewport_label: str, violations: list[dict]) -> str:
    lines = [f"WCAG 2.1 AA violations on {route} ({viewport_label}):"]
    for violation in violations:
        impact = violation.get("impact", "unknown")
        rule_id = violation.get("id", "unknown")
        help_text = violation.get("help", "")
        help_url = violation.get("helpUrl", "")
        lines.append(f"  - [{impact}] {rule_id}: {help_text} ({help_url})")
        for node in violation.get("nodes", [])[:5]:
            targets = ", ".join(node.get("target", []))
            summary = (node.get("failureSummary") or "").replace("\n", " ")
            lines.append(f"      node: {targets} | {summary}")
    return "\n".join(lines)


@pytest.mark.parametrize("viewport", [DESKTOP_VIEWPORT, MOBILE_VIEWPORT], ids=["desktop", "mobile"])
@pytest.mark.parametrize("route", A11Y_ROUTES)
def test_wcag_21_aa_no_critical_or_serious_violations(tracked_page, e2e_base_url, viewport, route):
    tracked_page.set_viewport_size(viewport)
    resp = tracked_page.goto(f"{e2e_base_url}{route}", wait_until="networkidle")
    assert resp is not None and resp.status == 200, f"{route} returned {resp}"

    results = Axe().run(tracked_page, options=AXE_OPTIONS)
    violations = results.response.get("violations", [])
    blocking = [v for v in violations if v.get("impact") in FAILING_IMPACTS]

    viewport_label = f"{viewport['width']}x{viewport['height']}"
    assert not blocking, _format_violations(route, viewport_label, blocking)
