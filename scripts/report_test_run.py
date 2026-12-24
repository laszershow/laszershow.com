#!/usr/bin/env python3
"""Parse pytest JUnit XML + coverage JSON and submit (or dry-run print) a QA TestRun payload."""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path


def parse_junit_xml(xml_path: Path) -> dict:
    """Extract aggregate counts, duration, and sanitized failure names from JUnit XML."""
    root = ET.parse(xml_path).getroot()
    suites = root.findall("testsuite") if root.tag == "testsuites" else [root]

    total = 0
    failed = 0
    skipped = 0
    duration = 0.0
    failures = []

    for suite in suites:
        total += int(suite.attrib.get("tests", 0))
        failed += int(suite.attrib.get("failures", 0)) + int(suite.attrib.get("errors", 0))
        skipped += int(suite.attrib.get("skipped", 0))
        duration += float(suite.attrib.get("time", 0.0) or 0.0)

        for case in suite.findall("testcase"):
            fail_node = case.find("failure")
            err_node = case.find("error")
            problem = fail_node if fail_node is not None else err_node
            if problem is None:
                continue
            classname = case.attrib.get("classname", "").strip()
            name = case.attrib.get("name", "").strip()
            test_name = f"{classname}::{name}" if classname else name
            category = (problem.attrib.get("type") or problem.tag or "Failure").strip()
            if "." in category:
                category = category.rsplit(".", 1)[-1]
            failures.append(
                {
                    "test_name": test_name[:240],
                    "duration_seconds": round(float(case.attrib.get("time", 0.0) or 0.0), 3),
                    "category": category[:80],
                }
            )

    passed = max(0, total - failed - skipped)
    status = "failed" if failed > 0 else "passed"
    return {
        "status": status,
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "duration_seconds": round(duration, 2),
        "failures": failures[:50],
    }


def parse_coverage_json(cov_path: Path) -> float | None:
    """Read total percent_covered from `coverage json` output."""
    data = json.loads(cov_path.read_text(encoding="utf-8"))
    pct = data.get("totals", {}).get("percent_covered")
    if pct is None:
        return None
    return round(float(pct), 2)


def build_payload(
    *,
    suite: str,
    junit_path: Path,
    coverage_path: Path | None = None,
    commit_sha: str = "",
    branch: str = "",
    pr_number: int | None = None,
    workflow_url: str = "",
) -> dict:
    parsed = parse_junit_xml(junit_path)
    coverage_pct = parse_coverage_json(coverage_path) if coverage_path and coverage_path.exists() else None
    return {
        "suite": suite,
        "status": parsed["status"],
        "commit_sha": commit_sha[:40],
        "branch": branch[:120],
        "pr_number": pr_number,
        "passed": parsed["passed"],
        "failed": parsed["failed"],
        "skipped": parsed["skipped"],
        "total": parsed["total"],
        "duration_seconds": parsed["duration_seconds"],
        "coverage_pct": coverage_pct,
        "workflow_url": workflow_url[:200],
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "failures": parsed["failures"],
    }


def submit_payload(endpoint: str, token: str, payload: dict, timeout: int = 15) -> tuple[int, str]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "laszershow-qa-reporter/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report pytest/coverage results to laszershow.com QA telemetry.")
    parser.add_argument("--suite", required=True, choices=["unit", "playwright-e2e", "prod-smoke"])
    parser.add_argument("--junitxml", required=True, type=Path, help="Path to pytest JUnit XML file.")
    parser.add_argument("--coverage-json", type=Path, default=None, help="Optional path to coverage.json.")
    parser.add_argument("--commit-sha", default=os.environ.get("GITHUB_SHA", ""))
    parser.add_argument("--branch", default=os.environ.get("GITHUB_REF_NAME", ""))
    parser.add_argument("--pr-number", type=int, default=None)
    parser.add_argument("--workflow-url", default="")
    parser.add_argument("--endpoint", default=os.environ.get("TEST_TELEMETRY_URL", "https://laszershow.com/api/test-runs/"))
    parser.add_argument("--token", default=os.environ.get("TEST_TELEMETRY_TOKEN", ""))
    parser.add_argument("--dry-run", action="store_true", help="Print validated JSON payload without POSTing.")
    parser.add_argument("--skip-if-no-token", action="store_true", help="Exit 0 when no token is configured.")
    args = parser.parse_args(argv)

    if not args.junitxml.exists():
        print(f"JUnit XML file not found: {args.junitxml}", file=sys.stderr)
        return 1

    payload = build_payload(
        suite=args.suite,
        junit_path=args.junitxml,
        coverage_path=args.coverage_json,
        commit_sha=args.commit_sha,
        branch=args.branch,
        pr_number=args.pr_number,
        workflow_url=args.workflow_url,
    )

    if args.dry_run:
        print(json.dumps(payload, indent=2))
        return 0

    if not args.token:
        if args.skip_if_no_token:
            print("TEST_TELEMETRY_TOKEN not set; skipping telemetry upload.")
            return 0
        print("Error: TEST_TELEMETRY_TOKEN is required unless --dry-run is set.", file=sys.stderr)
        return 1

    try:
        status, resp_body = submit_payload(args.endpoint, args.token, payload)
        print(f"Telemetry uploaded ({status}): {resp_body}")
        return 0
    except urllib.error.URLError as exc:
        print(f"Warning: telemetry upload failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
