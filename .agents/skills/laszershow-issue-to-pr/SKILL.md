---
name: laszershow-issue-to-pr
description: Execute a scoped GitHub issue on laszershow.com end-to-end: sync main, branch, implement minimal changes, verify Django checks/migrations/tests, commit with Conventional Commits, push, and open a PR closing the issue.
---

# Issue-to-PR Workflow (laszershow.com)

Use this workflow when asked to implement or pick up a GitHub issue in `laszershow/laszershow.com`.

## Steps

1. **Read the issue & sync `develop` (or `main` for hotfixes/promotions):**
   - Fetch the issue with `gh issue view <number> --repo laszershow/laszershow.com`.
   - For day-to-day work, sync `develop`: `git checkout develop && git pull --ff-only origin develop`.
   - Cut a focused branch matching the Conventional Commit type: `feat/...`, `fix/...`, `refactor/...`, `chore/...`, or `docs/...`.

2. **Make minimal, scoped edits:**
   - Only touch files needed to satisfy the issue's checklist and acceptance criteria.
   - Do not refactor unrelated code or sneak in unrequested features.
   - Follow `no-slop-truth` and `laszershow-ui-and-a11y` when writing copy or UI.

3. **Verify locally before committing:**
   - Run the local CI dry-run (lint, Django checks/migrations, pytest + coverage, Playwright E2E):
     ```bash
     just ci-dry-run
     # or just ci-dry-run --skip-e2e
     ```
   - If you added or edited `.js` files, run `node --check <path>`.
   - If you added or edited `.svg` files, verify strict XML parsing (`StaticSvgValidityTests`).
   - Do **not** stage `.env`, `db.sqlite3`, `.coverage`, or scratch files.

4. **Commit, push, and open PR:**
   - Use a Conventional Commit message & PR title (`feat(scope): ...`, `fix(scope): ...`, `refactor(scope): ...`, `chore(scope): ...`, `docs(scope): ...`) because `merge_into_main.yaml` drives automatic SemVer releases from `develop → main` PR titles.
   - Include `Closes #<number>` (or `Refs #<number>` if partial) in the PR body.
   - Push with `git push -u origin <branch>` and open day-to-day PRs against `develop` (`gh pr create --base develop`, merged via **Squash & Merge** so each PR is preserved on `develop` and the feature branch is deleted).
   - Use `gh pr create --base main --head develop` for daily/batch production promotions, merged via **Create a merge commit** so the git graph preserves all PRs from `develop` and cuts one release tag on `main`.

5. **Report clearly:**
   - Summarize files changed, exact verification commands run and results, and the PR URL.
   - Do not claim CI is green unless you checked `gh pr view <num> --json statusCheckRollup`.
