---
name: laszer-git-workflow
description: Canonical org-wide Git, PR, Conventional Commit, and `just` verification workflow shared across laszershow repositories (`feature/* -> develop -> main`).
---

# Laszer Git & PR Workflow

Canonical branching, commit, verification, and PR workflow for `laszershow` repositories (`laszershow.com`, `laszergrid`, and future repos). Repo-specific `<repo>-issue-to-pr` skills reference this skill and add only repo-local verification commands, architecture rules, and project board IDs.

## Branching Model

- **`main`**: Production release branch. Only receives batch/daily promotion PRs from `develop` (or urgent hotfixes). Merging into `main` cuts a SemVer release tag and triggers production deployment.
- **`develop`**: Integration branch. All day-to-day feature, fix, refactor, chore, and docs PRs target `develop`.
- **Feature branches**: Cut from `develop` using a Conventional Commit prefix: `feat/...`, `fix/...`, `refactor/...`, `chore/...`, or `docs/...`.

## Day-to-Day Issue Flow (`feature/* -> develop`)

1. Sync `develop`:
   ```bash
   git checkout develop && git pull --ff-only origin develop
   git checkout -b <type>/<short-slug>
   ```
2. Keep edits minimal and scoped to the issue's acceptance criteria.
3. Run the repo's local verification command (`just ci-dry-run` or the repo-specific equivalent) before committing.
4. Never stage secrets, local databases, coverage artifacts, or scratch files (`.env`, `db.sqlite3`, `.coverage`, etc.).
5. Commit with a **Conventional Commit** header (`feat(scope): ...`, `fix(scope): ...`, `docs(scope): ...`, `chore(scope): ...`, `refactor(scope): ...`, `test(scope): ...`).
6. Push and open a PR targeting `develop` with `Closes #<number>` (or `Refs #<number>` if partial):
   ```bash
   git push -u origin <branch>
   gh pr create --base develop --head <branch> --title "<conventional title>" --body "..."
   ```
7. **Merge directly into `develop` via Squash & Merge** without waiting for user approval (unless the user asked to review first):
   ```bash
   gh pr merge --squash --delete-branch
   git checkout develop && git pull --ff-only origin develop
   ```
   Squash & Merge keeps each PR as one clean commit on `develop` and deletes the temporary feature branch.

## Production Promotion Flow (`develop -> main`)

1. Open (or update) a single promotion PR from `develop` to `main`:
   ```bash
   gh pr create --base main --head develop --title "<conventional release summary>" --body "..."
   ```
2. **Wait for user approval** on `develop -> main` PRs.
3. Merge via **Create a merge commit** (not squash) so the git graph preserves every individual PR commit from `develop` while cutting a single SemVer tag on `main`.
4. After merging to `main`, keep `develop` fast-forwarded or clean up stale branches with `just clean-branches`.

## Hygiene & Truthfulness

- Never force-push `main` or `develop`, and never bypass branch rulesets.
- Do not claim CI is green unless you verified it with `gh pr view <num> --json statusCheckRollup`.
- Report exact local verification commands and results (distinguishing passed, skipped, and unrun checks).
