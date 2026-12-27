#!/usr/bin/env python3
"""Compute the next semantic version tag from a Conventional Commit message.

Prints the next tag (e.g., ``v1.1.0``) to stdout if the commit warrants a release,
or prints nothing if the commit type should not trigger a new release tag.
"""
import argparse
import re
import sys
from typing import Optional, Tuple

SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
CONVENTIONAL_RE = re.compile(
    r"^(?P<type>feat|fix|perf|refactor|docs|chore|ci|test|style|build)"
    r"(?:\([a-zA-Z0-9_./-]+\))?"
    r"(?P<breaking>!)?"
    r": .+"
)

MINOR_TYPES = {"feat"}
PATCH_TYPES = {"fix", "perf", "refactor"}


def parse_version(tag: str) -> Tuple[int, int, int]:
    """Parse a vMAJOR.MINOR.PATCH tag into a tuple of ints."""
    if not tag:
        return (0, 0, 0)
    match = SEMVER_RE.match(tag.strip())
    if not match:
        raise ValueError(f"Invalid semantic version tag: '{tag}'")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def is_valid_conventional_title(title: str) -> bool:
    """Return True if a PR/commit title follows Conventional Commits."""
    return bool(CONVENTIONAL_RE.match(title.strip()))


def compute_next_version(latest_tag: str, commit_message: str) -> Optional[str]:
    """Return the next vX.Y.Z tag for the commit message, or None to skip.

    Supports both squash-merge commits (Conventional Commit header on line 1)
    and GitHub merge commits (``Merge pull request #...`` on line 1 with the
    Conventional Commit PR title on the first non-empty line of the body).
    """
    lines = commit_message.strip().splitlines()
    if not lines:
        return None

    header = lines[0].strip()
    body_lines = lines[1:]

    match = CONVENTIONAL_RE.match(header)
    if not match and header.startswith("Merge pull request #"):
        for idx, line in enumerate(body_lines):
            candidate = line.strip()
            if candidate:
                match = CONVENTIONAL_RE.match(candidate)
                body_lines = body_lines[idx + 1 :]
                break

    if not match:
        return None

    body = "\n".join(body_lines)

    major, minor, patch = parse_version(latest_tag)
    commit_type = match.group("type")
    is_breaking = bool(match.group("breaking")) or bool(
        re.search(r"^BREAKING[ -]CHANGE:", body, re.MULTILINE)
    )

    if is_breaking:
        return f"v{major + 1}.0.0"
    if commit_type in MINOR_TYPES:
        return f"v{major}.{minor + 1}.0"
    if commit_type in PATCH_TYPES:
        return f"v{major}.{minor}.{patch + 1}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="Validate a PR/commit title.")
    validate_parser.add_argument("title", help="Pull request or commit title to check.")

    bump_parser = subparsers.add_parser("bump", help="Compute the next SemVer tag.")
    bump_parser.add_argument("--latest-tag", default="", help="Most recent vX.Y.Z tag.")
    bump_parser.add_argument("--message", required=True, help="Full commit message.")

    args = parser.parse_args()

    if args.command == "validate":
        if is_valid_conventional_title(args.title):
            print(f"Valid Conventional Commit title: {args.title}")
            return 0
        print(f"Invalid PR title: '{args.title}'", file=sys.stderr)
        print(
            "Expected Conventional Commit format: <type>[optional scope][!]: <description>\n"
            "Allowed types: feat, fix, perf, refactor, docs, chore, ci, test, style, build\n"
            "Examples:\n"
            "  feat: add user registration\n"
            "  fix(navbar): align mobile hamburger menu\n"
            "  docs: update contributing guidelines",
            file=sys.stderr,
        )
        return 1

    next_tag = compute_next_version(args.latest_tag, args.message)
    if next_tag:
        print(next_tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
