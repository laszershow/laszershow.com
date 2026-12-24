---
name: laszershow-issue-to-pr
description: Execute a scoped GitHub issue on laszershow.com end-to-end: sync main, branch, implement minimal changes, verify Django checks/migrations/tests, commit with Conventional Commits, push, and open a PR closing the issue.
---

# Issue-to-PR Workflow (laszershow.com)

Use this workflow when asked to implement or pick up a GitHub issue in `laszershow/laszershow.com`.

## Steps

1. **Read the issue & sync `main`:**
   - Fetch the issue with `gh issue view <number> --repo laszershow/laszershow.com`.
   - Confirm local repo is on `main` and up to date: `git checkout main && git pull --ff-only origin main`.
   - Cut a focused branch matching the Conventional Commit type: `feat/...`, `fix/...`, `refactor/...`, `chore/...`, or `docs/...`.

2. **Make minimal, scoped edits:**
   - Only touch files needed to satisfy the issue's checklist and acceptance criteria.
   - Do not refactor unrelated code or sneak in unrequested features.
   - Follow `no-slop-truth` and `laszershow-ui-and-a11y` when writing copy or UI.

3. **Verify locally before committing:**
   - Run Django checks, migration checks, and tests:
     ```bash
     .venv/bin/python manage.py check
     .venv/bin/python manage.py makemigrations --check --dry-run
     .venv/bin/python manage.py test
     .venv/bin/python scripts/check_tasks.py tasks.py
     ```
   - If you added or edited `.js` files, run `node --check <path>`.
   - If you added or edited `.svg` files, verify strict XML parsing (`StaticSvgValidityTests`).
   - Do **not** stage `.env`, `db.sqlite3`, `.coverage`, or scratch files.

4. **Commit, push, and open PR:**
   - Use a Conventional Commit message & PR title (`feat(scope): ...`, `fix(scope): ...`, `refactor(scope): ...`, `chore(scope): ...`, `docs(scope): ...`) because `merge_into_main.yaml` drives automatic SemVer releases from PR titles.
   - Include `Closes #<number>` (or `Refs #<number>` if partial) in the PR body.
   - Push with `git push -u origin <branch>` and create the PR with `gh pr create --base main`.

5. **Report clearly:**
   - Summarize files changed, exact verification commands run and results, and the PR URL.
   - Do not claim CI is green unless you checked `gh pr view <num> --json statusCheckRollup`.
