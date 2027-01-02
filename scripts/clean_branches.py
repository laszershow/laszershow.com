#!/usr/bin/env python3
"""Safely sync main/develop and prune merged or [gone] local & remote branches.

Defaults to dry-run mode. Pass --apply to actually sync and delete branches.
Safe for Squash & Merge workflows because it checks both merged refs and [gone] upstreams.
"""
import argparse
import subprocess
import sys

PROTECTED = {"main", "master", "develop"}


def _git(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run a git subcommand and capture stdout/stderr as text."""
    return subprocess.run(["git", *args], text=True, capture_output=True, check=check)


def _git_lines(args: list[str]) -> list[str]:
    """Return stripped non-empty output lines from a git subcommand."""
    output = _git(args).stdout
    return [line.strip() for line in output.splitlines() if line.strip()]


def _ref_exists(ref: str) -> bool:
    """Return True if the given git ref resolves cleanly."""
    return _git(["rev-parse", "--verify", "--quiet", ref], check=False).returncode == 0


def _run_visible(args: list[str]) -> None:
    """Run a git subcommand streaming output directly to the terminal."""
    subprocess.run(["git", *args], check=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync main/develop and prune merged/gone local and remote branches."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually sync branches and delete merged/gone branches (default is dry-run).",
    )
    parser.add_argument(
        "--no-remote",
        action="store_true",
        help="Skip deleting merged remote branches on origin.",
    )
    args = parser.parse_args()
    dry_run = not args.apply

    dirty = _git_lines(["status", "--porcelain"])
    if dirty and not dry_run:
        print("Working tree has uncommitted changes. Commit or stash them before cleaning up branches.")
        return 1

    print("Fetching and pruning stale remote references...")
    _run_visible(["fetch", "--prune", "origin"])

    has_origin_develop = _ref_exists("origin/develop")

    current_branch = _git_lines(["branch", "--show-current"])
    if not dry_run:
        if not current_branch or current_branch[0] != "main":
            _run_visible(["checkout", "main"])
        _run_visible(["pull", "--ff-only", "origin", "main"])

        if has_origin_develop and _ref_exists("refs/heads/develop"):
            _run_visible(["checkout", "develop"])
            _run_visible(["pull", "--ff-only", "origin", "develop"])
            _run_visible(["checkout", "main"])

    base_refs = ["origin/main"]
    if has_origin_develop:
        base_refs.append("origin/develop")

    merged_local: set[str] = set()
    for base_ref in base_refs:
        merged_local.update(
            line.lstrip("* ").strip()
            for line in _git_lines(["branch", "--merged", base_ref])
        )

    gone_local: set[str] = set()
    for line in _git_lines(
        ["for-each-ref", "--format=%(refname:short)|%(upstream:track)", "refs/heads"]
    ):
        branch_name, _, track = line.partition("|")
        if "[gone]" in track:
            gone_local.add(branch_name.strip())

    local_targets = sorted((merged_local | gone_local) - PROTECTED)
    if local_targets:
        for branch in local_targets:
            if dry_run:
                print(f"[dry-run] Would delete local branch: {branch}")
            else:
                _run_visible(["branch", "-D", branch])
    else:
        print("No merged or gone local branches to delete.")

    if not args.no_remote:
        remote_targets: set[str] = set()
        for base_ref in base_refs:
            for ref in _git_lines(["branch", "-r", "--merged", base_ref]):
                if "->" in ref or not ref.startswith("origin/"):
                    continue
                branch_name = ref.removeprefix("origin/")
                if branch_name not in PROTECTED:
                    remote_targets.add(branch_name)

        if remote_targets:
            for branch in sorted(remote_targets):
                if dry_run:
                    print(f"[dry-run] Would delete remote branch: origin/{branch}")
                else:
                    _run_visible(["push", "origin", "--delete", branch])
        else:
            print("No merged remote branches to delete.")

    remaining = [
        b.lstrip("* ").strip()
        for b in _git_lines(["branch"])
        if b.lstrip("* ").strip() not in PROTECTED and b.lstrip("* ").strip() not in set(local_targets)
    ]
    if remaining:
        print(f"Kept active/unmerged local branch(es): {', '.join(remaining)}")
    else:
        print("All tidy — only protected branch(es) remain locally.")

    if dry_run:
        print("\nDry run complete. Run 'just clean-branches --apply' to apply changes.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
